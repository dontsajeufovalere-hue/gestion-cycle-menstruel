import re
from datetime import date

from rest_framework.test import APITestCase

from apps.comptes.models import Utilisateur

from .models import Categorie, ContenuEducatif
from .services import ContenuSearchService, normaliser

BASE = "/api/v1"


class BaseEducation(APITestCase):
    def setUp(self):
        self.u = Utilisateur.objects.create_user(email="u@exemple.cm", password="motdepasse1")
        self.admin = Utilisateur.objects.create_user(
            email="admin@exemple.cm", password="motdepasse1", role=Utilisateur.Role.SUPER_ADMIN
        )
        self.client.force_authenticate(self.u)
        self.cycle = Categorie.objects.create(nom="Cycle menstruel")
        self.sopk = Categorie.objects.create(nom="SOPK")
        self.comprendre = ContenuEducatif.objects.create(
            categorie=self.cycle,
            titre="Comprendre son cycle menstruel",
            sous_titre="Les quatre grandes étapes",
            contenu="Le cycle commence au premier jour des règles. L'ovulation survient au milieu.",
            mots_cles="cycle, règles, ovulation",
            auteur="Équipe 404 Digital Agency",
            date_publication=date(2026, 12, 1),
        )
        self.alimentation = ContenuEducatif.objects.create(
            categorie=self.sopk,
            titre="Alimentation et SOPK",
            sous_titre="Manger équilibré",
            contenu="Privilégier les aliments à index glycémique bas.",
            mots_cles="alimentation, glycémie",
            auteur="Équipe 404 Digital Agency",
            date_publication=date(2026, 12, 5),
        )

    def rechercher(self, mot, **params):
        r = self.client.get(f"{BASE}/contenus/", {"recherche": mot, **params})
        self.assertEqual(r.status_code, 200, r.content)
        return r.json()


class ContenusLectureTests(BaseEducation):
    def test_la_liste_est_legere_et_la_categorie_detaillee(self):
        r = self.client.get(f"{BASE}/contenus/")
        self.assertEqual(r.status_code, 200)
        premier = r.json()["results"][0]
        self.assertEqual(
            set(premier),
            {"id", "titre", "sousTitre", "motsCles", "auteur", "categorie", "datePublication"},
        )
        self.assertNotIn("contenu", premier)
        self.assertNotIn("dateModification", premier)
        self.assertEqual(premier["categorie"], {"id": str(self.sopk.pk), "nom": "SOPK"})

    def test_du_plus_recent_au_plus_ancien(self):
        titres = [c["titre"] for c in self.client.get(f"{BASE}/contenus/").json()["results"]]
        self.assertEqual(titres, ["Alimentation et SOPK", "Comprendre son cycle menstruel"])

    def test_le_detail_est_complet(self):
        r = self.client.get(f"{BASE}/contenus/{self.comprendre.pk}/")
        self.assertEqual(r.status_code, 200)
        corps = r.json()
        self.assertIn("premier jour des règles", corps["contenu"])
        self.assertRegex(corps["dateModification"], r"^\d{4}-\d{2}-\d{2}$")
        self.assertEqual(corps["categorie"]["nom"], "Cycle menstruel")
        self.assertEqual(corps["datePublication"], "2026-12-01")

    def test_filtre_par_categorie(self):
        r = self.client.get(f"{BASE}/contenus/", {"categorie": str(self.cycle.pk)}).json()
        self.assertEqual(r["count"], 1)
        self.assertEqual(r["results"][0]["titre"], "Comprendre son cycle menstruel")
        self.assertEqual(self.client.get(f"{BASE}/contenus/", {"categorie": "pas-un-uuid"}).status_code, 400)

    def test_ancienne_route_supprimee(self):
        self.assertEqual(self.client.get(f"{BASE}/contenus-educatifs/").status_code, 404)

    def test_put_non_prevu(self):
        self.client.force_authenticate(self.admin)
        r = self.client.put(f"{BASE}/contenus/{self.comprendre.pk}/", {}, format="json")
        self.assertEqual(r.status_code, 405)


class RechercheTests(BaseEducation):
    def test_recherche_dans_chaque_champ(self):
        self.assertEqual(self.rechercher("quatre")["count"], 1)  # sous-titre
        self.assertEqual(self.rechercher("alimentation")["count"], 1)  # titre et mots-clés
        self.assertEqual(self.rechercher("glycémique")["count"], 1)  # contenu
        self.assertEqual(self.rechercher("ovulation")["count"], 1)  # mots-clés et contenu

    def test_insensible_a_la_casse_et_aux_accents(self):
        for variante in ("regles", "RÈGLES", "Règles", "règles"):
            r = self.rechercher(variante)
            self.assertEqual(r["count"], 1, variante)
            self.assertEqual(r["results"][0]["titre"], "Comprendre son cycle menstruel")
        self.assertEqual(self.rechercher("equilibre")["count"], 1)  # « équilibré »

    def test_plusieurs_mots_doivent_tous_apparaitre(self):
        self.assertEqual(self.rechercher("cycle ovulation")["count"], 1)
        self.assertEqual(self.rechercher("cycle alimentation")["count"], 0)

    def test_aucun_resultat_est_un_200_vide(self):
        r = self.rechercher("introuvable")
        self.assertEqual(r["count"], 0)
        self.assertEqual(r["results"], [])

    def test_recherche_vide_renvoie_tout(self):
        self.assertEqual(self.rechercher("")["count"], 2)
        self.assertEqual(self.rechercher("   ")["count"], 2)

    def test_recherche_combinee_avec_la_categorie(self):
        self.assertEqual(self.rechercher("sopk", categorie=str(self.sopk.pk))["count"], 1)
        self.assertEqual(self.rechercher("sopk", categorie=str(self.cycle.pk))["count"], 0)

    def test_la_recherche_respecte_l_ordre_et_la_pagination(self):
        r = self.rechercher("a", pageSize=1)
        self.assertEqual(len(r["results"]), 1)
        self.assertEqual(r["results"][0]["titre"], "Alimentation et SOPK")  # le plus récent

    def test_service_normaliser(self):
        self.assertEqual(normaliser("Éléphant Ça"), "elephant ca")
        self.assertEqual(ContenuSearchService.rechercher(ContenuEducatif.objects.all(), None).count(), 2)


