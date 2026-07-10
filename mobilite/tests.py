from django.test import TestCase
from django.urls import reverse

from comptes.models import Role, Utilisateur
from .models import Mobilite


class RoleAndFilteringTests(TestCase):
    def setUp(self):
        self.ssad = Utilisateur.objects.create_user(
            email="ssad@example.com",
            password="Testpass123",
            nom="Durand",
            prenom="Alice",
            role=Role.SSAD,
            annee_premiere_inscription=2021,
        )
        self.doctorant = Utilisateur.objects.create_user(
            email="doctorant@example.com",
            password="Testpass123",
            nom="Martin",
            prenom="Jean",
            role=Role.DOCTORANT,
            annee_premiere_inscription=2020,
        )
        self.other_doctorant = Utilisateur.objects.create_user(
            email="autre-doctorant@example.com",
            password="Testpass123",
            nom="Petit",
            prenom="Luc",
            role=Role.DOCTORANT,
            annee_premiere_inscription=2021,
        )
        self.mobilite_match = Mobilite.objects.create(
            doctorant=self.doctorant,
            annee_mobilite=2024,
            type_mobilite=Mobilite.TypeMobilite.RECHERCHE,
            structure_accueil="CIRAD",
            financement="Bourse",
        )
        self.mobilite_other = Mobilite.objects.create(
            doctorant=self.other_doctorant,
            annee_mobilite=2023,
            type_mobilite=Mobilite.TypeMobilite.FORMATION,
            structure_accueil="Université Laval",
            financement="Autofinancement",
        )

    def test_ssad_property_returns_boolean(self):
        self.assertTrue(self.ssad.is_ssad)
        self.assertFalse(self.doctorant.is_ssad)

    def test_first_registration_year_is_converted_to_promotion_number(self):
        self.assertEqual(self.doctorant.promotion_label, "Promotion 3")
        self.assertEqual(self.ssad.promotion_label, "Promotion 4")

    def test_tableau_bord_filters_by_first_registration_year(self):
        self.client.force_login(self.ssad)
        response = self.client.get(reverse("mobilite:tableau_bord"), {"annee_premiere_inscription": 2020})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, f"{self.doctorant.prenom} {self.doctorant.nom}")
        self.assertNotContains(response, f"{self.other_doctorant.prenom} {self.other_doctorant.nom}")
