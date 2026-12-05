import re
from datetime import date
from datetime import timedelta
from unittest.mock import patch

from django.core import mail
from django.core.cache import cache
from django.utils import timezone
from rest_framework.test import APITestCase
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken

from apps.menstruations.models import Menstruation
from apps.sopk.models import ManifestationSOPK
from apps.suivi_quotidien.models import Symptome

from .models import CodeReinitialisation, Profil, Utilisateur

BASE = "/api/v1"
MDP = "motdepasse1"


class BaseApi(APITestCase):
    def setUp(self):
        cache.clear()  # les limites de tentatives (429) ne doivent pas fuir d'un test à l'autre
        patcher = patch("django.utils.timezone.localdate", return_value=date(2026, 12, 11))
        patcher.start()
        self.addCleanup(patcher.stop)

    def creer(self, email, role=Utilisateur.Role.UTILISATEUR, **kw):
        return Utilisateur.objects.create_user(email=email, password=MDP, role=role, **kw)

    def inscrire(self, **extra):
        corps = {"email": "awa@exemple.cm", "motDePasse": MDP, **extra}
        return self.client.post(f"{BASE}/auth/inscription/", corps, format="json")

    def connecter(self, email="awa@exemple.cm", mdp=MDP):
        return self.client.post(
            f"{BASE}/auth/connexion/", {"email": email, "motDePasse": mdp}, format="json"
        )

    def avec_jeton(self, acces):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {acces}")


class InscriptionTests(BaseApi):
    def test_inscription_minimale(self):
        r = self.inscrire()
        self.assertEqual(r.status_code, 201, r.content)
        corps = r.json()
        self.assertEqual(corps["utilisateur"]["email"], "awa@exemple.cm")
        self.assertEqual(corps["utilisateur"]["role"], "UTILISATEUR")
        self.assertIsNone(corps["menstruation"])
        self.assertIsNone(corps["prediction"])
        self.assertTrue(corps["jetons"]["acces"] and corps["jetons"]["rafraichissement"])
        self.assertEqual(corps["profil"]["langue"], "fr")
        self.assertNotIn("motDePasse", r.content.decode())
        u = Utilisateur.objects.get(email="awa@exemple.cm")
        self.assertNotEqual(u.password, MDP)  # haché
        self.assertTrue(Profil.objects.filter(utilisateur=u).exists())

    def test_inscription_avec_cycle_donne_prediction_complete(self):
        r = self.inscrire(
            dureeCycleHabituelle=30,
            dureeReglesHabituelle=5,
            dateDebutDernieresMenstruations="2026-11-10",
        )
        self.assertEqual(r.status_code, 201, r.content)
        corps = r.json()
        self.assertEqual(corps["menstruation"]["finRegles"], "2026-11-14")
        self.assertEqual(corps["menstruation"]["dateFin"], "2026-12-09")
        self.assertEqual(corps["prediction"]["type"], "COMPLETE")
        self.assertTrue(corps["prediction"]["predictionPossible"])
        self.assertEqual(corps["prediction"]["dateDebutEstimee"], "2026-12-10")

    def test_inscription_sans_duree_de_cycle_donne_prediction_partielle(self):
        r = self.inscrire(dureeReglesHabituelle=5, dateDebutDernieresMenstruations="2026-11-10")
        corps = r.json()
        self.assertEqual(r.status_code, 201, r.content)
        self.assertIsNone(corps["menstruation"]["dateFin"])
        self.assertEqual(corps["prediction"]["type"], "PARTIELLE")
        self.assertEqual(corps["prediction"]["dureeReglesEstimee"], 5)
        self.assertIsNone(corps["prediction"]["dateDebutEstimee"])

    def test_date_sans_duree_des_regles_refusee_sans_rien_creer(self):
        r = self.inscrire(dateDebutDernieresMenstruations="2026-11-10")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.json()["code"], "VALIDATION_ERROR")
        self.assertIn("dureeReglesHabituelle", r.json()["details"])
        self.assertFalse(Utilisateur.objects.exists())
        self.assertFalse(Menstruation.objects.exists())

    def test_date_future_refusee(self):
        r = self.inscrire(dureeReglesHabituelle=5, dateDebutDernieresMenstruations="2027-03-01")
        self.assertEqual(r.status_code, 400)
        self.assertFalse(Utilisateur.objects.exists())

    def test_email_deja_utilise_sans_tenir_compte_de_la_casse(self):
        self.inscrire()
        r = self.inscrire(email="AWA@exemple.cm")
        self.assertEqual(r.status_code, 409)
        self.assertEqual(r.json()["code"], "EMAIL_DEJA_UTILISE")
        self.assertEqual(Utilisateur.objects.count(), 1)

    def test_mot_de_passe_trop_court_et_email_invalide(self):
        r = self.inscrire(motDePasse="court")
        self.assertEqual(r.status_code, 400)
        self.assertIn("motDePasse", r.json()["details"])
        r = self.inscrire(email="pas-un-email")
        self.assertEqual(r.status_code, 400)
        self.assertIn("email", r.json()["details"])


