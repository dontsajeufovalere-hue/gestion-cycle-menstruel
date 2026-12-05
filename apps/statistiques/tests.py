from datetime import date
from unittest.mock import patch

from rest_framework.test import APITestCase

from apps.comptes.models import Utilisateur
from apps.menstruations.services import MenstruationService
from apps.sopk.models import ManifestationSOPK, SuiviManifestationSOPK, SuiviSOPK
from apps.suivi_quotidien.models import EnregistrementHumeur, EnregistrementSymptome, Humeur, Symptome

from .services import debut_de_periode, moyenne_1_decimale, reculer_mois

BASE = "/api/v1/statistiques"
AUJOURDHUI = date(2026, 12, 11)


class BaseStatistiques(APITestCase):
    def setUp(self):
        patcher = patch("django.utils.timezone.localdate", return_value=AUJOURDHUI)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.u = Utilisateur.objects.create_user(email="u@exemple.cm", password="motdepasse1")
        self.autre = Utilisateur.objects.create_user(email="b@exemple.cm", password="motdepasse1")
        self.client.force_authenticate(self.u)

    def menstruations(self, utilisateur=None):
        """Quatre menstruations : cycles réels de 30, 31 et 30 jours ; le cycle de décembre est en cours."""
        for jour, duree in (
            (date(2026, 9, 10), 5),
            (date(2026, 10, 10), 4),
            (date(2026, 11, 10), 5),
            (date(2026, 12, 10), 4),
        ):
            MenstruationService.creer(utilisateur or self.u, jour, duree)

    def get(self, route, **params):
        return self.client.get(f"{BASE}/{route}/", params)


class OutilsTests(APITestCase):
    def test_reculer_mois(self):
        self.assertEqual(reculer_mois(date(2026, 12, 11), 3), date(2026, 9, 11))
        self.assertEqual(reculer_mois(date(2026, 3, 31), 1), date(2026, 2, 28))
        self.assertEqual(reculer_mois(date(2026, 1, 15), 2), date(2025, 11, 15))
        self.assertEqual(reculer_mois(date(2024, 3, 31), 1), date(2024, 2, 29))

    def test_debut_de_periode(self):
        with patch("django.utils.timezone.localdate", return_value=AUJOURDHUI):
            self.assertEqual(debut_de_periode("1M"), date(2026, 11, 11))
            self.assertEqual(debut_de_periode("6M"), date(2026, 6, 11))
            self.assertIsNone(debut_de_periode("TOUT"))

    def test_moyenne_a_une_decimale(self):
        self.assertIsNone(moyenne_1_decimale([]))
        self.assertEqual(moyenne_1_decimale([30, 29]), 29.5)
        self.assertEqual(moyenne_1_decimale([3, 4, 5, 1]), 3.3)  # 3,25 arrondi vers le haut
        self.assertEqual(moyenne_1_decimale([30, 31, 30]), 30.3)
        self.assertEqual(moyenne_1_decimale([4]), 4.0)


class AccesEtPeriodeTests(BaseStatistiques):
    def test_connexion_requise(self):
        self.client.force_authenticate(None)
        for route in ("tableau-de-bord", "cycles", "symptomes", "humeurs", "sopk"):
            r = self.get(route)
            self.assertEqual(r.status_code, 401, route)
            self.assertEqual(r.json()["code"], "TOKEN_INVALIDE")

    def test_periode_invalide(self):
        for route in ("tableau-de-bord", "cycles", "symptomes", "humeurs"):
            r = self.get(route, periode="2M")
            self.assertEqual(r.status_code, 400, route)
            self.assertEqual(r.json()["code"], "VALIDATION_ERROR")
            self.assertIn("periode", r.json()["details"])

    def test_periode_par_defaut_et_casse(self):
        self.assertEqual(self.get("cycles").json()["periode"], "3M")
        self.assertEqual(self.get("cycles", periode="6m").json()["periode"], "6M")
        self.assertEqual(self.get("cycles", periode="tout").json()["periode"], "TOUT")


