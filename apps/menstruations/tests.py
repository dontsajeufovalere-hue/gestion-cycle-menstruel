import uuid
from datetime import date, timedelta
from unittest.mock import patch

from django.test import SimpleTestCase, TestCase
from rest_framework.test import APITestCase

from apps.comptes.models import Profil, Utilisateur
from common.exceptions import RegleMetierError

from . import calculs
from .models import CyclePrediction, Flux, Menstruation
from .services import CyclePredictionService, MenstruationService

AUJOURDHUI = date(2026, 12, 11)  # date « du jour » figée pour les tests


def aujourdhui(d=AUJOURDHUI):
    return patch("django.utils.timezone.localdate", return_value=d)


class CodeMixin:
    def assertCode(self, code, fonction, *args, **kwargs):
        with self.assertRaises(RegleMetierError) as ctx:
            fonction(*args, **kwargs)
        self.assertEqual(ctx.exception.code, code)
        return ctx.exception


class CalculsTests(SimpleTestCase):
    def test_moyenne_arrondie_moitie_vers_le_haut(self):
        self.assertEqual(calculs.moyenne_arrondie([5, 4]), 5)  # 4,5 -> 5
        self.assertEqual(calculs.moyenne_arrondie([30, 28]), 29)
        self.assertEqual(calculs.moyenne_arrondie([3, 3, 4]), 3)  # 3,33 -> 3
        self.assertIsNone(calculs.moyenne_arrondie([]))

    def test_exemple_chiffre_section_7_4(self):
        debuts = [date(2026, 11, 10), date(2026, 12, 10)]
        cycles = calculs.durees_cycles_reels(debuts)
        self.assertEqual(cycles, [30])
        p = calculs.calculer_prediction(debuts[-1], [5, 4], cycles, None)
        self.assertEqual(p.date_debut_estimee, date(2027, 1, 9))
        self.assertEqual(p.fin_regles_estimee, date(2027, 1, 13))
        self.assertEqual(p.date_fin_estimee, date(2027, 2, 7))
        self.assertEqual(p.duree_regles_estimee, 5)

    def test_message_variabilite(self):
        p = calculs.calculer_prediction(date(2026, 11, 10), [5, 5], [25, 40], None)
        self.assertIn("varient beaucoup", p.message_explicatif)


class BaseCas(CodeMixin, TestCase):
    def setUp(self):
        self.u = Utilisateur.objects.create_user(email="a@exemple.cm", password="motdepasse1")
        patcher = aujourdhui()
        patcher.start()
        self.addCleanup(patcher.stop)

    def profil(self, **kw):
        return Profil.objects.create(
            utilisateur=self.u, nom="N", prenom="P", pseudonyme="pp", **kw
        )

    def ajouter(self, debut, duree):
        return MenstruationService.creer(self.u, debut, duree)


