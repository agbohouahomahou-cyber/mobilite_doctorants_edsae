from django import forms
from django.contrib import admin, messages
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.forms import UserCreationForm, UserChangeForm
from django.utils.translation import gettext_lazy as _

from .models import Role, Utilisateur
from .views import envoyer_lien_definition_mdp


# ─────────────────────────────────────────────────────────────
# Formulaire de création — mot de passe OPTIONNEL
# ─────────────────────────────────────────────────────────────
class UtilisateurCreationForm(UserCreationForm):

    class Meta(UserCreationForm.Meta):
        model  = Utilisateur
        fields = ("email", "nom", "prenom", "tel", "role","annee_premiere_inscription","promotion")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["password1"].required = False
        self.fields["password2"].required = False
        self.fields["password1"].help_text = _(
            "Laissez vide : un e-mail sera envoyé à l'utilisateur "
            "pour qu'il définisse lui-même son mot de passe."
        )
        self.fields["password2"].help_text = ""
        # Exclure ADMIN des choix de rôle
        self.fields["role"].choices = [
            (v, l) for v, l in Role.choices if v != Role.ADMIN
        ]

    def clean(self):
        # On saute la validation de UserCreationForm (qui exige les mdp)
        # et on remonte directement à ModelForm.clean()
        cleaned = super(UserCreationForm, self).clean()
        pwd1 = self.cleaned_data.get("password1")
        pwd2 = self.cleaned_data.get("password2")
        if pwd1 and not pwd2:
            self.add_error("password2", _("Confirmez le mot de passe."))
        if pwd2 and not pwd1:
            self.add_error("password1", _("Saisissez le mot de passe."))
        if pwd1 and pwd2 and pwd1 != pwd2:
            self.add_error("password2", _("Les mots de passe ne correspondent pas."))
        return cleaned

    def save(self, commit=True):
        # On saute le save() de UserCreationForm aussi
        user = super(UserCreationForm, self).save(commit=False)
        pwd  = self.cleaned_data.get("password1")
        if pwd:
            user.set_password(pwd)
        else:
            user.set_unusable_password()  # ← "!" en base → mail sera envoyé
        if commit:
            user.save()
        return user


# ─────────────────────────────────────────────────────────────
# Formulaire de modification
# ─────────────────────────────────────────────────────────────
class UtilisateurChangeForm(UserChangeForm):

    class Meta(UserChangeForm.Meta):
        model  = Utilisateur
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if "role" in self.fields:
            self.fields["role"].choices = [
                (v, l) for v, l in Role.choices if v != Role.ADMIN
            ]


# ─────────────────────────────────────────────────────────────
# ModelAdmin
# ─────────────────────────────────────────────────────────────
@admin.register(Utilisateur)
class UtilisateurAdmin(UserAdmin):

    form     = UtilisateurChangeForm       # ← formulaire modification
    add_form = UtilisateurCreationForm     # ← formulaire création (mot de passe optionnel)

    list_display  = ("email", "nom", "prenom", "role", "is_active", "is_staff", "date_joined")
    list_filter   = ("role", "is_active", "is_staff")
    search_fields = ("email", "nom", "prenom")
    ordering      = ("-date_joined",)
    actions       = ["envoyer_lien_mdp"]

    # ── Fiche modification ────────────────────────────────────
    fieldsets = (
        (None,              {"fields": ("email", "password")}),
        (_("Informations"), {"fields": ("nom", "prenom", "tel", "role")}),
        (_("Permissions"),  {"fields": ("is_active", "is_staff", "is_superuser",
                                        "groups", "user_permissions")}),
        (_("Dates"),        {"fields": ("last_login", "date_joined")}),
    )
    readonly_fields = ("last_login", "date_joined")

    # ── Fiche création ────────────────────────────────────────
    add_fieldsets = (
        (None, {
            "classes": ("wide",),
            "fields": (
                "email", "nom", "prenom", "tel", "role",
                "password1", "password2",  # laisser vide → mail envoyé
                "is_active", "is_staff",
            ),
        }),
    )

    # ── Action : envoyer lien manuellement ───────────────────
    @admin.action(description=_("Envoyer un lien de définition de mot de passe"))
    def envoyer_lien_mdp(self, request, queryset):
        nb_ok = nb_err = 0
        for user in queryset:
            if user.role in (Role.DOCTORANT, Role.ADMIN):
                self.message_user(
                    request,
                    _(f"{user.email} — rôle {user.get_role_display()} ignoré."),
                    level=messages.WARNING,
                )
                continue
            try:
                envoyer_lien_definition_mdp(request, user)
                nb_ok += 1
            except Exception as e:
                nb_err += 1
                self.message_user(
                    request,
                    _(f"Erreur pour {user.email} : {e}"),
                    level=messages.ERROR,
                )
        if nb_ok:
            self.message_user(
                request,
                _(f"{nb_ok} e-mail(s) envoyé(s) avec succès."),
                level=messages.SUCCESS,
            )

    # ── Envoi automatique à la création sans mot de passe ────
    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        obj.refresh_from_db()  # garantit que l'objet en mémoire = base de données
        if not change and not obj.has_usable_password():
            try:
                envoyer_lien_definition_mdp(request, obj)
                self.message_user(
                    request,
                    _(f"✉ Lien envoyé automatiquement à {obj.email}."),
                    level=messages.SUCCESS,
                )
            except Exception as e:
                self.message_user(
                    request,
                    _(f"Compte créé mais e-mail non envoyé : {e}"),
                    level=messages.WARNING,
                )