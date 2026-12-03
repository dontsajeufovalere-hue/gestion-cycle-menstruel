"""Format d'erreur unique de l'API (spécification : « Format des erreurs »).

Toute erreur renvoie le même corps JSON :

    {"code": "MENSTRUATION_CHEVAUCHEMENT", "message": "…", "details": {"dateDebut": ["…"]}}

Les clés de `details` sont écrites en snake_case ici ; le rendu camelCase les transforme.
"""
from django.core.exceptions import PermissionDenied as DjangoPermissionDenied
from django.http import Http404, JsonResponse
from django.views import defaults
from rest_framework import exceptions as drf
from rest_framework.response import Response
from rest_framework.views import exception_handler

# Codes métier et statut HTTP associé (spécification : « Codes d'erreur métier »)
STATUTS = {
    "VALIDATION_ERROR": 400,
    "IDENTIFIANTS_INVALIDES": 401,
    "TOKEN_INVALIDE": 401,
    "COMPTE_INACTIF": 403,
    "ACCES_REFUSE": 403,
    "SOPK_NON_ACTIVE": 403,
    "INTROUVABLE": 404,
    "EMAIL_DEJA_UTILISE": 409,
    "MENSTRUATION_EN_DOUBLE": 409,
    "MENSTRUATION_CHEVAUCHEMENT": 409,
    "MENSTRUATION_AJOUT_INTERDIT": 409,
    "MENSTRUATION_HORS_INTERVALLE": 409,
    "MENSTRUATION_NON_DERNIERE": 409,
    "DUREE_INCOMPATIBLE_FLUX": 409,
    "FLUX_EN_DOUBLE": 409,
    "FLUX_HORS_PERIODE": 400,
    "ELEMENT_CATALOGUE_INACTIF": 400,
    "CATEGORIE_NON_VIDE": 409,
    "SOPK_DEJA_DECLARE": 409,
    "CODE_INVALIDE": 400,
    "MOT_DE_PASSE_INCORRECT": 400,
    "TROP_DE_REQUETES": 429,
    "ERREUR_SERVEUR": 500,
}


class RegleMetierError(Exception):
    """Règle de gestion non respectée.

    - `code` : un code de STATUTS (le statut HTTP en découle) ;
    - `champ` : rattache `message` à un champ dans `details` ;
    - `details` : dictionnaire complet, si plusieurs informations sont à renvoyer.
    """

    def __init__(self, code, message, champ=None, details=None):
        super().__init__(message)
        self.code = code
        self.status = STATUTS[code]  # KeyError si le code n'existe pas : voulu
        self.message = message
        if details is not None:
            self.details = details
        else:
            self.details = {champ: [message]} if champ else {}


def corps_erreur(code, message, details=None):
    return {"code": code, "message": message, "details": details or {}}


def _texte(valeur):
    """Convertit récursivement les ErrorDetail de DRF en texte simple."""
    if isinstance(valeur, dict):
        return {str(k): _texte(v) for k, v in valeur.items()}
    if isinstance(valeur, (list, tuple)):
        return [_texte(v) for v in valeur]
    return str(valeur)


def gestionnaire_exceptions(exc, context):
    """Gestionnaire DRF : toute exception connue devient {code, message, details}."""
    if isinstance(exc, RegleMetierError):
        return Response(corps_erreur(exc.code, exc.message, exc.details), status=exc.status)

    reponse = exception_handler(exc, context)  # gère aussi Http404 et PermissionDenied de Django
    if reponse is None:
        return None  # erreur inattendue : handler500 prend le relais

    if isinstance(exc, drf.ValidationError):
        details = _texte(exc.detail)
        if not isinstance(details, dict):
            details = {"non_field_errors": details}
        corps, statut = corps_erreur(
            "VALIDATION_ERROR", "Les données envoyées sont invalides.", details
        ), 400
    elif isinstance(exc, (drf.NotAuthenticated, drf.AuthenticationFailed)):
        corps, statut = corps_erreur("TOKEN_INVALIDE", "Jeton absent, expiré ou invalide."), 401
    elif isinstance(exc, (drf.PermissionDenied, DjangoPermissionDenied)):
        corps, statut = corps_erreur("ACCES_REFUSE", "Accès refusé."), 403
    elif isinstance(exc, (drf.NotFound, Http404)):
        corps, statut = corps_erreur("INTROUVABLE", "Ressource introuvable."), 404
    elif isinstance(exc, drf.Throttled):
        corps, statut = corps_erreur(
            "TROP_DE_REQUETES", "Trop de requêtes, réessayez plus tard."
        ), 429
    else:  # méthode non autorisée, JSON mal formé, etc.
        corps, statut = corps_erreur("REQUETE_INVALIDE", str(exc.detail)), reponse.status_code
    reponse.data = corps
    reponse.status_code = statut
    return reponse


# ---- pages d'erreur hors DRF (URL inconnue, erreur serveur) : JSON sous /api/ --------------
def erreur_404(request, exception=None):
    if request.path.startswith("/api/"):
        return JsonResponse(corps_erreur("INTROUVABLE", "Ressource introuvable."), status=404)
    return defaults.page_not_found(request, exception)


def erreur_500(request):
    if request.path.startswith("/api/"):
        return JsonResponse(
            corps_erreur("ERREUR_SERVEUR", "Une erreur inattendue est survenue."), status=500
        )
    return defaults.server_error(request)
