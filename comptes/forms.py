from django import forms
from django.contrib.auth import password_validation
from django.contrib.auth.forms import AuthenticationForm, SetPasswordForm, PasswordResetForm
from django.utils.translation import gettext_lazy as _

from .models import Role, Utilisateur
from django.contrib.auth import get_user_model

Utilisateur = get_user_model()


# ─────────────────────────────────────────────────────────────
# 1. Inscription publique — Candidat uniquement
# ─────────────────────────────────────────────────────────────
class InscriptionCandidatForm(forms.ModelForm):
    """
    On n'hérite PAS de UserCreationForm ici car il référence encore
    le champ username en interne sur certaines versions de Django.
    On gère password1/password2 manuellement : plus sûr et explicite.
    """

    password1 = forms.CharField(
        label=_("Mot de passe"),
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password", "placeholder": "Choisissez un mot de passe"}),
        help_text=_("Minimum 8 caractères."),
    )
    password2 = forms.CharField(
        label=_("Confirmer le mot de passe"),
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password", "placeholder": "Confirmez votre mot de passe"}),
    )

    class Meta:
        model  = Utilisateur
        fields = ["nom", "prenom", "email", "tel", "annee_premiere_inscription", "promotion"]
        labels = {
            "nom":    _("Nom"),
            "prenom": _("Prénom"),
            "email":  _("Adresse e-mail"),
            "tel":    _("Numéro de téléphone"),
            "annee_premiere_inscription": _("Année de première inscription"),
            "promotion": _("Promotion"),
        }
        widgets = {
            "nom": forms.TextInput(attrs={"placeholder": "Entrez votre nom"}),
            "prenom": forms.TextInput(attrs={"placeholder": "Entrez votre prénom"}),
            "email": forms.EmailInput(attrs={"placeholder": "exemple@domaine.com"}),
            "tel": forms.TextInput(attrs={"placeholder": "Ex. 97000000"}),
            "annee_premiere_inscription": forms.NumberInput(attrs={"placeholder": "Ex. 2018"}),
            "promotion": forms.TextInput(attrs={"placeholder": "Ex. Promotion 1"}),
        }

    def clean_email(self):
        email = self.cleaned_data.get("email", "").lower()
        if Utilisateur.objects.filter(email=email).exists():
            raise forms.ValidationError(_("Cet e-mail est déjà utilisé."))
        return email

    def clean(self):
        cleaned = super().clean()
        pwd1 = cleaned.get("password1")
        pwd2 = cleaned.get("password2")
        if pwd1 and pwd2 and pwd1 != pwd2:
            self.add_error("password2", _("Les mots de passe ne correspondent pas."))
        if pwd1:
            password_validation.validate_password(pwd1)
        return cleaned

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = Role.DOCTORANT
        user.set_password(self.cleaned_data["password1"])
        if commit:
            user.save()
        return user


# ─────────────────────────────────────────────────────────────
# 2. Connexion (email + mot de passe)
# ─────────────────────────────────────────────────────────────
class ConnexionForm(AuthenticationForm):
    """
    AuthenticationForm utilise request.user et authenticate().
    Il se base sur USERNAME_FIELD = "email" automatiquement.
    """

    username = forms.EmailField(
        label=_("Adresse e-mail"),
        widget=forms.EmailInput(attrs={"autofocus": True, "autocomplete": "email"}),
    )
    password = forms.CharField(
        label=_("Mot de passe"),
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
    )
    error_messages = {
        "invalid_login": _("E-mail ou mot de passe incorrect. Veuillez réessayer."),
        "inactive":      _("Ce compte est désactivé."),
    }


# ─────────────────────────────────────────────────────────────
# 3. Définition du mot de passe (lien e-mail admin)
# ─────────────────────────────────────────────────────────────
class DefinirMotDePasseForm(SetPasswordForm):
    new_password1 = forms.CharField(
        label=_("Nouveau mot de passe"),
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
        help_text=_("Minimum 8 caractères."),
    )
    new_password2 = forms.CharField(
        label=_("Confirmer le mot de passe"),
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )


class ReinitialisationMotDePasseForm(PasswordResetForm):
    def get_users(self, email):
        return Utilisateur._default_manager.filter(
            email__iexact=email,
            is_active=True,
            # ← On supprime le filtre sur has_usable_password
        )