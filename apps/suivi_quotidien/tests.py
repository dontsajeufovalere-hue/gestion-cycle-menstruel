from datetime import date
from io import StringIO
from unittest.mock import patch

from django.core.management import call_command
from rest_framework.test import APITestCase

from apps.comptes.models import Utilisateur
from apps.sopk.models import ManifestationSOPK

from .models import EnregistrementHumeur, EnregistrementSymptome, Humeur, Symptome

BASE = "/api/v1"
AUJOURDHUI = date(2026, 12, 11)


class BaseSuivi(APITestCase):
    def setUp(self):
        patcher = patch("django.utils.timezone.localdate", return_value=AUJOURDHUI)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.u = Utilisateur.objects.create_user(email="u@exemple.cm", password="motdepasse1")
        self.admin = Utilisateur.objects.create_user(
            email="admin@exemple.cm", password="motdepasse1", role=Utilisateur.Role.SUPER_ADMIN
        )
        self.client.force_authenticate(self.u)
        self.crampes = Symptome.objects.create(
            nom="Douleurs abdominales", description="Crampes dans le bas du ventre"
        )
        self.migraine = Symptome.objects.create(nom="Migraine")
        self.joyeuse = Humeur.objects.create(nom="Joyeuse")

    def poster_symptome(self, symptome=None, jour="2026-12-11", intensite=4):
        return self.client.post(
            f"{BASE}/enregistrements-symptomes/",
            {"symptome": str((symptome or self.crampes).pk), "dateObservation": jour, "intensite": intensite},
            format="json",
        )

    def poster_humeur(self, humeur=None, jour="2026-12-11", intensite=3):
        return self.client.post(
            f"{BASE}/enregistrements-humeurs/",
            {"humeur": str((humeur or self.joyeuse).pk), "dateObservation": jour, "intensite": intensite},
            format="json",
        )


