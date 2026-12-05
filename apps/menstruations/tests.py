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

    def poster_id(self, debut, duree):
        return self.poster(debut, duree).json()["menstruation"]["id"]

    def poster_flux(self, menstruation_id, jour, abondance="MODEREE"):
        return self.client.post(
            f"/api/v1/menstruations/{menstruation_id}/flux/",
            {"dateObservation": jour, "abondance": abondance},
            format="json",
        )

    # ------------------------------------------------------------------ menstruations
    def test_creation_reponse_en_camel_case(self):
        r = self.poster("2026-12-10", 4)
        self.assertEqual(r.status_code, 201, r.content)
        corps = r.json()["menstruation"]
        self.assertEqual(corps["finRegles"], "2026-12-13")
        self.assertIn("dateCreation", corps)
        self.assertRegex(corps["dateCreation"], r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")

    def test_post_renvoie_menstruation_precedente_et_prediction(self):
        premiere = self.poster_id("2026-11-10", 5)
        r = self.poster("2026-12-10", 4)
        self.assertEqual(r.status_code, 201, r.content)
        corps = r.json()
        self.assertEqual(set(corps), {"menstruation", "menstruationPrecedente", "prediction"})
        self.assertEqual(corps["menstruation"]["dateFin"], "2027-01-08")
        # la précédente reçoit sa dateFin réelle : la veille du début de la nouvelle
        self.assertEqual(
            corps["menstruationPrecedente"],
            {"id": premiere, "dateDebut": "2026-11-10", "dateFin": "2026-12-09"},
        )
        self.assertTrue(corps["prediction"]["predictionPossible"])
        self.assertEqual(corps["prediction"]["type"], "COMPLETE")
        self.assertEqual(corps["prediction"]["dateDebutEstimee"], "2027-01-09")

    def test_premiere_menstruation_sans_precedente_et_prediction_partielle(self):
        corps = self.poster("2026-12-10", 4).json()
        self.assertIsNone(corps["menstruationPrecedente"])
        self.assertEqual(corps["prediction"]["type"], "PARTIELLE")
        self.assertEqual(corps["prediction"]["dureeReglesEstimee"], 4)

    def test_ajout_avant_la_premiere_n_a_pas_de_precedente(self):
        self.poster("2026-12-10", 4)
        corps = self.poster("2026-11-10", 5).json()
        self.assertIsNone(corps["menstruationPrecedente"])
        self.assertEqual(corps["menstruation"]["dateFin"], "2026-12-09")

    def test_patch_renvoie_la_meme_forme_que_le_post(self):
        premiere = self.poster_id("2026-11-10", 5)
        seconde = self.poster_id("2026-12-10", 4)
        r = self.client.patch(
            f"/api/v1/menstruations/{seconde}/", {"dateDebut": "2026-12-11"}, format="json"
        )
        self.assertEqual(r.status_code, 200, r.content)
        corps = r.json()
        self.assertEqual(set(corps), {"menstruation", "menstruationPrecedente", "prediction"})
        self.assertEqual(corps["menstruation"]["dateDebut"], "2026-12-11")
        self.assertEqual(corps["menstruationPrecedente"]["id"], premiere)
        self.assertEqual(corps["menstruationPrecedente"]["dateFin"], "2026-12-10")
        self.assertIn("dateDebutEstimee", corps["prediction"])

    def test_put_non_prevu(self):
        mid = self.poster_id("2026-12-10", 4)
        r = self.client.put(
            f"/api/v1/menstruations/{mid}/", {"dateDebut": "2026-12-10", "dureeRegles": 3}, format="json"
        )
        self.assertEqual(r.status_code, 405)

    def test_detail_avec_flux_trie_par_date_et_liste_sans_flux(self):
        mid = self.poster_id("2026-12-07", 4)
        self.assertEqual(self.poster_flux(mid, "2026-12-09").status_code, 201)
        self.assertEqual(self.poster_flux(mid, "2026-12-08", "PEU_ABONDANTE").status_code, 201)
        detail = self.client.get(f"/api/v1/menstruations/{mid}/").json()
        self.assertEqual([f["dateObservation"] for f in detail["flux"]], ["2026-12-08", "2026-12-09"])
        self.assertEqual(
            {"id", "dateObservation", "abondance"}, {"id", "dateObservation", "abondance"} & set(detail["flux"][0])
        )
        self.assertEqual(detail["flux"][0]["abondance"], "PEU_ABONDANTE")
        liste = self.client.get("/api/v1/menstruations/").json()["results"]
        self.assertNotIn("flux", liste[0])

    def test_filtres_date_debut_min_et_max(self):
        for debut in ("2026-08-10", "2026-09-10", "2026-10-10"):
            self.poster(debut, 4)
        r = self.client.get("/api/v1/menstruations/?dateDebutMin=2026-09-01&dateDebutMax=2026-09-30")
        self.assertEqual(r.json()["count"], 1)
        self.assertEqual(r.json()["results"][0]["dateDebut"], "2026-09-10")
        r = self.client.get("/api/v1/menstruations/?dateDebutMin=2026-09-15")
        self.assertEqual(r.json()["count"], 1)  # seulement octobre
        self.assertEqual(self.client.get("/api/v1/menstruations/?dateDebutMin=pas-une-date").status_code, 400)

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
        a = self.poster_id("2026-11-10", 5)
        b = self.poster_id("2026-12-10", 4)
        r = self.client.delete(f"/api/v1/menstruations/{a}/")
        self.assertEqual(r.status_code, 409)
        self.assertEqual(r.json()["code"], "MENSTRUATION_NON_DERNIERE")
        self.assertEqual(self.client.delete(f"/api/v1/menstruations/{b}/").status_code, 204)

    # ------------------------------------------------------------------ flux
    def test_flux_hors_periode_et_doublon(self):
        # règles du 5 au 8 décembre ; « aujourd'hui » est le 11 : les dates restent non futures
        mid = self.poster_id("2026-12-05", 4)
        self.assertEqual(self.poster_flux(mid, "2026-12-05").status_code, 201)
        cree = self.poster_flux(mid, "2026-12-06", "TRES_ABONDANTE")
        self.assertEqual(cree.status_code, 201, cree.content)
        self.assertEqual(
            set(cree.json()), {"id", "dateObservation", "abondance", "dateCreation"}
        )
        hors = self.poster_flux(mid, "2026-12-10")
        self.assertEqual(hors.status_code, 400)
        self.assertEqual(hors.json()["code"], "FLUX_HORS_PERIODE")
        doublon = self.poster_flux(mid, "2026-12-06")
        self.assertEqual(doublon.status_code, 409)
        self.assertEqual(doublon.json()["code"], "FLUX_EN_DOUBLE")

    def test_liste_des_flux_d_une_menstruation(self):
        mid = self.poster_id("2026-12-07", 4)
        self.poster_flux(mid, "2026-12-09")
        self.poster_flux(mid, "2026-12-08")
        r = self.client.get(f"/api/v1/menstruations/{mid}/flux/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["count"], 2)
        self.assertEqual(
            [f["dateObservation"] for f in r.json()["results"]], ["2026-12-08", "2026-12-09"]
        )

    def test_corriger_et_supprimer_un_flux(self):
        mid = self.poster_id("2026-12-07", 4)
        flux_id = self.poster_flux(mid, "2026-12-08").json()["id"]
        url = f"/api/v1/flux/{flux_id}/"
        r = self.client.patch(url, {"abondance": "TRES_ABONDANTE"}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()["abondance"], "TRES_ABONDANTE")
        r = self.client.patch(url, {"dateObservation": "2026-12-11"}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.json()["code"], "FLUX_HORS_PERIODE")
        autre = self.poster_flux(mid, "2026-12-09").json()["id"]
        r = self.client.patch(url, {"dateObservation": "2026-12-09"}, format="json")
        self.assertEqual(r.status_code, 409)
        self.assertEqual(r.json()["code"], "FLUX_EN_DOUBLE")
        self.assertEqual(self.client.delete(f"/api/v1/flux/{autre}/").status_code, 204)
        self.assertEqual(self.client.delete(url).status_code, 204)

    def test_pas_de_route_flux_a_plat(self):
        # la création et la liste passent par /menstruations/{id}/flux/
        self.assertEqual(self.client.get("/api/v1/flux/").status_code, 404)
        self.assertEqual(self.client.post("/api/v1/flux/", {}, format="json").status_code, 404)

    def test_modification_avec_flux_liste_les_dates(self):
        # règles du 7 au 10 décembre ; la date du jour est figée au 11 (un flux n'est pas futur)
        mid = self.poster_id("2026-12-07", 4)
        cree = self.poster_flux(mid, "2026-12-10")
        self.assertEqual(cree.status_code, 201, cree.content)
        r = self.client.patch(f"/api/v1/menstruations/{mid}/", {"dureeRegles": 2}, format="json")
        self.assertEqual(r.status_code, 409)
        corps = r.json()
        self.assertEqual(corps["code"], "DUREE_INCOMPATIBLE_FLUX")
        self.assertEqual(corps["details"]["fluxHorsPeriode"], ["2026-12-10"])

    # ------------------------------------------------------------------ prédictions
    def test_prediction_courante_dans_les_trois_cas_toujours_200(self):
        # 1. aucune menstruation
        r = self.client.get("/api/v1/predictions/courante/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["predictionPossible"], False)
        self.assertIn("message", r.json())
        # 2. une menstruation : partielle
        self.poster("2026-11-10", 5)
        r = self.client.get("/api/v1/predictions/courante/")
        self.assertEqual(r.status_code, 200)
        corps = r.json()
        self.assertEqual(corps["type"], "PARTIELLE")
        self.assertTrue(corps["predictionPossible"])
        self.assertIsNone(corps["dateDebutEstimee"])
        self.assertEqual(corps["dureeReglesEstimee"], 5)
        self.assertIsNone(corps["enRetardDeJours"])
        # 3. deux menstruations : complète
        self.poster("2026-12-10", 4)
        corps = self.client.get("/api/v1/predictions/courante/").json()
        self.assertEqual(corps["type"], "COMPLETE")
        self.assertEqual(corps["dateDebutEstimee"], "2027-01-09")
        self.assertEqual(corps["finReglesEstimee"], "2027-01-13")
        self.assertEqual(corps["dateFinEstimee"], "2027-02-07")
        self.assertIsNone(corps["enRetardDeJours"])

    def test_prediction_en_retard_n_est_pas_decalee(self):
        self.poster("2026-11-10", 5)
        self.poster("2026-12-10", 4)
        with aujourdhui(date(2027, 1, 12)):
            corps = self.client.get("/api/v1/predictions/courante/").json()
        self.assertEqual(corps["enRetardDeJours"], 3)
        self.assertEqual(corps["dateDebutEstimee"], "2027-01-09")  # estimation inchangée

    def test_predictions_en_lecture_seule(self):
        self.poster("2026-11-10", 5)
        self.assertEqual(self.client.post("/api/v1/predictions/", {}, format="json").status_code, 405)
        self.assertEqual(self.client.get("/api/v1/predictions/").json()["count"], 1)

    # ------------------------------------------------------------------ calendrier
    def test_calendrier_distingue_le_reel_et_l_estime(self):
        premiere = self.poster_id("2026-11-10", 5)
        seconde = self.poster_id("2026-12-10", 4)
        decembre = self.client.get("/api/v1/calendrier/?mois=2026-12")
        self.assertEqual(decembre.status_code, 200, decembre.content)
        corps = decembre.json()
        self.assertEqual(corps["mois"], "2026-12")
        self.assertEqual(
            corps["reglesReelles"],
            [{"menstruationId": seconde, "debut": "2026-12-10", "fin": "2026-12-13"}],
        )
        self.assertIsNone(corps["reglesEstimees"])  # les règles estimées tombent en janvier
        novembre = self.client.get("/api/v1/calendrier/?mois=2026-11").json()
        self.assertEqual(novembre["reglesReelles"][0]["menstruationId"], premiere)
        self.assertEqual(novembre["reglesReelles"][0]["fin"], "2026-11-14")
        janvier = self.client.get("/api/v1/calendrier/?mois=2027-01").json()
        self.assertEqual(janvier["reglesReelles"], [])
        self.assertEqual(janvier["reglesEstimees"], {"debut": "2027-01-09", "fin": "2027-01-13"})

    def test_calendrier_une_menstruation_a_cheval_sur_deux_mois(self):
        mid = self.poster_id("2026-11-28", 5)  # règles du 28 novembre au 2 décembre
        for mois in ("2026-11", "2026-12"):
            reelles = self.client.get(f"/api/v1/calendrier/?mois={mois}").json()["reglesReelles"]
            self.assertEqual([r["menstruationId"] for r in reelles], [mid], mois)
        self.assertEqual(self.client.get("/api/v1/calendrier/?mois=2026-10").json()["reglesReelles"], [])
        self.assertEqual(self.client.get("/api/v1/calendrier/?mois=2027-01").json()["reglesReelles"], [])

    def test_calendrier_sans_estimation_complete(self):
        # aucune menstruation
        corps = self.client.get("/api/v1/calendrier/?mois=2026-12").json()
        self.assertEqual(corps["reglesReelles"], [])
        self.assertIsNone(corps["reglesEstimees"])
        # une seule menstruation, sans durée de cycle connue : prédiction partielle
        self.poster("2026-12-10", 4)
        corps = self.client.get("/api/v1/calendrier/?mois=2027-01").json()
        self.assertIsNone(corps["reglesEstimees"])

    def test_calendrier_sans_parametre_donne_le_mois_en_cours(self):
        mid = self.poster_id("2026-12-10", 4)
        corps = self.client.get("/api/v1/calendrier/").json()
        self.assertEqual(corps["mois"], "2026-12")  # la date du jour est figée au 11 décembre
        self.assertEqual(corps["reglesReelles"][0]["menstruationId"], mid)

    def test_calendrier_mois_invalide(self):
        for mauvais in ("2027-13", "2027-00", "janvier", "2027-1", "27-01", "1500-01"):
            r = self.client.get("/api/v1/calendrier/", {"mois": mauvais})
            self.assertEqual(r.status_code, 400, mauvais)
            self.assertEqual(r.json()["code"], "VALIDATION_ERROR")
            self.assertIn("mois", r.json()["details"])

    def test_calendrier_ne_montre_que_ses_propres_menstruations(self):
        self.poster("2026-12-10", 4)
        autre = Utilisateur.objects.create_user(email="autre@exemple.cm", password="motdepasse1")
        self.client.force_authenticate(autre)
        corps = self.client.get("/api/v1/calendrier/?mois=2026-12").json()
        self.assertEqual(corps["reglesReelles"], [])
        self.client.force_authenticate(None)
        r = self.client.get("/api/v1/calendrier/?mois=2026-12")
        self.assertEqual(r.status_code, 401)
        self.assertEqual(r.json()["code"], "TOKEN_INVALIDE")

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
