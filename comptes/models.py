from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.utils.translation import gettext_lazy as _


# ─────────────────────────────────────────────────────────────
# Choix de rôles
# ─────────────────────────────────────────────────────────────
class Role(models.TextChoices):
    DOCTORANT = "doctorant", "Doctorant"
    SSAD = "ssad", "SSAD"
    ADMIN = "admin", "Administrateur "  # superuser Django, pas un rôle métier


# ─────────────────────────────────────────────────────────────
# Manager
# ─────────────────────────────────────────────────────────────
class UtilisateurManager(BaseUserManager):
    """
    On hérite de BaseUserManager (pas UserManager) pour éviter l'erreur :
        create_superuser() missing 1 required positional argument: 'username'
    UserManager de Django appelle _create_user(username, email, password)
    ce qui est incompatible avec notre modèle sans username.
    BaseUserManager est vierge → on définit tout nous-mêmes, proprement.
    """

    def _create_user(self, email, password, **extra_fields):
        if not email:
            raise ValueError("L'adresse e-mail est obligatoire.")
        email = self.normalize_email(email)
        user  = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff",     False)
        extra_fields.setdefault("is_superuser", False)
        extra_fields.setdefault("role",         Role.DOCTORANT)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email, password, **extra_fields):
        """
        Appelé par : python manage.py createsuperuser
        Signature sans 'username' grâce à BaseUserManager.
        Le superuser est un admin technique → rôle ADMIN, pas un rôle métier.
        """
        extra_fields.setdefault("is_staff",     True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("role",         Role.ADMIN)   # ← rôle technique
        extra_fields.setdefault("nom",          "Admin")
        extra_fields.setdefault("prenom",       "Super")

        if not extra_fields["is_staff"]:
            raise ValueError("Un superuser doit avoir is_staff=True.")
        if not extra_fields["is_superuser"]:
            raise ValueError("Un superuser doit avoir is_superuser=True.")

        return self._create_user(email, password, **extra_fields)


# ─────────────────────────────────────────────────────────────
# Modèle
# ─────────────────────────────────────────────────────────────
class Utilisateur(AbstractUser):
    """
    Modèle utilisateur basé sur AbstractUser.

    AbstractUser fournit gratuitement :
      - is_staff, is_active, is_superuser
      - groups, user_permissions
      - date_joined, last_login
      - set_password(), check_password(), has_perm()…

    On neutralise username, first_name, last_name (inutiles ici)
    et on ajoute nos propres champs métier.
    """

    # Neutraliser username — OBLIGATOIRE sinon Django cherche ce champ
    username   = None  # type: ignore[assignment]
    # Neutraliser les champs de nom Django — on utilise nos propres champs
    first_name = None  # type: ignore[assignment]
    last_name  = None  # type: ignore[assignment]

    # Identifiant de connexion
    email = models.EmailField(_("adresse e-mail"), unique=True)

    # Champs métier
    nom    = models.CharField(_("nom"),         max_length=100)
    prenom = models.CharField(_("prénom"),      max_length=100)
    tel    = models.CharField(_("téléphone"),   max_length=20, blank=True)
    annee_premiere_inscription = models.PositiveIntegerField(null=True, blank=True)
    promotion = models.CharField(max_length=50, blank=True)  # ou dérivé de l'année
    role   = models.CharField(
        _("rôle"),
        max_length=20,
        choices=Role.choices,
        default=Role.DOCTORANT,
    )
    objects = UtilisateurManager()

    # email devient l'identifiant principal
    USERNAME_FIELD  = "email"
    # Champs demandés en plus lors de `createsuperuser` en CLI
    REQUIRED_FIELDS = ["nom", "prenom"]

    class Meta:
        verbose_name        = _("utilisateur")
        verbose_name_plural = _("utilisateurs")
        ordering            = ["-date_joined"]

    def __str__(self):
        return f"{self.prenom} {self.nom} <{self.email}> [{self.get_role_display()}]"

    # Surcharge des méthodes héritées d'AbstractUser
    def get_full_name(self):
        return f"{self.prenom} {self.nom}".strip()

    def get_short_name(self):
        return self.prenom

    @property
    def full_name(self):
        return self.get_full_name()

    @property
    def is_doctorant(self):
        return self.role == Role.DOCTORANT

    @property
    def is_ssad(self):
        return self.role == Role.SSAD

    @property
    def is_admin_technique(self):
        """True si c'est l'administrateur technique (superuser Django)."""
        return self.role == Role.ADMIN and self.is_superuser

    @property
    def promotion_label(self):
        """Retourne la promotion sous forme de libellé lisible.

        Exemple : 2018 -> Promotion 1, 2019 -> Promotion 2, etc.
        """
        if not self.annee_premiere_inscription:
            return "—"
        return f"Promotion {self.annee_premiere_inscription - 2017}"