class ConnexionEtJetonsTests(BaseApi):
    def setUp(self):
        super().setUp()
        self.u = self.creer("awa@exemple.cm")
        Profil.objects.create(utilisateur=self.u, pseudonyme="Awa")

    def test_connexion_et_acces_avec_le_jeton(self):
        r = self.connecter()
        self.assertEqual(r.status_code, 200, r.content)
        corps = r.json()
        self.assertEqual(corps["utilisateur"]["email"], "awa@exemple.cm")
        self.avec_jeton(corps["jetons"]["acces"])
        profil = self.client.get(f"{BASE}/profil/")
        self.assertEqual(profil.status_code, 200)
        self.assertEqual(profil.json()["pseudonyme"], "Awa")
        self.assertEqual(profil.json()["email"], "awa@exemple.cm")

    def test_identifiants_invalides_sans_preciser_lequel(self):
        faux_mdp = self.connecter(mdp="mauvaismdp1")
        faux_email = self.connecter(email="inconnu@exemple.cm")
        for r in (faux_mdp, faux_email):
            self.assertEqual(r.status_code, 401)
            self.assertEqual(r.json()["code"], "IDENTIFIANTS_INVALIDES")
        self.assertEqual(faux_mdp.json()["message"], faux_email.json()["message"])

    def test_compte_inactif(self):
        Utilisateur.objects.filter(pk=self.u.pk).update(actif=False)
        r = self.connecter()
        self.assertEqual(r.status_code, 403)
        self.assertEqual(r.json()["code"], "COMPTE_INACTIF")

    def test_trop_de_tentatives(self):
        statuts = [self.connecter(mdp="mauvaismdp1").status_code for _ in range(11)]
        self.assertEqual(statuts[:10], [401] * 10)
        self.assertEqual(statuts[10], 429)
        self.assertEqual(self.connecter().json()["code"], "TROP_DE_REQUETES")

    def test_routes_protegees_sans_jeton_ou_avec_jeton_invalide(self):
        for url in ("/profil/", "/menstruations/", "/catalogues/symptomes/", "/contenus/"):
            r = self.client.get(f"{BASE}{url}")
            self.assertEqual(r.status_code, 401, url)
            self.assertEqual(r.json()["code"], "TOKEN_INVALIDE")
        self.avec_jeton("n.importe.quoi")
        r = self.client.get(f"{BASE}/profil/")
        self.assertEqual(r.status_code, 401)
        self.assertEqual(r.json()["code"], "TOKEN_INVALIDE")

    def test_rafraichir_puis_deconnexion_revoque_le_jeton(self):
        jetons = self.connecter().json()["jetons"]
        r = self.client.post(
            f"{BASE}/auth/rafraichir/",
            {"rafraichissement": jetons["rafraichissement"]},
            format="json",
        )
        self.assertEqual(r.status_code, 200)
        self.avec_jeton(r.json()["acces"])
        self.assertEqual(self.client.get(f"{BASE}/profil/").status_code, 200)

        self.avec_jeton(jetons["acces"])
        r = self.client.post(
            f"{BASE}/auth/deconnexion/",
            {"rafraichissement": jetons["rafraichissement"]},
            format="json",
        )
        self.assertEqual(r.status_code, 204)
        self.client.credentials()
        r = self.client.post(
            f"{BASE}/auth/rafraichir/",
            {"rafraichissement": jetons["rafraichissement"]},
            format="json",
        )
        self.assertEqual(r.status_code, 401)
        self.assertEqual(r.json()["code"], "TOKEN_INVALIDE")

    def test_rafraichir_refuse_un_jeton_d_acces(self):
        jetons = self.connecter().json()["jetons"]
        r = self.client.post(
            f"{BASE}/auth/rafraichir/", {"rafraichissement": jetons["acces"]}, format="json"
        )
        self.assertEqual(r.status_code, 401)

    def test_deconnexion_avec_le_jeton_de_quelqu_un_d_autre(self):
        autre = self.creer("autre@exemple.cm")
        jeton_autre = self.connecter("autre@exemple.cm").json()["jetons"]["rafraichissement"]
        acces = self.connecter().json()["jetons"]["acces"]
        self.avec_jeton(acces)
        r = self.client.post(
            f"{BASE}/auth/deconnexion/", {"rafraichissement": jeton_autre}, format="json"
        )
        self.assertEqual(r.status_code, 401)
        self.assertEqual(BlacklistedToken.objects.count(), 0)
        self.assertTrue(autre.actif)


