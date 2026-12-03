from datetime import timedelta

from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator

# Bornes proposées dans le document (section 9.3, à valider par l'équipe)
INTENSITE_MIN, INTENSITE_MAX = 1, 5
DUREE_CYCLE_MIN, DUREE_CYCLE_MAX = 15, 90
DUREE_REGLES_MIN, DUREE_REGLES_MAX = 1, 15

intensite_validators = [MinValueValidator(INTENSITE_MIN), MaxValueValidator(INTENSITE_MAX)]
duree_cycle_validators = [MinValueValidator(DUREE_CYCLE_MIN), MaxValueValidator(DUREE_CYCLE_MAX)]
duree_regles_validators = [MinValueValidator(DUREE_REGLES_MIN), MaxValueValidator(DUREE_REGLES_MAX)]


def date_pas_dans_le_futur(valeur):
    """Décision 16 : comparée à la date du serveur avec une tolérance d'un jour (UTC+1)."""
    from django.utils import timezone

    if valeur is not None and valeur > timezone.localdate() + timedelta(days=1):
        raise ValidationError("La date ne peut pas être dans le futur.")
