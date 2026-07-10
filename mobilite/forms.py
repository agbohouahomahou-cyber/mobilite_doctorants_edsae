# --- À ajouter / remplacer dans mobilite/forms.py ---

from django import forms
from .models import Mobilite


class MobiliteForm(forms.ModelForm):
    class Meta:
        model = Mobilite
        fields = [
            "annee_mobilite",
            "type_mobilite",
            "structure_accueil",
            "financement",
            "date_debut",
            "date_fin",
        ]
        widgets = {
            "date_debut": forms.DateInput(attrs={"type": "date"}),
            "date_fin": forms.DateInput(attrs={"type": "date"}),
        }

    def clean(self):
        cleaned_data = super().clean()
        debut = cleaned_data.get("date_debut")
        fin = cleaned_data.get("date_fin")
        if debut and fin and fin < debut:
            raise forms.ValidationError(
                "La date de fin ne peut pas être antérieure à la date de début."
            )
        return cleaned_data


class FiltreMobiliteForm(forms.Form):
    """Filtres pour la vue globale SSAD et le tableau de bord.

    NOTE : `annee_premiere_inscription` n'existe pas sur le modèle Mobilite
    dans le code que vous m'avez partagé. Si ce champ vit sur votre modèle
    User (doctorant), le filtre doit passer par la relation, par ex. :
        mobilites.filter(doctorant__annee_premiere_inscription=...)
    Sinon `vue_globale()` lèvera une FieldError. Dites-moi où il vit
    réellement et j'ajuste le queryset.
    """

    annee_premiere_inscription = forms.CharField(
        required=False, label="Promotion (1re inscription)"
    )
    annee_mobilite = forms.ChoiceField(
        required=False,
        label="Année de mobilité",
        choices=[],  # peuplé dynamiquement dans __init__ ci-dessous
    )
    type_mobilite = forms.ChoiceField(
        required=False,
        label="Type de mobilité",
        choices=[("", "Tous")] + list(Mobilite.TypeMobilite.choices),
    )
    structure_accueil = forms.CharField(
        required=False,
        label="Structure d'accueil",
        widget=forms.TextInput(attrs={"placeholder": "ex. CIRAD, Université Laval..."}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Années réellement présentes en base, du plus récent au plus ancien
        annees = (
            Mobilite.objects.order_by("-annee_mobilite")
            .values_list("annee_mobilite", flat=True)
            .distinct()
        )
        self.fields["annee_mobilite"].choices = [("", "Toutes")] + [
            (a, a) for a in annees
        ]