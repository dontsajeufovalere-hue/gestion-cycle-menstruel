"""Fournisseurs d'IA : tout ce qui parle à un service externe est ici, et nulle part ailleurs.

Un fournisseur est une classe sans argument avec une méthode
`repondre(systeme: str, messages: list[dict]) -> str`. Les messages alternent strictement
`{"role": "user"|"assistant", "content": "…"}`, en commençant et en finissant par « user ».
Il lève AssistantIndisponible quand il ne peut pas répondre.

On choisit le fournisseur par le réglage ASSISTANT_FOURNISSEUR : un nom du REGISTRE ou le chemin
complet d'une classe (utile pour les tests ou pour brancher un autre service).
"""
import json
import logging
import urllib.error
import urllib.parse
import urllib.request

from django.conf import settings
from django.utils.module_loading import import_string

logger = logging.getLogger(__name__)

# Réponse affichée quand l'IA refuse de répondre (filtres de sécurité du fournisseur) : mieux
# vaut une orientation claire qu'un silence ou une erreur technique sur un sujet sensible.
MESSAGE_REPONSE_BLOQUEE = (
    "Je ne peux pas répondre à cette question. Si vous êtes inquiète pour votre santé ou si vous "
    "traversez un moment difficile, parlez-en dès que possible à un professionnel de santé, ou "
    "contactez les services d'urgence de votre pays si vous êtes en danger."
)


class AssistantIndisponible(Exception):
    """Le service d'IA ne peut pas répondre : non configuré, injoignable, erreur, réponse vide.

    Le message sert au diagnostic (journaux, commande `tester_assistant`) ; il n'est jamais
    renvoyé tel quel à l'application, qui reçoit toujours 503 ASSISTANT_INDISPONIBLE.
    """


def appeler_json(requete):
    """Envoie la requête, retourne la réponse JSON décodée. Toute panne -> AssistantIndisponible.

    Journal : seuls le type d'erreur et le statut HTTP sont écrits, jamais le contenu des
    messages (données de santé) ni la clé d'API.
    """
    try:
        with urllib.request.urlopen(requete, timeout=settings.ASSISTANT_DELAI_SECONDES) as reponse:
            return json.loads(reponse.read().decode("utf-8"))
    except (OSError, ValueError) as erreur:
        statut = getattr(erreur, "code", None)
        logger.warning("Assistant : échec de l'appel à l'IA (%s, statut %s)", type(erreur).__name__, statut)
        detail = ""
        if isinstance(erreur, urllib.error.HTTPError):
            try:  # le corps d'une erreur du fournisseur explique la cause (clé refusée, modèle inconnu…)
                detail = " : " + erreur.read(300).decode("utf-8", "replace")
            except Exception:  # noqa: BLE001 - simple aide au diagnostic
                detail = ""
        raise AssistantIndisponible(
            f"{type(erreur).__name__}{f' (HTTP {statut})' if statut else ''}{detail}"
        ) from erreur


class FournisseurAnthropic:
    """API Messages de Claude (https://docs.anthropic.com), sans bibliothèque supplémentaire."""

    URL = "https://api.anthropic.com/v1/messages"
    VERSION_API = "2023-06-01"

    def repondre(self, systeme, messages):
        if not settings.ASSISTANT_CLE_API:
            raise AssistantIndisponible("ANTHROPIC_API_KEY n'est pas configurée.")
        corps = json.dumps(
            {
                "model": settings.ASSISTANT_MODELE,
                "max_tokens": settings.ASSISTANT_MAX_TOKENS,
                "system": systeme,
                "messages": messages,
            }
        ).encode("utf-8")
        requete = urllib.request.Request(
            self.URL,
            data=corps,
            method="POST",
            headers={
                "content-type": "application/json",
                "x-api-key": settings.ASSISTANT_CLE_API,
                "anthropic-version": self.VERSION_API,
            },
        )
        donnees = appeler_json(requete)
        try:
            return "".join(
                bloc.get("text", "") for bloc in donnees["content"] if bloc.get("type") == "text"
            )
        except (KeyError, TypeError, AttributeError) as erreur:
            raise AssistantIndisponible("Réponse du fournisseur illisible.") from erreur