class CyclesTests(BaseStatistiques):
    def test_cycles_reels_sur_six_mois(self):
        self.menstruations()
        r = self.get("cycles", periode="6M")
        self.assertEqual(r.status_code, 200, r.content)
        corps = r.json()
        self.assertEqual([c["dateDebut"] for c in corps["cycles"]], ["2026-09-10", "2026-10-10", "2026-11-10"])
        self.assertEqual([c["dureeCycle"] for c in corps["cycles"]], [30, 31, 30])
        self.assertEqual([c["dureeRegles"] for c in corps["cycles"]], [5, 4, 5])
        self.assertEqual(set(corps["cycles"][0]), {"menstruationId", "dateDebut", "dureeCycle", "dureeRegles"})
        self.assertEqual(corps["moyennes"], {"dureeCycle": 30.3, "dureeRegles": 4.7})
        self.assertNotIn("message", corps)

    def test_le_cycle_en_cours_n_est_pas_compte(self):
        self.menstruations()
        dates = [c["dateDebut"] for c in self.get("cycles", periode="TOUT").json()["cycles"]]
        self.assertNotIn("2026-12-10", dates)  # sa fin n'est qu'estimée

    def test_la_periode_filtre_par_date_de_debut(self):
        self.menstruations()
        # 3M : depuis le 11 septembre -> octobre (31 j, 4 j) et novembre (30 j, 5 j)
        corps = self.get("cycles").json()
        self.assertEqual([c["dateDebut"] for c in corps["cycles"]], ["2026-10-10", "2026-11-10"])
        self.assertEqual(corps["moyennes"], {"dureeCycle": 30.5, "dureeRegles": 4.5})
        # 1M : depuis le 11 novembre -> aucun cycle complet
        corps = self.get("cycles", periode="1M").json()
        self.assertEqual(corps["cycles"], [])
        self.assertIsNone(corps["moyennes"])
        self.assertIn("période plus longue", corps["message"])

    def test_moins_de_deux_menstruations(self):
        corps = self.get("cycles").json()
        self.assertEqual((corps["cycles"], corps["moyennes"]), ([], None))
        self.assertIn("au moins deux menstruations", corps["message"])
        MenstruationService.creer(self.u, date(2026, 12, 1), 5)
        corps = self.get("cycles").json()
        self.assertEqual(corps["cycles"], [])
        self.assertIn("au moins deux menstruations", corps["message"])

    def test_les_cycles_d_une_autre_utilisatrice_sont_ignores(self):
        self.menstruations(self.autre)
        corps = self.get("cycles", periode="TOUT").json()
        self.assertEqual(corps["cycles"], [])
        self.assertIsNone(corps["moyennes"])


