"""Échange avec l'assistant : consignes, contexte, historique, enregistrement des messages."""
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.menstruations.models import Menstruation
from apps.sopk.models import SuiviSOPK
from apps.statistiques.services import StatisticsService
from common.exceptions import RegleMetierError

from .fournisseurs import AssistantIndisponible, obtenir_fournisseur
from .models import Message
from .prompt import CONSIGNES, INTRO_CONTEXTE

TITRE_PAR_DEFAUT = "Nouvelle conversation"
LONGUEUR_TITRE_AUTO = 60
UNE_MICROSECONDE = timedelta(microseconds=1)


def titre_depuis(contenu):
    """Titre court tiré du premier message : une ligne, 60 caractères au plus."""
    ligne = " ".join(contenu.split())
    if len(ligne) <= LONGUEUR_TITRE_AUTO:
        return ligne
    return ligne[: LONGUEUR_TITRE_AUTO - 1].rstrip() + "…"


def normaliser_messages(messages):
    """Alternance stricte user/assistant, en commençant par « user ».

    Deux messages de même rôle consécutifs sont fusionnés ; un début par « assistant »
    (historique tronqué) est retiré. Les API d'IA refusent les autres formes.
    """
    resultat = []
    for message in messages:
        if resultat and resultat[-1]["role"] == message["role"]:
            resultat[-1] = {
                "role": message["role"],
                "content": resultat[-1]["content"] + "\n\n" + message["content"],
            }
        else:
            resultat.append(dict(message))
    while resultat and resultat[0]["role"] != "user":
        resultat.pop(0)
    return resultat


def contexte_utilisatrice(utilisateur):
    """Résumé des données de l'utilisatrice, pour personnaliser les réponses.

    Réservé au réglage ASSISTANT_INCLURE_CONTEXTE (désactivé par défaut). Volontairement
    minimal : jamais d'identité, d'email ni de saisies détaillées.
    """
    lignes = []
    derniere = Menstruation.objects.filter(utilisateur=utilisateur).first()
    if derniere:
        lignes.append(
            f"- Début de ses dernières règles : {derniere.date_debut.isoformat()} "
            f"(durée : {derniere.duree_regles} jours)"
        )
    _, moyennes, _ = StatisticsService.cycles(utilisateur, None)
    if moyennes:
        lignes.append(f"- Durée moyenne de ses cycles : {moyennes['duree_cycle']} jours")
    if SuiviSOPK.objects.filter(utilisateur=utilisateur, actif=True).exists():
        lignes.append(
            "- Elle a déclaré dans l'application un diagnostic de SOPK posé par un professionnel de santé."
        )
    return "\n".join(lignes)


def construire_systeme(utilisateur):
    systeme = CONSIGNES
    if settings.ASSISTANT_INCLURE_CONTEXTE:
        contexte = contexte_utilisatrice(utilisateur)
        if contexte:
            systeme += INTRO_CONTEXTE + contexte
    return systeme


class AssistantService:
    @staticmethod
    def historique(conversation):
        """Les derniers messages de la conversation, du plus ancien au plus récent."""
        recents = list(
            conversation.messages.order_by("-date_envoi")[: settings.ASSISTANT_MESSAGES_HISTORIQUE]
        )
        recents.reverse()
        return [
            {
                "role": "user" if m.auteur == Message.Auteur.UTILISATEUR else "assistant",
                "content": m.contenu,
            }
            for m in recents
        ]

    @classmethod
    def echanger(cls, conversation, contenu, fournisseur=None):
        """Envoie le message à l'IA ; retourne (message de l'utilisatrice, réponse de l'IA).

        L'IA est interrogée AVANT toute écriture : si elle ne répond pas, rien n'est enregistré
        (503 ASSISTANT_INDISPONIBLE) et la personne peut simplement renvoyer son message. Aucune
        transaction n'est ouverte pendant l'appel réseau.
        """
        messages = normaliser_messages(
            cls.historique(conversation) + [{"role": "user", "content": contenu}]
        )
        recu_a = timezone.now()
        try:
            fournisseur = fournisseur or obtenir_fournisseur()
            texte = (
                fournisseur.repondre(construire_systeme(conversation.utilisateur), messages) or ""
            ).strip()
        except AssistantIndisponible:
            texte = ""
        if not texte:
            raise RegleMetierError(
                "ASSISTANT_INDISPONIBLE",
                "L'assistant n'est pas disponible pour le moment : réessayez dans un instant.",
            )
        with transaction.atomic():
            # Dates strictement croissantes : l'ordre ne dépend jamais de la précision de l'horloge
            dernier = conversation.messages.order_by("-date_envoi").first()
            envoye_a = recu_a
            if dernier is not None and envoye_a <= dernier.date_envoi:
                envoye_a = dernier.date_envoi + UNE_MICROSECONDE
            message_utilisateur = Message.objects.create(
                conversation=conversation,
                contenu=contenu,
                auteur=Message.Auteur.UTILISATEUR,
                date_envoi=envoye_a,
            )
            message_ia = Message.objects.create(
                conversation=conversation,
                contenu=texte,
                auteur=Message.Auteur.IA,
                date_envoi=max(timezone.now(), envoye_a + UNE_MICROSECONDE),
            )
            if conversation.titre == TITRE_PAR_DEFAUT:
                conversation.titre = titre_depuis(contenu)
                conversation.save(update_fields=["titre"])
        return message_utilisateur, message_ia
