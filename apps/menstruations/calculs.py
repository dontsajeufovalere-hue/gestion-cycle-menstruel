"""Calculs purs (sans base de données) : durées, moyennes, formules de prédiction.

Document de conception : sections 7.1 à 7.3. Ce module n'importe pas Django,
il peut donc être testé seul.
"""
from datetime import date, timedelta
from typing import NamedTuple, Optional, Sequence

# Seuil d'alerte quand les cycles varient beaucoup (section 9.3, à valider par l'équipe)
SEUIL_VARIABILITE_JOURS = 7


def moyenne_arrondie(durees: Sequence[int]) -> Optional[int]:
    """Moyenne arrondie à l'entier le plus proche, la moitié vers le haut (4,5 -> 5).

    Arithmétique entière : pas d'erreur d'arrondi flottant. None si la liste est vide.
    """
    n = len(durees)
    if n == 0:
        return None
    return (2 * sum(durees) + n) // (2 * n)


def durees_cycles_reels(dates_debut: Sequence[date]) -> list:
    """Durée de chaque cycle réel = écart entre deux dates de début consécutives.

    `dates_debut` : dates de début de toutes les menstruations, triées. Le dernier
    début n'a pas de suivant : il ne produit aucun cycle réel.
    """
    return [(b - a).days for a, b in zip(dates_debut, dates_debut[1:])]


def duree_cycle_de_reference(durees_reelles: Sequence[int], duree_profil: Optional[int]) -> Optional[int]:
    """Durée de cycle utilisée pour dateFin (la plus récente) et pour la prédiction.

    Moyenne des cycles réels s'il y en a ; sinon durée habituelle du profil ;
    sinon None. La durée du profil n'entre jamais dans la moyenne (décision 4).
    """
    if durees_reelles:
        return moyenne_arrondie(durees_reelles)
    return duree_profil


class PredictionCalculee(NamedTuple):
    date_debut_estimee: Optional[date]
    date_fin_estimee: Optional[date]
    fin_regles_estimee: Optional[date]
    duree_regles_estimee: Optional[int]
    message_explicatif: str


def _pluriel(n: int, singulier: str, pluriel: str) -> str:
    return singulier if n <= 1 else pluriel


def calculer_prediction(
    dernier_debut: date,
    durees_regles: Sequence[int],
    durees_reelles: Sequence[int],
    duree_profil: Optional[int],
    en_sopk: bool = False,
) -> PredictionCalculee:
    """Applique les formules de la section 7.3 (au moins une menstruation requise).

    - Cycle de référence inconnu -> prédiction partielle (durée des règles seule).
    - Sinon -> prédiction complète.

    Le message explicatif informe sur la base du calcul et signale les limites.
    Le paramètre `en_sopk` permet d'ajouter un contexte SOPK sans nécessiter
    d'accès à la base de données dans ce module purement calculationnel.
    """
    duree_regles = moyenne_arrondie(durees_regles)
    cycle = duree_cycle_de_reference(durees_reelles, duree_profil)

    if cycle is None:
        return PredictionCalculee(
            None,
            None,
            None,
            duree_regles,
            "Estimation de la durée des règles uniquement. Enregistrez une deuxième "
            "menstruation pour obtenir une estimation complète de la prochaine.",
        )

    debut = dernier_debut + timedelta(days=cycle)
    if durees_reelles:
        n = len(durees_reelles)
        message = f"Estimation basée sur la moyenne de {n} {_pluriel(n, 'cycle', 'cycles')}."
        if max(durees_reelles) - min(durees_reelles) > SEUIL_VARIABILITE_JOURS:
            message += (
                f" Vos cycles varient beaucoup ({min(durees_reelles)} à "
                f"{max(durees_reelles)} jours) : l'estimation est moins précise."
            )
    else:
        message = (
            f"Estimation basée sur la durée de cycle habituelle de votre profil ({cycle} jours)."
        )

    # Ajout du contexte SOPK si demandé (déjà formaté par le service)
    if en_sopk:
        message += (
            " Veuillez noter que votre suivi SOPK est actif : les prédictions "
            "sont estimées en fonction de vos cycles réels et peuvent varier "
            "dû aux variations liées au SOPK. Ces informations ne constituent "
            "en aucun cas un diagnostic médical. Consultez un professionnel "
            "de santé pour un suivi adapté."
        )

    return PredictionCalculee(
        date_debut_estimee=debut,
        date_fin_estimee=debut + timedelta(days=cycle - 1),
        fin_regles_estimee=debut + timedelta(days=duree_regles - 1),
        duree_regles_estimee=duree_regles,
        message_explicatif=message,
    )


def date_fin_menstruation_recente(date_debut: date, cycle: Optional[int]) -> Optional[date]:
    """dateFin de la menstruation la plus récente : début + cycle - 1, ou None."""
    if cycle is None:
        return None
    return date_debut + timedelta(days=cycle - 1)