class FournisseurGemini:
    """API Gemini de Google (méthode generateContent), sans bibliothèque supplémentaire.

    Clé : https://aistudio.google.com/apikey. Le modèle se règle avec GEMINI_MODELE ; la
    commande `python manage.py lister_modeles_gemini` donne les noms valides pour votre clé.
    """

    URL = "https://generativelanguage.googleapis.com/v1beta/models/{modele}:generateContent"
    # Raisons pour lesquelles Gemini ne produit pas de texte à cause de ses filtres
    RAISONS_BLOCAGE = {
        "SAFETY",
        "PROHIBITED_CONTENT",
        "BLOCKLIST",
        "SPII",
        "RECITATION",
        "IMAGE_SAFETY",
        "OTHER",
    }
    # Les modèles Gemini « réfléchissent » avant de répondre et ces jetons de réflexion comptent
    # dans la limite de sortie : une limite trop basse peut laisser une réponse vide.
    MIN_JETONS_SORTIE = 2048

    def repondre(self, systeme, messages):
        if not settings.GEMINI_API_KEY:
            raise AssistantIndisponible("GEMINI_API_KEY n'est pas configurée.")
        modele = settings.GEMINI_MODELE.removeprefix("models/")  # accepte « models/gemini-… »
        corps = json.dumps(
            {
                "system_instruction": {"parts": [{"text": systeme}]},
                "contents": [
                    {
                        "role": "user" if message["role"] == "user" else "model",
                        "parts": [{"text": message["content"]}],
                    }
                    for message in messages
                ],
                "generationConfig": {
                    "maxOutputTokens": max(settings.ASSISTANT_MAX_TOKENS, self.MIN_JETONS_SORTIE)
                },
            }
        ).encode("utf-8")
        requete = urllib.request.Request(
            self.URL.format(modele=urllib.parse.quote(modele, safe="")),
            data=corps,
            method="POST",
            headers={"content-type": "application/json", "x-goog-api-key": settings.GEMINI_API_KEY},
        )
        return self.extraire_texte(appeler_json(requete))

    def extraire_texte(self, donnees):
        try:
            candidats = donnees.get("candidates") or []
            texte = ""
            raison = None
            if candidats:
                raison = candidats[0].get("finishReason")
                parties = (candidats[0].get("content") or {}).get("parts") or []
                # les parties « thought » sont la réflexion interne : jamais montrées
                texte = "".join(p.get("text", "") for p in parties if not p.get("thought"))
            bloque = (donnees.get("promptFeedback") or {}).get("blockReason") or (
                raison if raison in self.RAISONS_BLOCAGE else None
            )
        except (AttributeError, TypeError, IndexError) as erreur:
            raise AssistantIndisponible("Réponse du fournisseur illisible.") from erreur
        if texte.strip():
            return texte
        if bloque:
            logger.warning("Assistant : réponse bloquée par le fournisseur (%s)", bloque)
            return MESSAGE_REPONSE_BLOQUEE
        raise AssistantIndisponible(f"Réponse vide du fournisseur (finishReason={raison}).")


class FournisseurSimule:
    """Réponse fixe, sans réseau ni clé : pour développer l'application ou la démontrer."""

    def repondre(self, systeme, messages):
        return (
            "(Réponse simulée, aucune IA n'est connectée.) Les cycles varient d'une personne "
            "à l'autre. Si cela vous inquiète, parlez-en à un professionnel de santé."
        )


REGISTRE = {
    "anthropic": FournisseurAnthropic,
    "gemini": FournisseurGemini,
    "google": FournisseurGemini,
    "simule": FournisseurSimule,
}


def obtenir_fournisseur():
    nom = settings.ASSISTANT_FOURNISSEUR
    try:
        classe = REGISTRE.get(nom) or import_string(nom)
    except ImportError as erreur:
        logger.error("Assistant : ASSISTANT_FOURNISSEUR=%r est inconnu", nom)
        raise AssistantIndisponible("Fournisseur d'IA inconnu.") from erreur
    return classe()