class MotDePasseTests(BaseApi):
    def setUp(self):
        super().setUp()
        self.u = self.creer("awa@exemple.cm")

    def demander_code(self, email="awa@exemple.cm"):
        return self.client.post(f"{BASE}/auth/mot-de-passe/oublie/", {"email": email}, format="json")

    def code_recu(self):
        return re.search(r"Code : (\S+)", mail.outbox[-1].body).group(1)

    def reinitialiser(self, code, nouveau="nouveaumdp1"):
        return self.client.post(
            f"{BASE}/auth/mot-de-passe/reinitialiser/",
            {"code": code, "nouveauMotDePasse": nouveau},
            format="json",
        )

    def test_reponse_identique_que_l_email_existe_ou_non(self):
        existe = self.demander_code()
        inconnu = self.demander_code("inconnu@exemple.cm")
        self.assertEqual(existe.status_code, 200)
        self.assertEqual(existe.json(), inconnu.json())
        self.assertEqual(len(mail.outbox), 1)  # rien envoyé pour l'email inconnu

    def test_reinitialisation_complete(self):
        ancien = self.connecter().json()["jetons"]["rafraichissement"]
        self.demander_code()
        code = self.code_recu()
        self.assertEqual(self.reinitialiser(code).status_code, 200)
        self.assertEqual(self.connecter(mdp=MDP).status_code, 401)
        self.assertEqual(self.connecter(mdp="nouveaumdp1").status_code, 200)
        # à usage unique
        r = self.reinitialiser(code, "encoreautre1")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.json()["code"], "CODE_INVALIDE")
        # les anciennes sessions sont révoquées
        r = self.client.post(
            f"{BASE}/auth/rafraichir/", {"rafraichissement": ancien}, format="json"
        )
        self.assertEqual(r.status_code, 401)

    def test_code_expire_ou_inconnu(self):
        self.demander_code()
        code = self.code_recu()
        CodeReinitialisation.objects.update(date_expiration=timezone.now() - timedelta(hours=2))
        self.assertEqual(self.reinitialiser(code).json()["code"], "CODE_INVALIDE")
        self.assertEqual(self.reinitialiser("code-bidon").json()["code"], "CODE_INVALIDE")

    def test_un_nouveau_code_annule_le_precedent(self):
        self.demander_code()
        premier = self.code_recu()
        self.demander_code()
        self.assertEqual(self.reinitialiser(premier).status_code, 400)
        self.assertEqual(self.reinitialiser(self.code_recu()).status_code, 200)

    def test_changer_le_mot_de_passe(self):
        self.client.force_authenticate(self.u)
        url = f"{BASE}/auth/mot-de-passe/changer/"
        r = self.client.post(
            url, {"ancienMotDePasse": "faux", "nouveauMotDePasse": "nouveaumdp1"}, format="json"
        )
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.json()["code"], "MOT_DE_PASSE_INCORRECT")
        r = self.client.post(
            url, {"ancienMotDePasse": MDP, "nouveauMotDePasse": "nouveaumdp1"}, format="json"
        )
        self.assertEqual(r.status_code, 200)
        self.client.force_authenticate(None)
        self.assertEqual(self.connecter(mdp="nouveaumdp1").status_code, 200)


