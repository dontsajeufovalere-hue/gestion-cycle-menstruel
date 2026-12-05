from common.exceptions import RegleMetierError

from .models import SuiviSOPK


def verifier_suivi_actif(utilisateur):
    """403 SOPK_NON_ACTIVE sans suivi déclaré ou quand il est en pause. Retourne le suivi."""
    suivi = SuiviSOPK.objects.filter(utilisateur=utilisateur).first()
    if suivi is None or not suivi.actif:
        raise RegleMetierError("SOPK_NON_ACTIVE", "Le suivi SOPK n'est pas déclaré ou est en pause.")
    return suivi
