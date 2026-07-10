from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail, EmailMultiAlternatives
from django.shortcuts import redirect, render
from django.template.loader import render_to_string
from django.utils.encoding import force_bytes
from django.utils.http import url_has_allowed_host_and_scheme, urlsafe_base64_encode
from django.conf import settings

from .forms import ConnexionForm, InscriptionCandidatForm
from .models import Utilisateur,Role
from django.urls import reverse
# ─────────────────────────────────────────────────────────────
# Utilitaire : génère et envoie le lien via PasswordResetConfirmView
# On réutilise le même mécanisme de token que Django mot_de_passe_oublie
# ─────────────────────────────────────────────────────────────
def get_redirect_url_for_role(user):
    """Retourne l'URL de redirection selon le rôle de l'utilisateur."""
    from .models import Role  # import local pour éviter tout cycle avec models.py

    redirections = {
        
        Role.DOCTORANT: "mobilite:mes_mobilites",
        Role.SSAD:      "mobilite:tableau_bord",
    }
    return redirections.get(user.role, "mobilite:accueil")

def envoyer_lien_definition_mdp(request, user):
    uid   = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)

    lien = request.build_absolute_uri(
        reverse("comptes:reinitialisation", kwargs={"uidb64": uid, "token": token})
    )

    contexte = {"user": user, "lien": lien}

    # Version texte (fallback)
    corps_txt  = render_to_string("comptes/email/lien_definition_mdp.txt",  contexte)
    # Version HTML (cliquable)
    corps_html = render_to_string("comptes/email/lien_definition_mdp.html", contexte)

    email = EmailMultiAlternatives(
        subject="Bienvenue sur EDSAE — définissez votre mot de passe",
        body=corps_txt,                          # texte brut
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[user.email],
    )
    email.attach_alternative(corps_html, "text/html")  # version HTML cliquable
    email.send(fail_silently=False)
# ─────────────────────────────────────────────────────────────
# Inscription — Candidat uniquement
# ─────────────────────────────────────────────────────────────
def inscription(request):
    form = InscriptionCandidatForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        return redirect("comptes:connexion")

    return render(request, "comptes/inscription.html", {"form": form})


# ─────────────────────────────────────────────────────────────
# Connexion
# ─────────────────────────────────────────────────────────────

def connexion(request):

    form = ConnexionForm(request, data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.get_user()
        login(request, user)
        return redirect(get_redirect_url_for_role(user))

    return render(request, "comptes/connexion.html", {"form": form})
# ─────────────────────────────────────────────────────────────
# Déconnexion
# ─────────────────────────────────────────────────────────────
def deconnexion(request):
    logout(request)
    messages.info(request, "Vous avez été déconnecté.")
    return redirect("comptes:connexion")