class ProfilEtCompteTests(BaseApi):
    def setUp(self):
        super().setUp()
        self.inscrire(
            dureeReglesHabituelle=5,
            dateDebutDernieresMenstruations="2026-11-10",
            pseudonyme="Awa",
        )
        self.u = Utilisateur.objects.get(email="awa@exemple.cm")
        self.client.force_authenticate(self.u)

    def test_modifier_le_profil(self):
        r = self.client.patch(
            f"{BASE}/profil/", {"pseudonyme": "Awa_K", "email": "pirate@x.cm"}, format="json"
        )
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["pseudonyme"], "Awa_K")
        self.assertEqual(r.json()["email"], "awa@exemple.cm")  # lecture seule
        self.assertEqual(self.client.put(f"{BASE}/profil/", {}, format="json").status_code, 405)

    def test_date_de_naissance_future_refusee(self):
        r = self.client.patch(f"{BASE}/profil/", {"dateNaissance": "2030-01-01"}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertIn("dateNaissance", r.json()["details"])

    def test_supprimer_son_compte(self):
        url = f"{BASE}/compte/"
        r = self.client.delete(url, {"motDePasse": "faux"}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.json()["code"], "MOT_DE_PASSE_INCORRECT")
        self.assertTrue(Utilisateur.objects.filter(pk=self.u.pk).exists())
        r = self.client.delete(url, {"motDePasse": MDP}, format="json")
        self.assertEqual(r.status_code, 204)
        self.assertFalse(Utilisateur.objects.filter(pk=self.u.pk).exists())
        self.assertFalse(Menstruation.objects.exists())
        self.assertFalse(Profil.objects.exists())


class IsolationEtRolesTests(BaseApi):
    """Une utilisatrice ne voit jamais les données d'une autre ; les écritures de catalogue
    sont réservées aux super admins."""

    def setUp(self):
        super().setUp()
        self.a = self.creer("a@exemple.cm")
        self.b = self.creer("b@exemple.cm")
        self.admin = self.creer("admin@exemple.cm", role=Utilisateur.Role.SUPER_ADMIN)
        self.client.force_authenticate(self.a)
        r = self.client.post(
            f"{BASE}/menstruations/", {"dateDebut": "2026-12-01", "dureeRegles": 5}, format="json"
        )
        self.menstruation = r.json()["menstruation"]["id"]

    def test_menstruation_d_une_autre_utilisatrice_est_introuvable(self):
        self.client.force_authenticate(self.b)
        self.assertEqual(self.client.get(f"{BASE}/menstruations/").json()["count"], 0)
        url = f"{BASE}/menstruations/{self.menstruation}/"
        reponses = [
            self.client.get(url),
            self.client.patch(url, {"dureeRegles": 3}, format="json"),
            self.client.delete(url),
        ]
        for r in reponses:
            self.assertEqual(r.status_code, 404)
            self.assertEqual(r.json()["code"], "INTROUVABLE")
        self.assertTrue(Menstruation.objects.filter(pk=self.menstruation).exists())

    def test_l_utilisateur_du_corps_est_ignore(self):
        self.client.force_authenticate(self.b)
        r = self.client.post(
            f"{BASE}/menstruations/",
            {"utilisateur": str(self.a.pk), "dateDebut": "2026-12-02", "dureeRegles": 4},
            format="json",
        )
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(Menstruation.objects.get(pk=r.json()["menstruation"]["id"]).utilisateur, self.b)

    def test_flux_sur_la_menstruation_d_une_autre_introuvable(self):
        corps = {"dateObservation": "2026-12-02", "abondance": "MODEREE"}
        url = f"{BASE}/menstruations/{self.menstruation}/flux/"
        self.client.force_authenticate(self.b)
        self.assertEqual(self.client.post(url, corps, format="json").status_code, 404)
        self.assertEqual(self.client.get(url).status_code, 404)
        self.client.force_authenticate(self.a)
        r = self.client.post(url, corps, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        flux_id = r.json()["id"]
        self.assertEqual(self.client.get(url).json()["count"], 1)
        self.client.force_authenticate(self.b)
        for reponse in (
            self.client.patch(f"{BASE}/flux/{flux_id}/", {"abondance": "PEU_ABONDANTE"}, format="json"),
            self.client.delete(f"{BASE}/flux/{flux_id}/"),
        ):
            self.assertEqual(reponse.status_code, 404)
            self.assertEqual(reponse.json()["code"], "INTROUVABLE")

    def test_predictions_et_enregistrements_isoles(self):
        symptome = Symptome.objects.create(nom="Crampes")
        corps = {"symptome": str(symptome.pk), "dateObservation": "2026-12-05", "intensite": 3}
        self.assertEqual(
            self.client.post(f"{BASE}/enregistrements-symptomes/", corps, format="json").status_code, 201
        )
        self.assertEqual(self.client.get(f"{BASE}/predictions/").json()["count"], 1)
        self.client.force_authenticate(self.b)
        self.assertEqual(self.client.get(f"{BASE}/predictions/").json()["count"], 0)
        courante = self.client.get(f"{BASE}/predictions/courante/")
        self.assertEqual(courante.status_code, 200)
        self.assertFalse(courante.json()["predictionPossible"])  # pas celle de A
        self.assertEqual(self.client.get(f"{BASE}/enregistrements-symptomes/").json()["count"], 0)

    def test_catalogues_ecriture_super_admin_seulement(self):
        r = self.client.post(f"{BASE}/catalogues/symptomes/", {"nom": "Migraine"}, format="json")
        self.assertEqual(r.status_code, 403)
        self.assertEqual(r.json()["code"], "ACCES_REFUSE")
        self.client.force_authenticate(self.admin)
        r = self.client.post(f"{BASE}/catalogues/symptomes/", {"nom": "Migraine"}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(self.client.post(f"{BASE}/categories/", {"nom": "Cycle"}, format="json").status_code, 201)

    def test_les_elements_inactifs_ne_sont_visibles_que_par_le_super_admin(self):
        Symptome.objects.create(nom="Actif")
        Symptome.objects.create(nom="Retiré", actif=False)
        self.assertEqual(self.client.get(f"{BASE}/catalogues/symptomes/").json()["count"], 1)
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.get(f"{BASE}/catalogues/symptomes/").json()["count"], 2)

    def test_contenus_lecture_pour_tous_ecriture_super_admin(self):
        r = self.client.post(f"{BASE}/categories/", {"nom": "Cycle"}, format="json")
        self.assertEqual(r.status_code, 403)
        self.assertEqual(self.client.get(f"{BASE}/contenus/").status_code, 200)
        self.assertEqual(self.client.delete(f"{BASE}/contenus/{self.menstruation}/").status_code, 403)

    def test_suivi_sopk_isole_entre_utilisatrices(self):
        manifestation = ManifestationSOPK.objects.create(nom="Acné")
        obs = {"manifestation": str(manifestation.pk), "dateObservation": "2026-12-05", "intensite": 3}
        # sans suivi : 403 SOPK_NON_ACTIVE sur les routes d'observation
        r = self.client.post(f"{BASE}/sopk/observations/", obs, format="json")
        self.assertEqual(r.status_code, 403)
        self.assertEqual(r.json()["code"], "SOPK_NON_ACTIVE")
        self.assertEqual(self.client.get(f"{BASE}/sopk/").status_code, 404)
        # déclaration : une seule fois
        self.assertEqual(self.client.post(f"{BASE}/sopk/", {}, format="json").status_code, 201)
        r = self.client.post(f"{BASE}/sopk/", {}, format="json")
        self.assertEqual(r.status_code, 409)
        self.assertEqual(r.json()["code"], "SOPK_DEJA_DECLARE")
        r = self.client.post(f"{BASE}/sopk/observations/", obs, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        observation_id = r.json()["id"]
        # une autre utilisatrice n'a pas de suivi, ne voit rien et ne peut rien lire
        self.client.force_authenticate(self.b)
        self.assertEqual(self.client.get(f"{BASE}/sopk/").status_code, 404)
        self.assertEqual(self.client.get(f"{BASE}/sopk/observations/").json()["code"], "SOPK_NON_ACTIVE")
        # même avec son propre suivi, l'observation de A reste introuvable
        self.assertEqual(self.client.post(f"{BASE}/sopk/", {}, format="json").status_code, 201)
        self.assertEqual(self.client.get(f"{BASE}/sopk/observations/").json()["count"], 0)
        self.assertEqual(self.client.get(f"{BASE}/sopk/observations/{observation_id}/").status_code, 404)
        self.assertEqual(self.client.delete(f"{BASE}/sopk/observations/{observation_id}/").status_code, 404)
        # pause chez A : les observations redeviennent inaccessibles
        self.client.force_authenticate(self.a)
        self.client.patch(f"{BASE}/sopk/", {"actif": False}, format="json")
        self.assertEqual(self.client.get(f"{BASE}/sopk/observations/").status_code, 403)

    def test_conversations_isolees(self):
        r = self.client.post(f"{BASE}/conversations/", {"titre": "Règles irrégulières"}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        cid = r.json()["id"]
        r = self.client.post(f"{BASE}/messages/", {"conversation": cid, "contenu": "Bonjour", "auteur": "IA"}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(r.json()["auteur"], "UTILISATEUR")  # on ne se fait pas passer pour l'IA
        self.client.force_authenticate(self.b)
        self.assertEqual(self.client.get(f"{BASE}/conversations/").json()["count"], 0)
        self.assertEqual(self.client.get(f"{BASE}/messages/").json()["count"], 0)
        r = self.client.post(f"{BASE}/messages/", {"conversation": cid, "contenu": "Intrus"}, format="json")
        self.assertEqual(r.status_code, 400)
