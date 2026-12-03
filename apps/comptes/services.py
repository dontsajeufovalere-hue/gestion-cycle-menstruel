"""Services du module Comptes : inscription, jetons JWT, code de réinitialisation."""
import hashlib
import logging
import secrets

from django.conf import settings
from django.core.mail import send_mail
from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
from rest_framework_simplejwt.tokens import RefreshToken

from apps.menstruations.services import CyclePredictionService, MenstruationService
from common.exceptions import RegleMetierError

from .models import CodeReinitialisation, Profil, Utilisateur

logger = logging.getLogger(__name__)

CHAMPS_PROFIL = (
    "nom",
    "prenom",
    "pseudonyme",
    "date_naissance",
    "langue",
    "duree_cycle_habituelle",
    "duree_regles_habituelle",
    "date_debut_dernieres_menstruations",
)


# --------------------------------------------------------------------------- inscription
def inscrire(donnees):
    """Compte + profil (+ première menstruation et prédiction) dans UNE transaction.

    Si la première menstruation est refusée, ni le compte ni le profil ne sont créés.
    Retourne (utilisateur, profil, menstruation | None, prediction | None).
    """
    try:
        with transaction.atomic():
            utilisateur = Utilisateur.objects.create_user(
                email=donnees["email"], password=donnees["mot_de_passe"]
            )
            profil = Profil.objects.create(
                utilisateur=utilisateur,
                **{c: donnees[c] for c in CHAMPS_PROFIL if donnees.get(c) is not None},
            )
            menstruation = MenstruationService.creer_menstruation_inscription(profil)
            prediction = CyclePredictionService.actuelle(utilisateur.pk)
    except IntegrityError:
        # Deux inscriptions simultanées avec le même email : l'unicité de la base tranche
        raise RegleMetierError(
            "EMAIL_DEJA_UTILISE", "Un compte existe déjà avec cet email.", "email"
        )
    return utilisateur, profil, menstruation, prediction


# --------------------------------------------------------------------------- jetons
def emettre_jetons(utilisateur):
    refresh = RefreshToken.for_user(utilisateur)
    return {"acces": str(refresh.access_token), "rafraichissement": str(refresh)}


def lire_refresh(jeton):
    """Jeton de rafraîchissement valide (signature, expiration, non révoqué, compte actif)."""
    try:
        refresh = RefreshToken(jeton)
    except TokenError:
        raise RegleMetierError("TOKEN_INVALIDE", "Jeton absent, expiré ou invalide.")
    if not Utilisateur.objects.filter(pk=refresh["user_id"], actif=True).exists():
        raise RegleMetierError("TOKEN_INVALIDE", "Jeton absent, expiré ou invalide.")
    return refresh


def revoquer_jetons(utilisateur):
    """Invalide tous les jetons de rafraîchissement du compte (ex. mot de passe réinitialisé)."""
    for jeton in OutstandingToken.objects.filter(user=utilisateur):
        BlacklistedToken.objects.get_or_create(token=jeton)


# --------------------------------------------------------------------------- mot de passe oublié
def _empreinte(code):
    return hashlib.sha256(code.encode()).hexdigest()


def envoyer_code_reinitialisation(utilisateur):
    """Crée un code à usage unique (les précédents sont annulés) et l'envoie par email."""
    CodeReinitialisation.objects.filter(utilisateur=utilisateur, utilise=False).update(utilise=True)
    # Code long et aléatoire : il suffit seul à identifier le compte, il ne doit pas être devinable
    code = secrets.token_urlsafe(24)
    CodeReinitialisation.objects.create(
        utilisateur=utilisateur,
        code_hash=_empreinte(code),
        date_expiration=timezone.now() + settings.CODE_REINITIALISATION_DUREE,
    )
    heures = int(settings.CODE_REINITIALISATION_DUREE.total_seconds() // 3600)
    try:
        send_mail(
            "Réinitialisation de votre mot de passe",
            f"Voici votre code de réinitialisation (valable {heures} h, usage unique) :\n\n"
            f"Code : {code}\n\n"
            "Si vous n'êtes pas à l'origine de cette demande, ignorez ce message.",
            None,
            [utilisateur.email],
        )
    except Exception:  # la réponse de la route ne doit pas révéler si le compte existe
        logger.exception("Échec de l'envoi du code de réinitialisation")


@transaction.atomic
def reinitialiser_mot_de_passe(code, nouveau_mot_de_passe):
    entree = (
        CodeReinitialisation.objects.select_for_update()
        .select_related("utilisateur")
        .filter(code_hash=_empreinte(code), utilise=False, date_expiration__gt=timezone.now())
        .first()
    )
    if entree is None or not entree.utilisateur.actif:
        raise RegleMetierError("CODE_INVALIDE", "Code de réinitialisation expiré ou déjà utilisé.")
    entree.utilise = True
    entree.save(update_fields=["utilise"])
    utilisateur = entree.utilisateur
    utilisateur.set_password(nouveau_mot_de_passe)
    utilisateur.save(update_fields=["password"])
    revoquer_jetons(utilisateur)  # les anciennes sessions ne survivent pas au changement
