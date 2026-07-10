from datetime import datetime
from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Count
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string

from .forms import FiltreMobiliteForm, MobiliteForm
from .models import Mobilite

# python-docx pour l'export Word
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

# WeasyPrint pour l'export PDF - import tardif pour éviter l'erreur libgobject sur Windows
# from weasyprint import HTML

def accueil(request):
    return render(request, 'accueil.html')
    
def ssad_required(view_func):
    @wraps(view_func)
    @login_required
    def wrapper(request, *args, **kwargs):
        if not request.user.is_ssad:
            raise PermissionDenied("Réservé au SSAD.")
        return view_func(request, *args, **kwargs)

    return wrapper


def doctorant_required(view_func):
    @wraps(view_func)
    @login_required
    def wrapper(request, *args, **kwargs):
        if not request.user.is_doctorant:
            raise PermissionDenied("Réservé aux doctorants.")
        return view_func(request, *args, **kwargs)

    return wrapper
# ---------- Côté doctorant ----------

@doctorant_required
def mes_mobilites(request):
    mobilites = request.user.mobilites.all()
    return render(request, "mobilite/mes_mobilites.html", {"mobilites": mobilites})


@doctorant_required
def declarer_mobilite(request):
    if request.method == "POST":
        form = MobiliteForm(request.POST, request.FILES)
        if form.is_valid():
            mobilite = form.save(commit=False)
            mobilite.doctorant = request.user
            mobilite.save()
            messages.success(request, "Mobilité déclarée avec succès.")
            return redirect("mobilite:mes_mobilites")
    else:
        form = MobiliteForm()

    return render(request, "mobilite/declarer_mobilite.html", {"form": form})


@doctorant_required
def modifier_mobilite(request, pk):
    mobilite = get_object_or_404(Mobilite, pk=pk, doctorant=request.user)
    if request.method == "POST":
        form = MobiliteForm(request.POST, request.FILES, instance=mobilite)
        if form.is_valid():
            form.save()
            messages.success(request, "Mobilité mise à jour.")
            return redirect("mobilite:mes_mobilites")
    else:
        form = MobiliteForm(instance=mobilite)

    return render(
        request, "mobilite/modifier_mobilite.html", {"form": form, "mobilite": mobilite}
    )


# ---------- Côté SSAD ----------

@ssad_required
def vue_globale(request):
    mobilites = Mobilite.objects.select_related("doctorant").all()

    form = FiltreMobiliteForm(request.GET or None)
    if form.is_valid():
        if form.cleaned_data["annee_premiere_inscription"]:
            mobilites = mobilites.filter(
                doctorant__annee_premiere_inscription=form.cleaned_data["annee_premiere_inscription"]
            )
        if form.cleaned_data["annee_mobilite"]:
            mobilites = mobilites.filter(
                annee_mobilite=form.cleaned_data["annee_mobilite"]
            )
        if form.cleaned_data["type_mobilite"]:
            mobilites = mobilites.filter(
                type_mobilite=form.cleaned_data["type_mobilite"]
            )

    return render(
        request, "mobilite/vue_globale.html", {"mobilites": mobilites, "form": form}
    )


@ssad_required
def detail_doctorant(request, doctorant_id):
    mobilites = Mobilite.objects.filter(doctorant_id=doctorant_id).select_related(
        "doctorant"
    )
    doctorant = mobilites.first().doctorant if mobilites.exists() else None
    return render(
        request,
        "mobilite/detail_doctorant.html",
        {"mobilites": mobilites, "doctorant": doctorant},
    )

FOREST_RGB = RGBColor(0x1B, 0x43, 0x32)


def _mobilites_filtrees(request):
    """Applique les filtres GET (form FiltreMobiliteForm) à un queryset
    de Mobilite, réutilisé par le tableau de bord, la vue globale et
    les deux exports pour rester cohérents."""
    mobilites = Mobilite.objects.select_related("doctorant").all()
    form = FiltreMobiliteForm(request.GET or None)

    if form.is_valid():
        if form.cleaned_data["annee_mobilite"]:
            mobilites = mobilites.filter(
                annee_mobilite=form.cleaned_data["annee_mobilite"]
            )
        if form.cleaned_data["type_mobilite"]:
            mobilites = mobilites.filter(
                type_mobilite=form.cleaned_data["type_mobilite"]
            )
        if form.cleaned_data["structure_accueil"]:
            mobilites = mobilites.filter(
                structure_accueil__icontains=form.cleaned_data["structure_accueil"]
            )
        if form.cleaned_data["annee_premiere_inscription"]:
            mobilites = mobilites.filter(
                doctorant__annee_premiere_inscription=form.cleaned_data["annee_premiere_inscription"]
            )

    return mobilites, form