class CataloguesTests(BaseSuivi):
    def test_un_non_admin_ne_recoit_que_les_elements_actifs(self):
        Symptome.objects.create(nom="Retiré", actif=False)
        r = self.client.get(f"{BASE}/catalogues/symptomes/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["count"], 2)
        self.assertEqual(set(r.json()["results"][0]), {"id", "nom", "description", "actif"})
        humeurs = self.client.get(f"{BASE}/catalogues/humeurs/").json()["results"]
        self.assertEqual(set(humeurs[0]), {"id", "nom", "actif"})  # pas de description

    def test_le_super_admin_ajoute_modifie_et_desactive(self):
        self.client.force_authenticate(self.admin)
        r = self.client.post(
            f"{BASE}/catalogues/symptomes/", {"nom": "Vertiges", "description": "Malaise"}, format="json"
        )
        self.assertEqual(r.status_code, 201, r.content)
        sid = r.json()["id"]
        r = self.client.patch(f"{BASE}/catalogues/symptomes/{sid}/", {"actif": False}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertFalse(r.json()["actif"])
        self.assertEqual(self.client.get(f"{BASE}/catalogues/symptomes/").json()["count"], 3)  # admin voit tout
        self.client.force_authenticate(self.u)
        noms = [e["nom"] for e in self.client.get(f"{BASE}/catalogues/symptomes/").json()["results"]]
        self.assertNotIn("Vertiges", noms)  # désactivé : plus proposé

    def test_pas_de_suppression_ni_de_detail(self):
        self.client.force_authenticate(self.admin)
        url = f"{BASE}/catalogues/symptomes/{self.crampes.pk}/"
        self.assertEqual(self.client.delete(url).status_code, 405)
        self.assertEqual(self.client.get(url).status_code, 405)
        self.assertEqual(self.client.put(url, {"nom": "X"}, format="json").status_code, 405)
        self.assertTrue(Symptome.objects.filter(pk=self.crampes.pk).exists())

    def test_un_non_admin_ne_peut_pas_ecrire(self):
        r = self.client.post(f"{BASE}/catalogues/humeurs/", {"nom": "Rêveuse"}, format="json")
        self.assertEqual(r.status_code, 403)
        self.assertEqual(r.json()["code"], "ACCES_REFUSE")
        r = self.client.patch(
            f"{BASE}/catalogues/symptomes/{self.crampes.pk}/", {"actif": False}, format="json"
        )
        self.assertEqual(r.status_code, 403)
        self.assertEqual(r.json()["code"], "ACCES_REFUSE")

    def test_nom_en_double_refuse(self):
        self.client.force_authenticate(self.admin)
        r = self.client.post(f"{BASE}/catalogues/humeurs/", {"nom": "Joyeuse"}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.json()["code"], "VALIDATION_ERROR")
        self.assertIn("nom", r.json()["details"])

    def test_manifestations_sopk_sous_catalogues(self):
        ManifestationSOPK.objects.create(nom="Acné")
        r = self.client.get(f"{BASE}/catalogues/manifestations-sopk/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["count"], 1)
        self.assertEqual(self.client.get(f"{BASE}/manifestations-sopk/").status_code, 404)
        self.assertEqual(self.client.get(f"{BASE}/symptomes/").status_code, 404)  # ancienne route


class EnregistrementsSymptomesTests(BaseSuivi):
    def test_creation_avec_le_symptome_detaille(self):
        r = self.poster_symptome()
        self.assertEqual(r.status_code, 201, r.content)
        corps = r.json()
        self.assertEqual(set(corps), {"id", "symptome", "dateObservation", "intensite", "dateCreation"})
        self.assertEqual(
            corps["symptome"], {"id": str(self.crampes.pk), "nom": "Douleurs abdominales"}
        )
        self.assertEqual(corps["intensite"], 4)

    def test_meme_element_meme_jour_met_a_jour_l_intensite(self):
        premier = self.poster_symptome(intensite=2)
        self.assertEqual(premier.status_code, 201)
        second = self.poster_symptome(intensite=5)
        self.assertEqual(second.status_code, 200, second.content)
        self.assertEqual(second.json()["id"], premier.json()["id"])
        self.assertEqual(second.json()["intensite"], 5)
        self.assertEqual(EnregistrementSymptome.objects.count(), 1)

    def test_elements_differents_ou_jours_differents_autorises(self):
        self.assertEqual(self.poster_symptome(self.crampes).status_code, 201)
        self.assertEqual(self.poster_symptome(self.migraine).status_code, 201)
        self.assertEqual(self.poster_symptome(self.crampes, jour="2026-12-10").status_code, 201)
        self.assertEqual(EnregistrementSymptome.objects.count(), 3)

    def test_intensite_de_1_a_5(self):
        for mauvaise in (0, 6):
            r = self.poster_symptome(intensite=mauvaise)
            self.assertEqual(r.status_code, 400)
            self.assertEqual(r.json()["code"], "VALIDATION_ERROR")
            self.assertIn("intensite", r.json()["details"])
        self.assertEqual(self.poster_symptome(intensite=1).status_code, 201)
        self.assertEqual(self.poster_symptome(self.migraine, intensite=5).status_code, 201)

    def test_date_future_refusee_avec_un_jour_de_tolerance(self):
        r = self.poster_symptome(jour="2026-12-20")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.json()["code"], "VALIDATION_ERROR")
        self.assertIn("dateObservation", r.json()["details"])
        self.assertEqual(self.poster_symptome(jour="2026-12-12").status_code, 201)

    def test_element_inactif_refuse(self):
        Symptome.objects.filter(pk=self.crampes.pk).update(actif=False)
        r = self.poster_symptome()
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.json()["code"], "ELEMENT_CATALOGUE_INACTIF")
        self.assertIn("symptome", r.json()["details"])
        self.assertEqual(EnregistrementSymptome.objects.count(), 0)

    def test_element_desactive_apres_coup(self):
        enregistrement = self.poster_symptome(intensite=2).json()["id"]
        Symptome.objects.filter(pk=self.crampes.pk).update(actif=False)
        # on ne peut plus l'enregistrer de nouveau, même pour « mettre à jour »
        self.assertEqual(self.poster_symptome(intensite=3).json()["code"], "ELEMENT_CATALOGUE_INACTIF")
        # mais l'ancien enregistrement reste lisible et corrigeable
        url = f"{BASE}/enregistrements-symptomes/{enregistrement}/"
        self.assertEqual(self.client.get(url).json()["symptome"]["nom"], "Douleurs abdominales")
        r = self.client.patch(url, {"intensite": 3}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()["intensite"], 3)

    def test_element_inexistant(self):
        r = self.client.post(
            f"{BASE}/enregistrements-symptomes/",
            {"symptome": "00000000-0000-0000-0000-000000000000", "dateObservation": "2026-12-11", "intensite": 3},
            format="json",
        )
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.json()["code"], "VALIDATION_ERROR")

    def test_corriger_et_supprimer(self):
        eid = self.poster_symptome().json()["id"]
        url = f"{BASE}/enregistrements-symptomes/{eid}/"
        r = self.client.patch(url, {"intensite": 1}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["intensite"], 1)
        self.assertEqual(self.client.put(url, {}, format="json").status_code, 405)
        self.assertEqual(self.client.delete(url).status_code, 204)
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_corriger_ne_doit_pas_creer_de_doublon(self):
        self.poster_symptome(jour="2026-12-10")
        autre = self.poster_symptome(jour="2026-12-11").json()["id"]
        r = self.client.patch(
            f"{BASE}/enregistrements-symptomes/{autre}/", {"dateObservation": "2026-12-10"}, format="json"
        )
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.json()["code"], "VALIDATION_ERROR")
        r = self.client.patch(
            f"{BASE}/enregistrements-symptomes/{autre}/", {"symptome": str(self.migraine.pk)}, format="json"
        )
        self.assertEqual(r.status_code, 200)  # un autre élément le même jour reste permis

    def test_filtres_et_ordre(self):
        for jour in ("2026-12-01", "2026-12-05", "2026-12-10"):
            self.poster_symptome(self.crampes, jour=jour)
        self.poster_symptome(self.migraine, jour="2026-12-05")
        url = f"{BASE}/enregistrements-symptomes/"
        tout = self.client.get(url).json()["results"]
        self.assertEqual(tout[0]["dateObservation"], "2026-12-10")  # le plus récent d'abord
        entre = self.client.get(f"{url}?dateMin=2026-12-02&dateMax=2026-12-09").json()
        self.assertEqual(entre["count"], 2)
        self.assertEqual(self.client.get(f"{url}?symptome={self.migraine.pk}").json()["count"], 1)
        self.assertEqual(self.client.get(f"{url}?dateMin=2026-12-05").json()["count"], 3)
        self.assertEqual(self.client.get(f"{url}?symptome=pas-un-uuid").status_code, 400)