class MenstruationServiceTests(BaseCas):
    def test_inscription_avec_duree_de_cycle(self):
        profil = self.profil(
            duree_cycle_habituelle=30,
            duree_regles_habituelle=5,
            date_debut_dernieres_menstruations=date(2026, 11, 10),
        )
        m = MenstruationService.creer_menstruation_inscription(profil)
        self.assertEqual(m.fin_regles, date(2026, 11, 14))
        self.assertEqual(m.date_fin, date(2026, 12, 9))
        p = CyclePredictionService.actuelle(self.u.pk)
        self.assertEqual(p.date_debut_estimee, date(2026, 12, 10))
        self.assertIsNotNone(p.date_fin_estimee)

    def test_inscription_sans_duree_de_cycle_donne_prediction_partielle(self):
        profil = self.profil(
            duree_regles_habituelle=5, date_debut_dernieres_menstruations=date(2026, 11, 10)
        )
        m = MenstruationService.creer_menstruation_inscription(profil)
        self.assertIsNone(m.date_fin)
        p = CyclePredictionService.actuelle(self.u.pk)
        self.assertIsNone(p.date_debut_estimee)
        self.assertIsNone(p.date_fin_estimee)
        self.assertIsNone(p.fin_regles_estimee)
        self.assertEqual(p.duree_regles_estimee, 5)

    def test_inscription_sans_date_ne_cree_rien(self):
        profil = self.profil()
        self.assertIsNone(MenstruationService.creer_menstruation_inscription(profil))
        self.assertFalse(Menstruation.objects.exists())
        self.assertFalse(CyclePrediction.objects.exists())

    def test_exemple_chiffre_complet(self):
        m1 = self.ajouter(date(2026, 11, 10), 5)
        m2 = self.ajouter(date(2026, 12, 10), 4)
        m1.refresh_from_db()
        self.assertEqual(m1.date_fin, date(2026, 12, 9))
        self.assertEqual(m2.fin_regles, date(2026, 12, 13))
        self.assertEqual(m2.date_fin, date(2027, 1, 8))  # début + 30 - 1
        p = CyclePredictionService.actuelle(self.u.pk)
        self.assertEqual(p.date_debut_estimee, date(2027, 1, 9))
        self.assertEqual(p.fin_regles_estimee, date(2027, 1, 13))
        self.assertEqual(p.date_fin_estimee, date(2027, 2, 7))
        self.assertEqual(p.duree_regles_estimee, 5)
        # dateFin de la plus récente = veille du début estimé de la suivante
        self.assertEqual(p.date_debut_estimee, m2.date_fin + timedelta(days=1))

    def test_la_duree_du_profil_n_entre_pas_dans_la_moyenne(self):
        self.profil(duree_cycle_habituelle=40)
        self.ajouter(date(2026, 11, 10), 5)
        m2 = self.ajouter(date(2026, 12, 10), 5)  # un cycle réel de 30 jours
        self.assertEqual(m2.date_fin, date(2027, 1, 8))  # 30, pas la moyenne avec 40

    def test_ajout_refuse_entre_deux_menstruations(self):
        self.ajouter(date(2026, 10, 10), 5)
        self.ajouter(date(2026, 12, 10), 4)
        self.assertCode("MENSTRUATION_AJOUT_INTERDIT", self.ajouter, date(2026, 11, 10), 5)

    def test_ajout_refuse_chevauchement_doublon_et_futur(self):
        self.ajouter(date(2026, 12, 10), 4)
        # dans les règles de la plus récente : le début ne suit pas leur fin
        self.assertCode("MENSTRUATION_AJOUT_INTERDIT", self.ajouter, date(2026, 12, 12), 3)
        self.assertCode("MENSTRUATION_EN_DOUBLE", self.ajouter, date(2026, 12, 10), 3)
        self.assertCode("VALIDATION_ERROR", self.ajouter, date(2026, 12, 13), 3)  # après demain

    def test_ajout_avant_la_premiere(self):
        premiere = self.ajouter(date(2026, 12, 10), 4)
        # finirait le 12 déc. : recouvre la menstruation du 10 déc.
        self.assertCode("MENSTRUATION_CHEVAUCHEMENT", self.ajouter, date(2026, 12, 8), 5)
        avant = self.ajouter(date(2026, 11, 1), 5)
        self.assertEqual(avant.date_fin, date(2026, 12, 9))
        self.assertCode("MENSTRUATION_AJOUT_INTERDIT", self.ajouter, date(2026, 12, 8), 5)
        premiere.refresh_from_db()
        self.assertEqual(premiere.date_fin, date(2027, 1, 17))  # 39 jours de cycle réel

    def test_duree_des_regles_hors_bornes(self):
        self.assertCode("VALIDATION_ERROR", self.ajouter, date(2026, 12, 10), 0)
        self.assertCode("VALIDATION_ERROR", self.ajouter, date(2026, 12, 10), 16)

    def test_suppression_seulement_la_plus_recente(self):
        m1 = self.ajouter(date(2026, 11, 10), 5)
        m2 = self.ajouter(date(2026, 12, 10), 4)
        self.assertCode("MENSTRUATION_NON_DERNIERE", MenstruationService.supprimer, m1)
        MenstruationService.supprimer(m2)
        m1.refresh_from_db()
        self.assertIsNone(m1.date_fin)  # plus de cycle réel, pas de durée de profil
        p = CyclePredictionService.actuelle(self.u.pk)
        self.assertIsNone(p.date_debut_estimee)  # redevient partielle

    def test_suppression_recalcule_avec_la_duree_du_profil(self):
        self.profil(duree_cycle_habituelle=28)
        m1 = self.ajouter(date(2026, 11, 10), 5)
        m2 = self.ajouter(date(2026, 12, 10), 4)
        MenstruationService.supprimer(m2)
        m1.refresh_from_db()
        self.assertEqual(m1.date_fin, date(2026, 12, 7))  # 10 nov + 28 - 1

    def test_supprimer_la_derniere_efface_les_predictions(self):
        m = self.ajouter(date(2026, 12, 10), 4)
        MenstruationService.supprimer(m)
        self.assertFalse(CyclePrediction.objects.exists())

    def test_modification_chevauchement_refuse(self):
        self.ajouter(date(2026, 11, 10), 5)  # règles jusqu'au 14 nov
        m2 = self.ajouter(date(2026, 12, 10), 4)
        self.assertCode(
            "MENSTRUATION_HORS_INTERVALLE",
            MenstruationService.modifier,
            m2,
            date_debut=date(2026, 11, 14),
        )
        modifiee = MenstruationService.modifier(m2, date_debut=date(2026, 11, 15))
        self.assertEqual(modifiee.date_debut, date(2026, 11, 15))
        m1 = Menstruation.objects.get(date_debut=date(2026, 11, 10))
        self.assertEqual(m1.date_fin, date(2026, 11, 14))

    def test_modification_refusee_si_un_flux_sort_de_la_periode(self):
        m = self.ajouter(date(2026, 12, 10), 4)
        Flux.objects.create(menstruation=m, date_observation=date(2026, 12, 13), abondance="MODEREE")
        erreur = self.assertCode(
            "DUREE_INCOMPATIBLE_FLUX", MenstruationService.modifier, m, duree_regles=2
        )
        self.assertEqual(erreur.details["flux_hors_periode"], ["2026-12-13"])
        Flux.objects.all().delete()
        self.assertEqual(MenstruationService.modifier(m, duree_regles=2).fin_regles, date(2026, 12, 11))

    def test_pas_de_nouvelle_prediction_si_rien_ne_change(self):
        m = self.ajouter(date(2026, 12, 10), 4)
        avant = CyclePrediction.objects.count()
        MenstruationService.modifier(m, date_debut=m.date_debut, duree_regles=m.duree_regles)
        self.assertEqual(CyclePrediction.objects.count(), avant)
        MenstruationService.modifier(m, duree_regles=5)  # change dureeReglesEstimee
        self.assertEqual(CyclePrediction.objects.count(), avant + 1)

    def test_retard_de_la_prediction(self):
        self.ajouter(date(2026, 11, 10), 5)
        self.ajouter(date(2026, 12, 10), 4)  # début estimé : 9 janvier 2027
        p = CyclePredictionService.actuelle(self.u.pk)
        with aujourdhui(date(2027, 1, 12)):
            self.assertEqual(CyclePredictionService.retard_jours(p), 3)
        with aujourdhui(date(2027, 1, 9)):
            self.assertIsNone(CyclePredictionService.retard_jours(p))
        self.assertEqual(p.date_debut_estimee, date(2027, 1, 9))  # estimation non décalée


