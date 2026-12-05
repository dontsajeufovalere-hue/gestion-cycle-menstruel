from datetime import date
from unittest.mock import patch

from rest_framework.test import APITestCase

from apps.comptes.models import Utilisateur

from .models import ManifestationSOPK, SuiviManifestationSOPK, SuiviSOPK

BASE = "/api/v1"


class BaseSopk(APITestCase):
    def setUp(self):
        patcher = patch("django.utils.timezone.localdate", return_value=date(2026, 12, 11))
        patcher.start()
        self.addCleanup(patcher.stop)
        self.u = Utilisateur.objects.create_user(email="u@exemple.cm", password="motdepasse1")
        self.autre = Utilisateur.objects.create_user(email="b@exemple.cm", password="motdepasse1")
        self.client.force_authenticate(self.u)
        self.acne = ManifestationSOPK.objects.create(nom="Acné", description="Boutons persistants")
        self.cheveux = ManifestationSOPK.objects.create(nom="Chute de cheveux")

    def declarer(self):
        return self.client.post(f"{BASE}/sopk/", format="json")

    def observer(self, manifestation=None, jour="2026-12-05", intensite=3, **extra):
        return self.client.post(
            f"{BASE}/sopk/observations/",
            {
                "manifestation": str((manifestation or self.acne).pk),
                "dateObservation": jour,
                "intensite": intensite,
                **extra,
            },
            format="json",
        )


