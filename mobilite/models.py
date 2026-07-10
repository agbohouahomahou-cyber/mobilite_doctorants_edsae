from django.db import models
from django.conf import settings

# Create your models here.

class Mobilite(models.Model):
    class TypeMobilite(models.TextChoices):
        RECHERCHE = "recherche", "Séjour de recherche"
        COLLOQUE = "colloque", "Colloque / congrès"
        FORMATION = "formation", "Formation"
        COTUTELLE = "cotutelle", "Cotutelle"
        AUTRE = "autre", "Autre"
    doctorant = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="mobilites"
    )
    
    annee_mobilite = models.PositiveIntegerField(verbose_name="Année de la mobilité")
    type_mobilite = models.CharField(
        max_length=20, choices=TypeMobilite.choices,
        verbose_name="Type de mobilité"                          
    )
    structure_accueil = models.CharField(
        max_length=255, verbose_name="Structure d'accueil"
    )
    financement = models.CharField(
        max_length=255, verbose_name="Bourse / Type de financement"
    )
    date_debut = models.DateField(null=True, blank=True)
    date_fin = models.DateField(null=True, blank=True)
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-annee_mobilite"]

    
    def __str__(self):
        return f"{self.doctorant} - {self.get_type_mobilite_display()} ({self.annee_mobilite})"