class SymptomesHumeursTests(BaseStatistiques):
    def setUp(self):
        super().setUp()
        self.crampes = Symptome.objects.create(nom="Douleurs abdominales")
        self.migraine = Symptome.objects.create(nom="Migraine")
        self.joyeuse = Humeur.objects.create(nom="Joyeuse")
        self.triste = Humeur.objects.create(nom="Triste")

    def symptome(self, element, jour, intensite, utilisateur=None):
        return EnregistrementSymptome.objects.create(
            utilisateur=utilisateur or self.u, symptome=element, date_observation=jour, intensite=intensite
        )

    def humeur(self, element, jour, intensite, utilisateur=None):
        return EnregistrementHumeur.objects.create(
            utilisateur=utilisateur or self.u, humeur=element, date_observation=jour, intensite=intensite
        )

    def test_frequence_et_intensite_moyenne_par_symptome(self):
        for jour, intensite in ((date(2026, 12, 1), 3), (date(2026, 12, 5), 4), (date(2026, 12, 10), 5)):
            self.symptome(self.crampes, jour, intensite)
        self.symptome(self.migraine, date(2026, 12, 5), 2)
        self.symptome(self.crampes, date(2026, 12, 2), 4, utilisateur=self.autre)  # pas les siens
        r = self.get("symptomes")
        self.assertEqual(r.status_code, 200, r.content)
        corps = r.json()
        self.assertEqual(corps["periode"], "3M")
        self.assertEqual(
            corps["symptomes"],
            [
                {
                    "symptome": {"id": str(self.crampes.pk), "nom": "Douleurs abdominales"},
                    "frequence": 3,
                    "intensiteMoyenne": 4.0,
                },
                {
                    "symptome": {"id": str(self.migraine.pk), "nom": "Migraine"},
                    "frequence": 1,
                    "intensiteMoyenne": 2.0,
                },
            ],
        )
        self.assertNotIn("message", corps)

    def test_la_periode_exclut_les_anciens_enregistrements(self):
        self.symptome(self.crampes, date(2026, 12, 10), 5)
        self.symptome(self.crampes, date(2026, 5, 1), 1)  # hors des 3 derniers mois
        trois_mois = self.get("symptomes").json()["symptomes"][0]
        self.assertEqual((trois_mois["frequence"], trois_mois["intensiteMoyenne"]), (1, 5.0))
        tout = self.get("symptomes", periode="TOUT").json()["symptomes"][0]
        self.assertEqual((tout["frequence"], tout["intensiteMoyenne"]), (2, 3.0))

    def test_l_ordre_va_du_plus_frequent_au_moins_frequent_puis_par_nom(self):
        self.symptome(self.migraine, date(2026, 12, 1), 3)
        self.symptome(self.migraine, date(2026, 12, 2), 3)
        self.symptome(self.crampes, date(2026, 12, 1), 3)
        noms = [e["symptome"]["nom"] for e in self.get("symptomes").json()["symptomes"]]
        self.assertEqual(noms, ["Migraine", "Douleurs abdominales"])

    def test_aucun_symptome(self):
        corps = self.get("symptomes").json()
        self.assertEqual(corps["symptomes"], [])
        self.assertIn("Aucun symptôme", corps["message"])

    def test_evolution_de_l_intensite_par_humeur(self):
        self.humeur(self.joyeuse, date(2026, 12, 8), 4)
        self.humeur(self.joyeuse, date(2026, 12, 2), 2)
        self.humeur(self.triste, date(2026, 12, 5), 1)
        self.humeur(self.triste, date(2026, 12, 6), 3, utilisateur=self.autre)
        corps = self.get("humeurs").json()
        joyeuse = corps["humeurs"][0]
        self.assertEqual(joyeuse["humeur"], {"id": str(self.joyeuse.pk), "nom": "Joyeuse"})
        self.assertEqual(joyeuse["frequence"], 2)
        self.assertEqual(joyeuse["intensiteMoyenne"], 3.0)
        self.assertEqual(  # suite chronologique, du plus ancien au plus récent
            joyeuse["evolution"],
            [{"date": "2026-12-02", "intensite": 2}, {"date": "2026-12-08", "intensite": 4}],
        )
        self.assertEqual(len(corps["humeurs"]), 2)
        self.assertEqual(corps["humeurs"][1]["evolution"], [{"date": "2026-12-05", "intensite": 1}])

    def test_aucune_humeur(self):
        corps = self.get("humeurs").json()
        self.assertEqual(corps["humeurs"], [])
        self.assertIn("Aucune humeur", corps["message"])