@ssad_required
def tableau_bord(request):
    mobilites, form = _mobilites_filtrees(request)

    nb_mobilites = mobilites.count()
    nb_doctorants = mobilites.values("doctorant").distinct().count()
    nb_structures = mobilites.values("structure_accueil").distinct().count()

    par_type = (
        mobilites.values("type_mobilite")
        .annotate(total=Count("id"))
        .order_by("-total")
    )
    # Ajoute le libellé lisible (get_FOO_display n'existe que sur l'instance)
    labels_type = dict(Mobilite.TypeMobilite.choices)
    par_type = [
        {"code": row["type_mobilite"], "label": labels_type.get(row["type_mobilite"], row["type_mobilite"]),
         "total": row["total"],
         "pct": round(100 * row["total"] / nb_mobilites) if nb_mobilites else 0}
        for row in par_type
    ]

    par_annee = (
        mobilites.values("annee_mobilite")
        .annotate(total=Count("id"))
        .order_by("annee_mobilite")
    )
    max_annee = max([row["total"] for row in par_annee], default=1) or 1
    par_annee = [
        {**row, "pct_hauteur": round(100 * row["total"] / max_annee)}
        for row in par_annee
    ]

    par_structure = (
        mobilites.values("structure_accueil")
        .annotate(total=Count("id"))
        .order_by("-total")[:8]
    )

    return render(
        request,
        "mobilite/tableau_bord.html",
        {
            "form": form,
            "mobilites": mobilites,
            "nb_mobilites": nb_mobilites,
            "nb_doctorants": nb_doctorants,
            "nb_structures": nb_structures,
            "par_type": par_type,
            "par_annee": par_annee,
            "par_structure": par_structure,
        },
    )


@ssad_required
def export_mobilites_pdf(request):
    """Export des mobilités filtrées en PDF - WeasyPrint importé ici pour éviter libgobject"""
    try:
        from weasyprint import HTML
    except OSError as e:
        if "libgobject" in str(e):
            # Fallback: retourner HTML ou messages d'erreur plutôt que PDF
            return HttpResponse(
                f"Erreur: Les dépendances système pour la génération PDF (WeasyPrint) ne sont pas disponibles sur votre système. "
                f"<br><strong>Solution:</strong> Sur Windows, installez GTK+ runtime ou utilisez une alternative."
                f"<br><br><small>Détail technique: {str(e)}</small>",
                status=503,
                content_type="text/html; charset=utf-8"
            )
        raise

    mobilites, form = _mobilites_filtrees(request)

    html_string = render_to_string(
        "mobilite/export_mobilites_pdf.html",
        {
            "mobilites": mobilites,
            "nb_mobilites": mobilites.count(),
            "nb_doctorants": mobilites.values("doctorant").distinct().count(),
            "date_generation": datetime.now(),
            "form": form,
        },
    )

    pdf_bytes = HTML(string=html_string, base_url=request.build_absolute_uri("/")).write_pdf()

    response = HttpResponse(pdf_bytes, content_type="application/pdf")
    nom_fichier = f"rapport_mobilites_{datetime.now():%Y%m%d}.pdf"
    response["Content-Disposition"] = f'attachment; filename="{nom_fichier}"'
    return response


@ssad_required
def export_mobilites_word(request):
    mobilites, form = _mobilites_filtrees(request)

    document = Document()

    # Titre
    titre = document.add_heading("Rapport de mobilité — EDSAE", level=1)
    for run in titre.runs:
        run.font.color.rgb = FOREST_RGB

    sous_titre = document.add_paragraph(
        f"École Doctorale des Sciences Agronomiques et de l'Eau — généré le "
        f"{datetime.now():%d/%m/%Y à %H:%M}"
    )
    sous_titre.runs[0].font.size = Pt(9)
    sous_titre.runs[0].font.color.rgb = RGBColor(0x5C, 0x6B, 0x62)

    document.add_paragraph()

    # Résumé chiffré
    resume = document.add_paragraph()
    resume.add_run(
        f"{mobilites.count()} mobilité(s) déclarée(s) — "
        f"{mobilites.values('doctorant').distinct().count()} doctorant(s) concerné(s)."
    ).bold = True

    document.add_paragraph()

    # Tableau détaillé
    colonnes = ["Doctorant", "Promotion", "Année", "Type", "Structure d'accueil", "Financement", "Période"]
    table = document.add_table(rows=1, cols=len(colonnes))
    table.style = "Light Grid Accent 1"

    hdr_cells = table.rows[0].cells
    for i, col in enumerate(colonnes):
        hdr_cells[i].text = col
        for p in hdr_cells[i].paragraphs:
            for run in p.runs:
                run.font.bold = True
                run.font.size = Pt(10)

    for m in mobilites:
        periode = ""
        if m.date_debut or m.date_fin:
            debut = m.date_debut.strftime("%d/%m/%Y") if m.date_debut else "?"
            fin = m.date_fin.strftime("%d/%m/%Y") if m.date_fin else "?"
            periode = f"{debut} → {fin}"

        row_cells = table.add_row().cells
        row_cells[0].text = str(m.doctorant)
        row_cells[1].text = str(m.doctorant.annee_premiere_inscription or "")
        row_cells[2].text = str(m.annee_mobilite)
        row_cells[3].text = m.get_type_mobilite_display()
        row_cells[4].text = m.structure_accueil
        row_cells[5].text = m.financement
        row_cells[6].text = periode
        for cell in row_cells:
            for p in cell.paragraphs:
                for run in p.runs:
                    run.font.size = Pt(9)

    document.add_paragraph()
    note = document.add_paragraph(
        "Ce rapport est informatif : il ne constitue pas une validation des mobilités déclarées."
    )
    note.runs[0].font.size = Pt(8)
    note.runs[0].font.italic = True

    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )
    nom_fichier = f"rapport_mobilites_{datetime.now():%Y%m%d}.docx"
    response["Content-Disposition"] = f'attachment; filename="{nom_fichier}"'
    document.save(response)
    return response