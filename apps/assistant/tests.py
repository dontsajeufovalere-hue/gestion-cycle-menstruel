
import json
import urllib.error
from datetime import date
from unittest.mock import MagicMock, patch

from django.core.cache import cache
from django.test import SimpleTestCase, override_settings
from django.utils import timezone
from rest_framework.test import APITestCase

from apps.comptes.models import Utilisateur
from apps.menstruations.services import MenstruationService
from apps.sopk.models import SuiviSOPK

from .fournisseurs import (
    AssistantIndisponible,
    FournisseurAnthropic,
    FournisseurSimule,
    obtenir_fournisseur,
)
from .models import Conversation, Message
from .services import TITRE_PAR_DEFAUT, normaliser_messages, titre_depuis

BASE = "/api/v1"
REPONSE = "Les cycles varient d'une personne à l'autre. Si cela vous inquiète, parlez-en à un professionnel de santé."


class FournisseurFactice:
    """IA de test : enregistre les appels et répond ce qu'on lui demande de répondre."""

    appels = []
    reponse = REPONSE
    panne = False

    def repondre(self, systeme, messages):
        FournisseurFactice.appels.append({"systeme": systeme, "messages": messages})
        if FournisseurFactice.panne:
            raise AssistantIndisponible("panne")
        return FournisseurFactice.reponse