class EnregistrementsHumeursTests(BaseSuivi):
    def test_creation_mise_a_jour_et_detail(self):
        premier = self.poster_humeur(intensite=2)
        self.assertEqual(premier.status_code, 201, premier.content)
        self.assertEqual(premier.json()["humeur"], {"id": str(self.joyeuse.pk), "nom": "Joyeuse"})
        second = self.poster_humeur(intensite=4)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(second.json()["id"], premier.json()["id"])
        self.assertEqual(EnregistrementHumeur.objects.get().intensite, 4)

    def test_regles_communes(self):
        self.assertEqual(self.poster_humeur(intensite=9).status_code, 400)
        self.assertEqual(self.poster_humeur(jour="2027-01-30").status_code, 400)
        Humeur.objects.filter(pk=self.joyeuse.pk).update(actif=False)
        self.assertEqual(self.poster_humeur().json()["code"], "ELEMENT_CATALOGUE_INACTIF")

    def test_filtres(self):
        triste = Humeur.objects.create(nom="Triste")
        self.poster_humeur(self.joyeuse, jour="2026-12-03")
        self.poster_humeur(triste, jour="2026-12-08")
        url = f"{BASE}/enregistrements-humeurs/"
        self.assertEqual(self.client.get(f"{url}?humeur={triste.pk}").json()["count"], 1)
        self.assertEqual(self.client.get(f"{url}?dateMax=2026-12-05").json()["count"], 1)


class ChargerCataloguesTests(BaseSuivi):
    def charger(self):
        call_command("charger_catalogues", stdout=StringIO())

    def test_charge_les_catalogues_sans_doublon(self):
        self.charger()
        symptomes, humeurs = Symptome.objects.count(), Humeur.objects.count()
        manifestations = ManifestationSOPK.objects.count()
        self.assertGreater(symptomes, 5)
        self.assertGreater(humeurs, 5)
        self.assertGreater(manifestations, 5)
        self.charger()  # relancer ne change rien
        self.assertEqual(Symptome.objects.count(), symptomes)
        self.assertEqual(Humeur.objects.count(), humeurs)
        self.assertEqual(ManifestationSOPK.objects.count(), manifestations)

    def test_ne_modifie_jamais_un_element_existant(self):
        Symptome.objects.filter(pk=self.crampes.pk).update(description="Ma description", actif=False)
        self.charger()
        crampes = Symptome.objects.get(pk=self.crampes.pk)
        self.assertEqual(crampes.description, "Ma description")
        self.assertFalse(crampes.actif)