class SopkTests(BaseStatistiques):
    def setUp(self):
        super().setUp()
        self.acne = ManifestationSOPK.objects.create(nom="Acné")

    def declarer(self):
        return SuiviSOPK.objects.create(utilisateur=self.u)

    def test_exige_un_suivi_actif(self):
        r = self.get("sopk")
        self.assertEqual(r.status_code, 403)
        self.assertEqual(r.json()["code"], "SOPK_NON_ACTIVE")
        suivi = self.declarer()
        self.assertEqual(self.get("sopk").status_code, 200)
        SuiviSOPK.objects.filter(pk=suivi.pk).update(actif=False)
        self.assertEqual(self.get("sopk").json()["code"], "SOPK_NON_ACTIVE")

    def test_evolution_des_manifestations(self):
        suivi = self.declarer()
        SuiviManifestationSOPK.objects.create(suivi=suivi, manifestation=self.acne, date_observation=date(2026, 12, 3), intensite=2)
        SuiviManifestationSOPK.objects.create(suivi=suivi, manifestation=self.acne, date_observation=date(2026, 12, 9), intensite=4)
        corps = self.get("sopk").json()
        self.assertEqual(corps["periode"], "3M")
        entree = corps["manifestations"][0]
        self.assertEqual(entree["manifestation"], {"id": str(self.acne.pk), "nom": "Acné"})
        self.assertEqual(entree["frequence"], 2)
        self.assertEqual(entree["intensiteMoyenne"], 3.0)
        self.assertEqual(
            entree["evolution"],
            [{"date": "2026-12-03", "intensite": 2}, {"date": "2026-12-09", "intensite": 4}],
        )

    def test_aucune_manifestation(self):
        self.declarer()
        corps = self.get("sopk").json()
        self.assertEqual(corps["manifestations"], [])
        self.assertIn("Aucune manifestation", corps["message"])

    def test_les_observations_d_une_autre_sont_ignorees(self):
        self.declarer()
        autre_suivi = SuiviSOPK.objects.create(utilisateur=self.autre)
        SuiviManifestationSOPK.objects.create(suivi=autre_suivi, manifestation=self.acne, date_observation=date(2026, 12, 3), intensite=5)
        self.assertEqual(self.get("sopk").json()["manifestations"], [])


class TableauDeBordTests(BaseStatistiques):
    def test_tableau_vide(self):
        r = self.get("tableau-de-bord")
        self.assertEqual(r.status_code, 200, r.content)
        corps = r.json()
        self.assertEqual(
            set(corps),
            {"periode", "prediction", "derniereMenstruation", "moyennes", "derniersSymptomes", "dernieresHumeurs"},
        )
        self.assertFalse(corps["prediction"]["predictionPossible"])
        self.assertIsNone(corps["derniereMenstruation"])
        self.assertIsNone(corps["moyennes"])
        self.assertEqual(corps["derniersSymptomes"], [])
        self.assertEqual(corps["dernieresHumeurs"], [])

    def test_tableau_complet(self):
        self.menstruations()
        crampes = Symptome.objects.create(nom="Douleurs abdominales")
        humeur = Humeur.objects.create(nom="Joyeuse")
        for jour in range(1, 8):  # sept saisies : seules les cinq dernières sont renvoyées
            EnregistrementSymptome.objects.create(
                utilisateur=self.u, symptome=crampes, date_observation=date(2026, 12, jour), intensite=3
            )
        EnregistrementHumeur.objects.create(
            utilisateur=self.u, humeur=humeur, date_observation=date(2026, 12, 9), intensite=4
        )
        corps = self.get("tableau-de-bord").json()
        self.assertEqual(corps["derniereMenstruation"]["dateDebut"], "2026-12-10")
        self.assertEqual(corps["derniereMenstruation"]["finRegles"], "2026-12-13")
        self.assertTrue(corps["prediction"]["predictionPossible"])
        self.assertEqual(corps["prediction"]["type"], "COMPLETE")
        self.assertEqual(corps["moyennes"], {"dureeCycle": 30.5, "dureeRegles": 4.5})  # 3 derniers mois
        dates = [e["dateObservation"] for e in corps["derniersSymptomes"]]
        self.assertEqual(dates, ["2026-12-07", "2026-12-06", "2026-12-05", "2026-12-04", "2026-12-03"])
        self.assertEqual(corps["derniersSymptomes"][0]["symptome"]["nom"], "Douleurs abdominales")
        self.assertEqual(corps["dernieresHumeurs"][0]["humeur"]["nom"], "Joyeuse")

    def test_la_periode_modifie_les_moyennes(self):
        self.menstruations()
        self.assertEqual(self.get("tableau-de-bord", periode="TOUT").json()["moyennes"], {"dureeCycle": 30.3, "dureeRegles": 4.7})

    def test_les_donnees_d_une_autre_sont_ignorees(self):
        self.menstruations(self.autre)
        corps = self.get("tableau-de-bord").json()
        self.assertIsNone(corps["derniereMenstruation"])
        self.assertFalse(corps["prediction"]["predictionPossible"])
