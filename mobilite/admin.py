from django.contrib import admin

from .models import Mobilite


@admin.register(Mobilite)
class MobiliteAdmin(admin.ModelAdmin):
    list_display = [
        "doctorant",
        "type_mobilite",
        "annee_mobilite",
        "structure_accueil",
    ]
    list_filter = ["type_mobilite", "annee_mobilite"]
    search_fields = ["doctorant__email", "doctorant__nom", "structure_accueil"]
