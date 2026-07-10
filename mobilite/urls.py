from django.urls import path

from . import views

app_name = "mobilite"

urlpatterns = [
    path("", views.accueil, name="accueil"),
    # Doctorant
    path("mes-mobilites/", views.mes_mobilites, name="mes_mobilites"),
    path("declarer/", views.declarer_mobilite, name="declarer_mobilite"),
    path("modifier/<int:pk>/", views.modifier_mobilite, name="modifier_mobilite"),
    # SSAD
    path("global/", views.vue_globale, name="vue_globale"),
    path(
        "global/doctorant/<int:doctorant_id>/",
        views.detail_doctorant,
        name="detail_doctorant",
    ),
    path("tableau-bord/", views.tableau_bord, name="tableau_bord"),
    path("export/pdf/", views.export_mobilites_pdf, name="export_mobilites_pdf"),
    path("export/word/", views.export_mobilites_word, name="export_mobilites_word"),

]