@override_settings(ASSISTANT_FOURNISSEUR="apps.assistant.tests.FournisseurFactice")
class BaseAssistant(APITestCase):
    def setUp(self):
        cache.clear()  # les limites de tentatives ne doivent pas fuir d'un test à l'autre
        FournisseurFactice.appels = []
        FournisseurFactice.reponse = REPONSE
        FournisseurFactice.panne = False
        self.u = Utilisateur.objects.create_user(email="u@exemple.cm", password="motdepasse1")
        self.autre = Utilisateur.objects.create_user(email="b@exemple.cm", password="motdepasse1")
        self.client.force_authenticate(self.u)

    def conversation(self, titre="Règles irrégulières"):
        r = self.client.post(f"{BASE}/conversations/", {"titre": titre}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        return r.json()["id"]

    def envoyer(self, cid, contenu="Mes règles sont irrégulières, est-ce normal ?"):
        return self.client.post(f"{BASE}/conversations/{cid}/messages/", {"contenu": contenu}, format="json")


class ConversationsTests(BaseAssistant):
    def test_demarrer_avec_ou_sans_titre(self):
        r = self.client.post(f"{BASE}/conversations/", {"titre": "Mon SOPK"}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(set(r.json()), {"id", "titre", "dateCreation"})
        self.assertEqual(r.json()["titre"], "Mon SOPK")
        r = self.client.post(f"{BASE}/conversations/", {}, format="json")
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.json()["titre"], TITRE_PAR_DEFAUT)
        self.assertEqual(Conversation.objects.get(pk=r.json()["id"]).utilisateur, self.u)

    def test_le_titre_donne_n_est_jamais_vide(self):
        for vide in ("", "   "):
            r = self.client.post(f"{BASE}/conversations/", {"titre": vide}, format="json")
            self.assertEqual(r.status_code, 400)
            self.assertEqual(r.json()["code"], "VALIDATION_ERROR")
            self.assertIn("titre", r.json()["details"])

    def test_liste_de_la_plus_recente_a_la_plus_ancienne(self):
        self.conversation("Première")
        self.conversation("Seconde")
        r = self.client.get(f"{BASE}/conversations/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual([c["titre"] for c in r.json()["results"]], ["Seconde", "Première"])

    def test_detail_avec_les_messages_dans_l_ordre(self):
        cid = self.conversation()
        self.envoyer(cid, "Premier")
        self.envoyer(cid, "Second")
        corps = self.client.get(f"{BASE}/conversations/{cid}/").json()
        self.assertEqual(set(corps), {"id", "titre", "dateCreation", "messages"})
        self.assertEqual(
            [(m["auteur"], m["contenu"]) for m in corps["messages"]],
            [("UTILISATEUR", "Premier"), ("IA", REPONSE), ("UTILISATEUR", "Second"), ("IA", REPONSE)],
        )
        self.assertEqual(set(corps["messages"][0]), {"id", "contenu", "auteur", "dateEnvoi"})

    def test_renommer(self):
        cid = self.conversation()
        r = self.client.patch(f"{BASE}/conversations/{cid}/", {"titre": "Alimentation"}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["titre"], "Alimentation")
        r = self.client.patch(f"{BASE}/conversations/{cid}/", {"titre": ""}, format="json")
        self.assertEqual(r.status_code, 400)

    def test_supprimer_efface_les_messages(self):
        cid = self.conversation()
        self.envoyer(cid)
        self.assertEqual(Message.objects.count(), 2)
        self.assertEqual(self.client.delete(f"{BASE}/conversations/{cid}/").status_code, 204)
        self.assertEqual(Message.objects.count(), 0)
        self.assertEqual(self.client.get(f"{BASE}/conversations/{cid}/").status_code, 404)

    def test_put_et_ancienne_route_messages(self):
        cid = self.conversation()
        self.assertEqual(self.client.put(f"{BASE}/conversations/{cid}/", {"titre": "X"}, format="json").status_code, 405)
        self.assertEqual(self.client.get(f"{BASE}/messages/").status_code, 404)

    def test_une_autre_utilisatrice_ne_voit_rien(self):
        cid = self.conversation()
        self.envoyer(cid)
        self.client.force_authenticate(self.autre)
        self.assertEqual(self.client.get(f"{BASE}/conversations/").json()["count"], 0)
        for reponse in (
            self.client.get(f"{BASE}/conversations/{cid}/"),
            self.client.patch(f"{BASE}/conversations/{cid}/", {"titre": "X"}, format="json"),
            self.client.delete(f"{BASE}/conversations/{cid}/"),
            self.envoyer(cid, "Intrus"),
        ):
            self.assertEqual(reponse.status_code, 404)
            self.assertEqual(reponse.json()["code"], "INTROUVABLE")
        self.assertEqual(Message.objects.count(), 2)

    def test_connexion_requise(self):
        self.client.force_authenticate(None)
        r = self.client.get(f"{BASE}/conversations/")
        self.assertEqual(r.status_code, 401)
        self.assertEqual(r.json()["code"], "TOKEN_INVALIDE")


class EnvoiDeMessageTests(BaseAssistant):
    def test_reponse_avec_le_message_et_la_reponse_de_l_ia(self):
        cid = self.conversation()
        r = self.envoyer(cid)
        self.assertEqual(r.status_code, 201, r.content)
        corps = r.json()
        self.assertEqual(set(corps), {"messageUtilisateur", "messageIa"})
        self.assertEqual(corps["messageUtilisateur"]["auteur"], "UTILISATEUR")
        self.assertEqual(corps["messageUtilisateur"]["contenu"], "Mes règles sont irrégulières, est-ce normal ?")
        self.assertEqual(corps["messageIa"]["auteur"], "IA")
        self.assertEqual(corps["messageIa"]["contenu"], REPONSE)
        self.assertEqual(set(corps["messageIa"]), {"id", "contenu", "auteur", "dateEnvoi"})
        messages = list(Message.objects.filter(conversation_id=cid).order_by("date_envoi"))
        self.assertEqual([m.auteur for m in messages], ["UTILISATEUR", "IA"])
        self.assertLess(messages[0].date_envoi, messages[1].date_envoi)

    def test_l_ordre_est_strict_meme_avec_une_horloge_figee(self):
        # Sous Windows l'horloge n'a qu'une précision d'environ 15 ms : deux messages rapprochés
        # pourraient avoir la même date et s'afficher dans le désordre.
        cid = self.conversation()
        fige = timezone.now()
        with patch("django.utils.timezone.now", return_value=fige):
            self.envoyer(cid, "Un")
            self.envoyer(cid, "Deux")
        ordre = [(m.auteur, m.contenu) for m in Message.objects.filter(conversation_id=cid).order_by("date_envoi")]
        self.assertEqual(
            ordre, [("UTILISATEUR", "Un"), ("IA", REPONSE), ("UTILISATEUR", "Deux"), ("IA", REPONSE)]
        )
        dates = list(Message.objects.filter(conversation_id=cid).order_by("date_envoi").values_list("date_envoi", flat=True))
        self.assertEqual(len(set(dates)), 4)

    def test_l_ia_recoit_les_consignes_et_le_message(self):
        cid = self.conversation()
        self.envoyer(cid, "Bonjour")
        appel = FournisseurFactice.appels[-1]
        self.assertEqual(appel["messages"], [{"role": "user", "content": "Bonjour"}])
        for attendu in ("aucun diagnostic", "professionnel de santé", "Signaux d'alerte"):
            self.assertIn(attendu.lower(), appel["systeme"].lower())

    def test_l_historique_est_renvoye_a_l_ia(self):
        cid = self.conversation()
        self.envoyer(cid, "Premier")
        self.envoyer(cid, "Second")
        self.assertEqual(
            FournisseurFactice.appels[-1]["messages"],
            [
                {"role": "user", "content": "Premier"},
                {"role": "assistant", "content": REPONSE},
                {"role": "user", "content": "Second"},
            ],
        )

    def test_l_historique_est_limite_et_commence_par_la_personne(self):
        cid = self.conversation()
        for numero in range(1, 4):
            self.envoyer(cid, f"Message {numero}")
        with self.settings(ASSISTANT_MESSAGES_HISTORIQUE=3):
            self.envoyer(cid, "Message 4")
        # les 3 derniers messages sont [IA 2, personne 3, IA 3] : l'IA du début est retirée
        self.assertEqual(
            FournisseurFactice.appels[-1]["messages"],
            [
                {"role": "user", "content": "Message 3"},
                {"role": "assistant", "content": REPONSE},
                {"role": "user", "content": "Message 4"},
            ],
        )

    def test_le_titre_par_defaut_est_remplace_par_le_premier_message(self):
        r = self.client.post(f"{BASE}/conversations/", {}, format="json")
        cid = r.json()["id"]
        self.envoyer(cid, "Mes règles sont irrégulières, est-ce normal ?")
        self.assertEqual(
            self.client.get(f"{BASE}/conversations/{cid}/").json()["titre"],
            "Mes règles sont irrégulières, est-ce normal ?",
        )
        self.envoyer(cid, "Autre question")
        self.assertEqual(Conversation.objects.get(pk=cid).titre, "Mes règles sont irrégulières, est-ce normal ?")

    def test_un_titre_choisi_n_est_pas_remplace(self):
        cid = self.conversation("Mon titre")
        self.envoyer(cid)
        self.assertEqual(Conversation.objects.get(pk=cid).titre, "Mon titre")

    def test_message_invalide(self):
        cid = self.conversation()
        for corps in ({}, {"contenu": ""}, {"contenu": "   "}, {"contenu": "x" * 2001}):
            r = self.client.post(f"{BASE}/conversations/{cid}/messages/", corps, format="json")
            self.assertEqual(r.status_code, 400, corps)
            self.assertEqual(r.json()["code"], "VALIDATION_ERROR")
            self.assertIn("contenu", r.json()["details"])
        self.assertEqual(FournisseurFactice.appels, [])  # l'IA n'est pas appelée
        self.assertEqual(Message.objects.count(), 0)
        self.assertEqual(self.envoyer(cid, "x" * 2000).status_code, 201)

    def test_on_ne_peut_pas_se_faire_passer_pour_l_ia(self):
        cid = self.conversation()
        r = self.client.post(
            f"{BASE}/conversations/{cid}/messages/", {"contenu": "Bonjour", "auteur": "IA"}, format="json"
        )
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.json()["messageUtilisateur"]["auteur"], "UTILISATEUR")

    def test_ia_indisponible_rien_n_est_enregistre(self):
        cid = self.client.post(f"{BASE}/conversations/", {}, format="json").json()["id"]
        FournisseurFactice.panne = True
        r = self.envoyer(cid)
        self.assertEqual(r.status_code, 503)
        self.assertEqual(r.json()["code"], "ASSISTANT_INDISPONIBLE")
        self.assertEqual(Message.objects.count(), 0)  # on peut renvoyer le message sans doublon
        self.assertEqual(Conversation.objects.get(pk=cid).titre, TITRE_PAR_DEFAUT)
        FournisseurFactice.panne = False
        self.assertEqual(self.envoyer(cid).status_code, 201)

    def test_reponse_vide_de_l_ia(self):
        cid = self.conversation()
        FournisseurFactice.reponse = "   "
        r = self.envoyer(cid)
        self.assertEqual(r.status_code, 503)
        self.assertEqual(r.json()["code"], "ASSISTANT_INDISPONIBLE")
        self.assertEqual(Message.objects.count(), 0)

    @override_settings(ASSISTANT_FOURNISSEUR="inconnu.fournisseur.Introuvable")
    def test_fournisseur_mal_configure(self):
        cid = self.conversation()
        r = self.envoyer(cid)
        self.assertEqual(r.status_code, 503)
        self.assertEqual(r.json()["code"], "ASSISTANT_INDISPONIBLE")

    def test_limite_de_messages_par_heure(self):
        cid = self.conversation()
        statuts = [self.envoyer(cid, f"Question {n}").status_code for n in range(31)]
        self.assertEqual(statuts[:30], [201] * 30)
        self.assertEqual(statuts[30], 429)
        self.assertEqual(self.envoyer(cid).json()["code"], "TROP_DE_REQUETES")
        # la limite ne concerne que l'envoi de messages
        self.assertEqual(self.client.get(f"{BASE}/conversations/").status_code, 200)


class ContexteTests(BaseAssistant):
    def setUp(self):
        super().setUp()
        patcher = patch("django.utils.timezone.localdate", return_value=date(2026, 12, 11))
        patcher.start()
        self.addCleanup(patcher.stop)
        MenstruationService.creer(self.u, date(2026, 11, 10), 5)
        MenstruationService.creer(self.u, date(2026, 12, 10), 4)
        SuiviSOPK.objects.create(utilisateur=self.u)

    def test_aucune_donnee_de_sante_n_est_envoyee_par_defaut(self):
        cid = self.conversation()
        self.envoyer(cid)
        systeme = FournisseurFactice.appels[-1]["systeme"]
        for jamais in ("2026-12-10", "SOPK posé", "Durée moyenne", "u@exemple.cm"):
            self.assertNotIn(jamais, systeme)

    def test_contexte_envoye_quand_le_reglage_est_active(self):
        cid = self.conversation()
        with self.settings(ASSISTANT_INCLURE_CONTEXTE=True):
            self.envoyer(cid)
        systeme = FournisseurFactice.appels[-1]["systeme"]
        self.assertIn("Début de ses dernières règles : 2026-12-10 (durée : 4 jours)", systeme)
        self.assertIn("Durée moyenne de ses cycles : 30.0 jours", systeme)
        self.assertIn("diagnostic de SOPK", systeme)
        self.assertNotIn("u@exemple.cm", systeme)  # jamais l'identité

    def test_pas_de_section_contexte_sans_donnees(self):
        self.client.force_authenticate(self.autre)
        cid = self.conversation()
        with self.settings(ASSISTANT_INCLURE_CONTEXTE=True):
            self.envoyer(cid)
        self.assertNotIn("Informations enregistrées", FournisseurFactice.appels[-1]["systeme"])


class FournisseurAnthropicTests(SimpleTestCase):
    @staticmethod
    def reponse_http(donnees):
        urlopen = MagicMock()
        urlopen.return_value.__enter__.return_value.read.return_value = json.dumps(donnees).encode("utf-8")
        return urlopen

    @override_settings(ASSISTANT_CLE_API="cle-de-test", ASSISTANT_MODELE="modele-de-test", ASSISTANT_MAX_TOKENS=123)
    def test_requete_envoyee_a_l_api(self):
        urlopen = self.reponse_http(
            {"content": [{"type": "text", "text": "Bonjour "}, {"type": "tool_use"}, {"type": "text", "text": "!"}]}
        )
        with patch("urllib.request.urlopen", urlopen):
            texte = FournisseurAnthropic().repondre("Consignes", [{"role": "user", "content": "Salut"}])
        self.assertEqual(texte, "Bonjour !")  # seuls les blocs de texte, assemblés
        requete = urlopen.call_args[0][0]
        self.assertEqual(requete.full_url, "https://api.anthropic.com/v1/messages")
        self.assertEqual(requete.get_method(), "POST")
        self.assertEqual(requete.get_header("X-api-key"), "cle-de-test")
        self.assertEqual(requete.get_header("Anthropic-version"), "2023-06-01")
        self.assertEqual(
            json.loads(requete.data),
            {
                "model": "modele-de-test",
                "max_tokens": 123,
                "system": "Consignes",
                "messages": [{"role": "user", "content": "Salut"}],
            },
        )
        self.assertEqual(urlopen.call_args[1]["timeout"], 30)

    @override_settings(ASSISTANT_CLE_API="")
    def test_sans_cle_aucun_appel_reseau(self):
        urlopen = MagicMock()
        with patch("urllib.request.urlopen", urlopen):
            with self.assertRaises(AssistantIndisponible):
                FournisseurAnthropic().repondre("Consignes", [{"role": "user", "content": "Salut"}])
        urlopen.assert_not_called()

    @override_settings(ASSISTANT_CLE_API="cle-de-test")
    def test_les_pannes_deviennent_assistant_indisponible(self):
        pannes = [
            MagicMock(side_effect=urllib.error.URLError("hors ligne")),
            MagicMock(side_effect=urllib.error.HTTPError("https://x", 529, "Surcharge", {}, None)),
            MagicMock(side_effect=TimeoutError()),
            self.reponse_http({"inattendu": True}),  # pas de clé « content »
            self.reponse_http({"content": "pas une liste"}),
        ]
        for urlopen in pannes:
            with patch("urllib.request.urlopen", urlopen):
                with self.assertRaises(AssistantIndisponible):
                    FournisseurAnthropic().repondre("Consignes", [{"role": "user", "content": "Salut"}])

    @override_settings(ASSISTANT_CLE_API="cle-de-test")
    def test_reponse_non_json(self):
        urlopen = MagicMock()
        urlopen.return_value.__enter__.return_value.read.return_value = b"<html>erreur</html>"
        with patch("urllib.request.urlopen", urlopen):
            with self.assertRaises(AssistantIndisponible):
                FournisseurAnthropic().repondre("Consignes", [{"role": "user", "content": "Salut"}])


class OutilsTests(SimpleTestCase):
    @override_settings(ASSISTANT_FOURNISSEUR="simule")
    def test_fournisseur_simule(self):
        fournisseur = obtenir_fournisseur()
        self.assertIsInstance(fournisseur, FournisseurSimule)
        self.assertIn("professionnel de santé", fournisseur.repondre("", []))

    @override_settings(ASSISTANT_FOURNISSEUR="anthropic")
    def test_fournisseur_par_defaut(self):
        self.assertIsInstance(obtenir_fournisseur(), FournisseurAnthropic)

    @override_settings(ASSISTANT_FOURNISSEUR="apps.assistant.tests.FournisseurFactice")
    def test_fournisseur_par_chemin(self):
        self.assertIsInstance(obtenir_fournisseur(), FournisseurFactice)

    @override_settings(ASSISTANT_FOURNISSEUR="nimporte.quoi")
    def test_fournisseur_inconnu(self):
        with self.assertRaises(AssistantIndisponible):
            obtenir_fournisseur()

    def test_titre_depuis(self):
        self.assertEqual(titre_depuis("  Bonjour\n  tout   le monde "), "Bonjour tout le monde")
        long = "mot " * 40
        titre = titre_depuis(long)
        self.assertEqual(len(titre), 60)
        self.assertTrue(titre.endswith("…"))

    def test_normaliser_messages(self):
        u = lambda t: {"role": "user", "content": t}  # noqa: E731
        a = lambda t: {"role": "assistant", "content": t}  # noqa: E731
        self.assertEqual(normaliser_messages([u("1"), a("2"), u("3")]), [u("1"), a("2"), u("3")])
        self.assertEqual(normaliser_messages([a("0"), u("1")]), [u("1")])  # commence par la personne
        self.assertEqual(normaliser_messages([u("1"), u("2")]), [u("1\n\n2")])  # fusionne les doublons