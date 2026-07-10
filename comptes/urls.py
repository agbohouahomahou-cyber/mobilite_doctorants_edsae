from django.urls import path
from django.contrib.auth import views as auth_views
from . import views
from .forms import ReinitialisationMotDePasseForm

app_name = "comptes"

urlpatterns = [
    path("inscription/",     views.inscription,     name="inscription"),
    path("connexion/",       views.connexion,       name="connexion"),
    path("deconnexion/",     views.deconnexion,     name="deconnexion"),


    # ── FLUX A : Candidat/Doctorant — mot de passe oublié ─────
    path(
        "mot_de_passe_oublie/",
        auth_views.PasswordResetView.as_view(
            template_name="comptes/mot_de_passe_oublie.html",
            email_template_name="comptes/email/reinitialisation_mdp.txt",   # ← wording "réinitialisation"
            subject_template_name="comptes/email/sujet_reinitialisation.txt",
            form_class=ReinitialisationMotDePasseForm,
            success_url="/comptes/mot_de_passe_oublie/done/",
        ),
        name="mot_de_passe_oublie",
    ),
    path(
        "mot_de_passe_oublie/done/",
        auth_views.PasswordResetDoneView.as_view(
            template_name="comptes/mot_de_passe_oublie_done.html"
        ),
        name="mot_de_passe_oublie_done",
    ),

    # ── FLUX COMMUN : confirmation token (A et B utilisent la même vue) ─
    path(
        "reinitialisation/<uidb64>/<token>/",
        auth_views.PasswordResetConfirmView.as_view(
            template_name="comptes/reinitialisation.html",
            success_url="/comptes/reinitialisation/complete/",
        ),
        name="reinitialisation",
    ),
    path(
        "reinitialisation/complete/",
        auth_views.PasswordResetCompleteView.as_view(
            template_name="comptes/reinitialisation_complete.html"
        ),
        name="reinitialisation_complete",
    ),
]