class ApiTests(APITestCase):
    def setUp(self):
        self.u = Utilisateur.objects.create_user(email="b@exemple.cm", password="motdepasse1")
        self.client.force_authenticate(self.u)  # l'utilisatrice vient du jeton, pas du corps
        patcher = aujourdhui()
        patcher.start()
        self.addCleanup(patcher.stop)

    def poster(self, debut, duree):
        # Corps en camelCase, comme l'envoie l'application
        return self.client.post(
            "/api/v1/menstruations/",
            {"dateDebut": debut, "dureeRegles": duree},
            format="json",
        )

    def test_creation_reponse_en_camel_case(self):
        r = self.poster("2026-12-10", 4)
        self.assertEqual(r.status_code, 201, r.content)
        corps = r.json()
        self.assertEqual(corps["finRegles"], "2026-12-13")
        self.assertIn("dateCreation", corps)
        self.assertRegex(corps["dateCreation"], r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")

    def test_format_d_erreur_avec_code_metier(self):
        self.poster("2026-12-10", 4)
        r = self.poster("2026-12-11", 3)
        self.assertEqual(r.status_code, 409)
        corps = r.json()
        self.assertEqual(corps["code"], "MENSTRUATION_AJOUT_INTERDIT")
        self.assertTrue(corps["message"])
        self.assertIn("dateDebut", corps["details"])

    def test_erreur_de_validation_drf(self):
        r = self.client.post("/api/v1/menstruations/", {}, format="json")
        self.assertEqual(r.status_code, 400)
        corps = r.json()
        self.assertEqual(corps["code"], "VALIDATION_ERROR")
        self.assertIn("dateDebut", corps["details"])
        self.assertIn("dureeRegles", corps["details"])

    def test_introuvable_en_json(self):
        r = self.client.get(f"/api/v1/menstruations/{uuid.uuid4()}/")
        self.assertEqual(r.status_code, 404)
        self.assertEqual(r.json()["code"], "INTROUVABLE")
        r = self.client.get("/api/v1/inconnu/")
        self.assertEqual(r.status_code, 404)
        self.assertEqual(r.json()["code"], "INTROUVABLE")

    def test_pagination(self):
        for debut in ("2026-08-10", "2026-09-10", "2026-10-10"):
            self.poster(debut, 4)
        r = self.client.get("/api/v1/menstruations/?pageSize=2")
        self.assertEqual(r.status_code, 200)
        corps = r.json()
        self.assertEqual(set(corps), {"count", "next", "previous", "results"})
        self.assertEqual(corps["count"], 3)
        self.assertEqual(len(corps["results"]), 2)
        self.assertTrue(corps["next"].startswith("/api/v1/menstruations/?"))
        self.assertIn("page=2", corps["next"])
        self.assertIsNone(corps["previous"])
        # 100 au maximum
        r = self.client.get("/api/v1/menstruations/?pageSize=500")
        self.assertEqual(r.status_code, 200)

    def test_suppression_refusee_pour_une_ancienne_menstruation(self):
        a = self.poster("2026-11-10", 5).data["id"]
        b = self.poster("2026-12-10", 4).data["id"]
        r = self.client.delete(f"/api/v1/menstruations/{a}/")
        self.assertEqual(r.status_code, 409)
        self.assertEqual(r.json()["code"], "MENSTRUATION_NON_DERNIERE")
        self.assertEqual(self.client.delete(f"/api/v1/menstruations/{b}/").status_code, 204)

    def test_flux_hors_periode_et_doublon(self):
        mid = self.poster("2026-12-10", 4).data["id"]

        def poster_flux(jour):
            return self.client.post(
                "/api/v1/flux/",
                {"menstruation": mid, "dateObservation": jour, "abondance": "MODEREE"},
                format="json",
            )

        self.assertEqual(poster_flux("2026-12-12").status_code, 201)
        hors = poster_flux("2026-12-14")
        self.assertEqual(hors.status_code, 400)
        self.assertEqual(hors.json()["code"], "FLUX_HORS_PERIODE")
        doublon = poster_flux("2026-12-12")
        self.assertEqual(doublon.status_code, 409)
        self.assertEqual(doublon.json()["code"], "FLUX_EN_DOUBLE")

    def test_modification_avec_flux_liste_les_dates(self):
        # règles du 7 au 10 décembre ; la date du jour est figée au 11 (un flux n'est pas futur)
        mid = self.poster("2026-12-07", 4).data["id"]
        cree = self.client.post(
            "/api/v1/flux/",
            {"menstruation": mid, "dateObservation": "2026-12-10", "abondance": "MODEREE"},
            format="json",
        )
        self.assertEqual(cree.status_code, 201, cree.content)
        r = self.client.patch(f"/api/v1/menstruations/{mid}/", {"dureeRegles": 2}, format="json")
        self.assertEqual(r.status_code, 409)
        corps = r.json()
        self.assertEqual(corps["code"], "DUREE_INCOMPATIBLE_FLUX")
        self.assertEqual(corps["details"]["fluxHorsPeriode"], ["2026-12-10"])

    def test_predictions_en_lecture_seule_et_actuelle(self):
        self.poster("2026-11-10", 5)
        self.poster("2026-12-10", 4)
        self.assertEqual(self.client.post("/api/v1/predictions/", {}, format="json").status_code, 405)
        r = self.client.get("/api/v1/predictions/actuelle/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["dateDebutEstimee"], "2027-01-09")
        self.assertIsNone(r.json()["retardJours"])

    def test_profil_date_non_modifiable_et_cycle_modifiable(self):
        profil = Profil.objects.create(
            utilisateur=self.u,
            duree_regles_habituelle=5,
            date_debut_dernieres_menstruations=date(2026, 11, 10),
        )
        MenstruationService.creer_menstruation_inscription(profil)
        refus = self.client.patch(
            "/api/v1/profil/", {"dateDebutDernieresMenstruations": "2026-11-11"}, format="json"
        )
        self.assertEqual(refus.status_code, 400)
        self.assertEqual(refus.json()["code"], "VALIDATION_ERROR")
        ok = self.client.patch("/api/v1/profil/", {"dureeCycleHabituelle": 30}, format="json")
        self.assertEqual(ok.status_code, 200)
        self.assertEqual(Menstruation.objects.get(utilisateur=self.u).date_fin, date(2026, 12, 9))