class PublicationTests(BaseEducation):
    corps = None

    def setUp(self):
        super().setUp()
        self.corps = {
            "titre": "Les phases du cycle",
            "sousTitre": "De la menstruation à la phase lutéale",
            "contenu": "Texte complet de l'article.",
            "motsCles": "cycle, phases",
            "auteur": "Équipe 404 Digital Agency",
            "categorie": str(self.cycle.pk),
        }

    def test_un_non_admin_ne_peut_rien_ecrire(self):
        r = self.client.post(f"{BASE}/contenus/", self.corps, format="json")
        self.assertEqual(r.status_code, 403)
        self.assertEqual(r.json()["code"], "ACCES_REFUSE")
        for reponse in (
            self.client.patch(f"{BASE}/contenus/{self.comprendre.pk}/", {"titre": "X"}, format="json"),
            self.client.delete(f"{BASE}/contenus/{self.comprendre.pk}/"),
        ):
            self.assertEqual(reponse.status_code, 403)
        self.assertEqual(ContenuEducatif.objects.count(), 2)

    def test_le_super_admin_publie_corrige_et_supprime(self):
        self.client.force_authenticate(self.admin)
        r = self.client.post(
            f"{BASE}/contenus/", {**self.corps, "datePublication": "2020-01-01"}, format="json"
        )
        self.assertEqual(r.status_code, 201, r.content)
        corps = r.json()
        self.assertIn("contenu", corps)  # la réponse est le contenu complet
        self.assertEqual(corps["categorie"], {"id": str(self.cycle.pk), "nom": "Cycle menstruel"})
        self.assertRegex(corps["datePublication"], r"^\d{4}-\d{2}-\d{2}$")
        self.assertNotEqual(corps["datePublication"], "2020-01-01")  # remplie par le serveur
        url = f"{BASE}/contenus/{corps['id']}/"
        r = self.client.patch(url, {"titre": "Les phases du cycle (v2)", "categorie": str(self.sopk.pk)}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["titre"], "Les phases du cycle (v2)")
        self.assertEqual(r.json()["categorie"]["nom"], "SOPK")
        self.assertEqual(self.client.delete(url).status_code, 204)
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_champs_obligatoires(self):
        self.client.force_authenticate(self.admin)
        r = self.client.post(f"{BASE}/contenus/", {}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.json()["code"], "VALIDATION_ERROR")
        for champ in ("titre", "contenu", "auteur", "categorie"):
            self.assertIn(champ, r.json()["details"])
        self.assertNotIn("sousTitre", r.json()["details"])  # facultatif
        r = self.client.post(
            f"{BASE}/contenus/",
            {**self.corps, "categorie": "00000000-0000-0000-0000-000000000000"},
            format="json",
        )
        self.assertEqual(r.status_code, 400)


class CategoriesTests(BaseEducation):
    def test_lecture_pour_toute_utilisatrice(self):
        r = self.client.get(f"{BASE}/categories/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["count"], 2)
        self.assertEqual(set(r.json()["results"][0]), {"id", "nom"})

    def test_un_non_admin_ne_peut_pas_ecrire(self):
        r = self.client.post(f"{BASE}/categories/", {"nom": "Nutrition"}, format="json")
        self.assertEqual(r.status_code, 403)
        self.assertEqual(r.json()["code"], "ACCES_REFUSE")

    def test_creer_renommer_et_nom_unique(self):
        self.client.force_authenticate(self.admin)
        r = self.client.post(f"{BASE}/categories/", {"nom": "Nutrition"}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        cid = r.json()["id"]
        self.assertEqual(
            self.client.post(f"{BASE}/categories/", {"nom": "Nutrition"}, format="json").status_code, 400
        )
        r = self.client.patch(f"{BASE}/categories/{cid}/", {"nom": "Nutrition et sport"}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["nom"], "Nutrition et sport")

    def test_supprimer_une_categorie_non_vide_est_refuse(self):
        self.client.force_authenticate(self.admin)
        r = self.client.delete(f"{BASE}/categories/{self.cycle.pk}/")
        self.assertEqual(r.status_code, 409)
        self.assertEqual(r.json()["code"], "CATEGORIE_NON_VIDE")
        self.assertEqual(r.json()["details"]["nombreContenus"], 1)
        self.assertTrue(Categorie.objects.filter(pk=self.cycle.pk).exists())
        self.assertTrue(ContenuEducatif.objects.filter(pk=self.comprendre.pk).exists())

    def test_supprimer_une_categorie_vide(self):
        vide = Categorie.objects.create(nom="Vide")
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.delete(f"{BASE}/categories/{vide.pk}/").status_code, 204)
        # elle redevient supprimable une fois ses contenus retirés
        ContenuEducatif.objects.filter(categorie=self.cycle).delete()
        self.assertEqual(self.client.delete(f"{BASE}/categories/{self.cycle.pk}/").status_code, 204)

    def test_pas_de_detail_ni_de_put(self):
        self.client.force_authenticate(self.admin)
        url = f"{BASE}/categories/{self.cycle.pk}/"
        self.assertEqual(self.client.get(url).status_code, 405)
        self.assertEqual(self.client.put(url, {"nom": "X"}, format="json").status_code, 405)