class SuiviSopkTests(BaseSopk):
    def test_404_tant_que_le_suivi_n_est_pas_declare(self):
        r = self.client.get(f"{BASE}/sopk/")
        self.assertEqual(r.status_code, 404)
        self.assertEqual(r.json()["code"], "INTROUVABLE")
        self.assertEqual(self.client.patch(f"{BASE}/sopk/", {"actif": False}, format="json").status_code, 404)
        self.assertEqual(self.client.delete(f"{BASE}/sopk/").status_code, 404)

    def test_declaration_sans_corps(self):
        r = self.declarer()
        self.assertEqual(r.status_code, 201, r.content)
        corps = r.json()
        self.assertEqual(set(corps), {"id", "dateDeclaration", "actif"})
        self.assertTrue(corps["actif"])
        self.assertRegex(corps["dateDeclaration"], r"^\d{4}-\d{2}-\d{2}$")
        self.assertTrue(SuiviSOPK.objects.filter(utilisateur=self.u).exists())
        self.assertEqual(self.client.get(f"{BASE}/sopk/").json()["id"], corps["id"])

    def test_une_seule_declaration(self):
        self.declarer()
        r = self.declarer()
        self.assertEqual(r.status_code, 409)
        self.assertEqual(r.json()["code"], "SOPK_DEJA_DECLARE")
        self.assertEqual(SuiviSOPK.objects.count(), 1)

    def test_le_corps_de_la_declaration_est_ignore(self):
        r = self.client.post(f"{BASE}/sopk/", {"actif": False, "utilisateur": str(self.autre.pk)}, format="json")
        self.assertEqual(r.status_code, 201)
        self.assertTrue(r.json()["actif"])
        self.assertEqual(SuiviSOPK.objects.get().utilisateur, self.u)

    def test_pause_et_reprise_conservent_l_historique(self):
        self.declarer()
        self.observer()
        r = self.client.patch(f"{BASE}/sopk/", {"actif": False}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertFalse(r.json()["actif"])
        self.assertEqual(SuiviManifestationSOPK.objects.count(), 1)  # historique conservé
        r = self.client.patch(f"{BASE}/sopk/", {"actif": True}, format="json")
        self.assertTrue(r.json()["actif"])
        self.assertEqual(self.client.get(f"{BASE}/sopk/observations/").json()["count"], 1)

    def test_patch_exige_actif(self):
        self.declarer()
        r = self.client.patch(f"{BASE}/sopk/", {}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.json()["code"], "VALIDATION_ERROR")
        self.assertIn("actif", r.json()["details"])

    def test_suppression_efface_le_suivi_et_ses_observations(self):
        self.declarer()
        self.observer()
        self.observer(self.cheveux)
        self.assertEqual(self.client.delete(f"{BASE}/sopk/").status_code, 204)
        self.assertFalse(SuiviSOPK.objects.exists())
        self.assertFalse(SuiviManifestationSOPK.objects.exists())
        self.assertEqual(self.client.get(f"{BASE}/sopk/").status_code, 404)
        self.assertEqual(self.declarer().status_code, 201)  # on peut redéclarer ensuite

    def test_chaque_utilisatrice_a_son_suivi(self):
        self.declarer()
        self.client.force_authenticate(self.autre)
        self.assertEqual(self.client.get(f"{BASE}/sopk/").status_code, 404)
        self.assertEqual(self.declarer().status_code, 201)
        self.assertEqual(SuiviSOPK.objects.count(), 2)

    def test_connexion_requise(self):
        self.client.force_authenticate(None)
        for methode in (self.client.get, self.client.post, self.client.patch, self.client.delete):
            r = methode(f"{BASE}/sopk/")
            self.assertEqual(r.status_code, 401)
            self.assertEqual(r.json()["code"], "TOKEN_INVALIDE")

    def test_anciennes_routes_supprimees(self):
        self.assertEqual(self.client.get(f"{BASE}/suivis-sopk/").status_code, 404)
        self.assertEqual(self.client.get(f"{BASE}/observations-sopk/").status_code, 404)


class ObservationsSopkTests(BaseSopk):
    def test_403_sans_suivi_actif_sur_toutes_les_routes(self):
        for reponse in (
            self.client.get(f"{BASE}/sopk/observations/"),
            self.observer(),
            self.client.get(f"{BASE}/sopk/observations/00000000-0000-0000-0000-000000000000/"),
        ):
            self.assertEqual(reponse.status_code, 403)
            self.assertEqual(reponse.json()["code"], "SOPK_NON_ACTIVE")
        self.declarer()
        self.client.patch(f"{BASE}/sopk/", {"actif": False}, format="json")
        r = self.observer()
        self.assertEqual(r.status_code, 403)
        self.assertEqual(r.json()["code"], "SOPK_NON_ACTIVE")
        self.assertEqual(SuiviManifestationSOPK.objects.count(), 0)

    def test_creation_avec_la_manifestation_detaillee(self):
        self.declarer()
        r = self.observer(zonesConcernees="visage, dos")
        self.assertEqual(r.status_code, 201, r.content)
        corps = r.json()
        self.assertEqual(
            set(corps), {"id", "manifestation", "dateObservation", "intensite", "zonesConcernees"}
        )
        self.assertEqual(corps["manifestation"], {"id": str(self.acne.pk), "nom": "Acné"})
        self.assertEqual(corps["zonesConcernees"], "visage, dos")
        self.assertEqual(self.observer(self.cheveux).json()["zonesConcernees"], "")  # facultatif

    def test_meme_manifestation_meme_jour_met_a_jour(self):
        self.declarer()
        premiere = self.observer(intensite=2, zonesConcernees="visage")
        self.assertEqual(premiere.status_code, 201)
        seconde = self.observer(intensite=4, zonesConcernees="visage, dos")
        self.assertEqual(seconde.status_code, 200, seconde.content)
        self.assertEqual(seconde.json()["id"], premiere.json()["id"])
        self.assertEqual(seconde.json()["intensite"], 4)
        self.assertEqual(seconde.json()["zonesConcernees"], "visage, dos")
        # sans zones envoyées, les zones existantes sont conservées
        troisieme = self.observer(intensite=5)
        self.assertEqual(troisieme.status_code, 200)
        self.assertEqual(troisieme.json()["zonesConcernees"], "visage, dos")
        self.assertEqual(SuiviManifestationSOPK.objects.count(), 1)

    def test_manifestations_differentes_ou_jours_differents(self):
        self.declarer()
        self.assertEqual(self.observer(self.acne).status_code, 201)
        self.assertEqual(self.observer(self.cheveux).status_code, 201)
        self.assertEqual(self.observer(self.acne, jour="2026-12-06").status_code, 201)

    def test_intensite_de_1_a_5(self):
        self.declarer()
        for mauvaise in (0, 6):
            r = self.observer(intensite=mauvaise)
            self.assertEqual(r.status_code, 400)
            self.assertEqual(r.json()["code"], "VALIDATION_ERROR")
            self.assertIn("intensite", r.json()["details"])

    def test_date_future_refusee_avec_un_jour_de_tolerance(self):
        self.declarer()
        r = self.observer(jour="2026-12-25")
        self.assertEqual(r.status_code, 400)
        self.assertIn("dateObservation", r.json()["details"])
        self.assertEqual(self.observer(jour="2026-12-12").status_code, 201)

    def test_manifestation_inactive_refusee(self):
        self.declarer()
        ManifestationSOPK.objects.filter(pk=self.acne.pk).update(actif=False)
        r = self.observer()
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.json()["code"], "ELEMENT_CATALOGUE_INACTIF")
        self.assertIn("manifestation", r.json()["details"])

    def test_ancienne_observation_reste_lisible_et_corrigeable(self):
        self.declarer()
        oid = self.observer(intensite=2).json()["id"]
        ManifestationSOPK.objects.filter(pk=self.acne.pk).update(actif=False)
        url = f"{BASE}/sopk/observations/{oid}/"
        self.assertEqual(self.client.get(url).json()["manifestation"]["nom"], "Acné")
        r = self.client.patch(url, {"intensite": 4}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()["intensite"], 4)

    def test_manifestation_inexistante(self):
        self.declarer()
        r = self.client.post(
            f"{BASE}/sopk/observations/",
            {"manifestation": "00000000-0000-0000-0000-000000000000", "dateObservation": "2026-12-05", "intensite": 3},
            format="json",
        )
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.json()["code"], "VALIDATION_ERROR")

    def test_lire_corriger_supprimer(self):
        self.declarer()
        oid = self.observer().json()["id"]
        url = f"{BASE}/sopk/observations/{oid}/"
        self.assertEqual(self.client.get(url).status_code, 200)
        r = self.client.patch(url, {"intensite": 5, "zonesConcernees": "cuir chevelu"}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["zonesConcernees"], "cuir chevelu")
        self.assertEqual(self.client.put(url, {}, format="json").status_code, 405)
        self.assertEqual(self.client.delete(url).status_code, 204)
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_corriger_ne_doit_pas_creer_de_doublon(self):
        self.declarer()
        self.observer(jour="2026-12-04")
        autre = self.observer(jour="2026-12-05").json()["id"]
        r = self.client.patch(
            f"{BASE}/sopk/observations/{autre}/", {"dateObservation": "2026-12-04"}, format="json"
        )
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.json()["code"], "VALIDATION_ERROR")

    def test_filtres_et_ordre(self):
        self.declarer()
        for jour in ("2026-12-01", "2026-12-05", "2026-12-10"):
            self.observer(self.acne, jour=jour)
        self.observer(self.cheveux, jour="2026-12-05")
        url = f"{BASE}/sopk/observations/"
        self.assertEqual(self.client.get(url).json()["results"][0]["dateObservation"], "2026-12-10")
        self.assertEqual(self.client.get(url, {"dateMin": "2026-12-02", "dateMax": "2026-12-09"}).json()["count"], 2)
        self.assertEqual(self.client.get(url, {"manifestation": str(self.cheveux.pk)}).json()["count"], 1)
        self.assertEqual(self.client.get(url, {"manifestation": "pas-un-uuid"}).status_code, 400)

    def test_les_observations_d_une_autre_sont_introuvables(self):
        self.declarer()
        oid = self.observer().json()["id"]
        self.client.force_authenticate(self.autre)
        self.declarer()
        self.assertEqual(self.client.get(f"{BASE}/sopk/observations/").json()["count"], 0)
        for reponse in (
            self.client.get(f"{BASE}/sopk/observations/{oid}/"),
            self.client.patch(f"{BASE}/sopk/observations/{oid}/", {"intensite": 1}, format="json"),
            self.client.delete(f"{BASE}/sopk/observations/{oid}/"),
        ):
            self.assertEqual(reponse.status_code, 404)
        # et une observation créée par B est bien rattachée au suivi de B
        self.assertEqual(self.observer().status_code, 201)
        self.assertEqual(SuiviManifestationSOPK.objects.get(suivi__utilisateur=self.autre).suivi.utilisateur, self.autre)
