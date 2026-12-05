"""Statistiques calculées à la demande (document de conception, section 9.2).

Aucune table : tout est lu dans les enregistrements existants, rien n'est copié.
Les moyennes des statistiques s'affichent avec une décimale (29,5) ; seules les
prédictions utilisent des moyennes arrondies à l'entier.
"""
import calendar
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from django.utils import timezone

from apps.menstruations import calculs
from apps.menstruations.models import Menstruation
from apps.sopk.models import SuiviManifestationSOPK
from apps.suivi_quotidien.models import EnregistrementHumeur, EnregistrementSymptome

PERIODE_PAR_DEFAUT = "3M"
# Nombre de mois remontés ; None = tout l'historique
PERIODES = {"1M": 1, "3M": 3, "6M": 6, "TOUT": None}
NOMBRE_DERNIERS_ENREGISTREMENTS = 5


def reculer_mois(jour, nombre):
    """`jour` moins `nombre` mois, en restant dans le mois d'arrivée (31 mars - 1 mois = 28 février)."""
    index = jour.year * 12 + (jour.month - 1) - nombre
    annee, mois = divmod(index, 12)
    mois += 1
    return date(annee, mois, min(jour.day, calendar.monthrange(annee, mois)[1]))


def debut_de_periode(periode):
    """Premier jour inclus de la période (None pour TOUT). `periode` est déjà validée."""
    mois = PERIODES[periode]
    return None if mois is None else reculer_mois(timezone.localdate(), mois)


def moyenne_1_decimale(valeurs):
    """Moyenne à une décimale, la moitié vers le haut (3,25 -> 3,3). None si aucune valeur."""
    if not valeurs:
        return None
    moyenne = Decimal(sum(valeurs)) / Decimal(len(valeurs))
    return float(moyenne.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


class StatisticsService:
    @staticmethod
    def cycles(utilisateur, debut):
        """Cycles RÉELS : une menstruation suivie d'une autre (durée = écart entre les deux débuts).

        Le cycle en cours n'y figure pas : sa fin n'est qu'estimée. Retourne
        (liste de cycles, moyennes ou None, message ou None).
        """
        menstruations = list(Menstruation.objects.filter(utilisateur=utilisateur).order_by("date_debut"))
        durees = calculs.durees_cycles_reels([m.date_debut for m in menstruations])
        cycles = [
            {
                "menstruation_id": m.pk,
                "date_debut": m.date_debut,
                "duree_cycle": duree,
                "duree_regles": m.duree_regles,
            }
            for m, duree in zip(menstruations, durees)
            if debut is None or m.date_debut >= debut
        ]
        if cycles:
            moyennes = {
                "duree_cycle": moyenne_1_decimale([c["duree_cycle"] for c in cycles]),
                "duree_regles": moyenne_1_decimale([c["duree_regles"] for c in cycles]),
            }
            return cycles, moyennes, None
        if len(menstruations) < 2:
            message = "Enregistrez au moins deux menstruations pour obtenir des statistiques de cycle."
        else:
            message = "Aucun cycle complet sur cette période : essayez une période plus longue."
        return [], None, message

    @staticmethod
    def _par_element(queryset, champ, avec_evolution):
        """Regroupe des observations par élément du catalogue : fréquence (jours enregistrés,
        un enregistrement par jour et par élément), intensité moyenne, et si demandé la suite
        chronologique des intensités. Du plus fréquent au moins fréquent."""
        lignes = queryset.order_by("date_observation").values_list(
            f"{champ}_id", f"{champ}__nom", "date_observation", "intensite"
        )
        groupes = {}
        for element_id, nom, jour, intensite in lignes:
            groupe = groupes.setdefault(element_id, {"nom": nom, "points": []})
            groupe["points"].append((jour, intensite))
        resultat = []
        for element_id, groupe in groupes.items():
            intensites = [intensite for _, intensite in groupe["points"]]
            entree = {
                champ: {"id": element_id, "nom": groupe["nom"]},
                "frequence": len(intensites),
                "intensite_moyenne": moyenne_1_decimale(intensites),
            }
            if avec_evolution:
                entree["evolution"] = [
                    {"date": jour, "intensite": intensite} for jour, intensite in groupe["points"]
                ]
            resultat.append(entree)
        resultat.sort(key=lambda e: (-e["frequence"], e[champ]["nom"]))
        return resultat

    @staticmethod
    def _depuis(queryset, debut):
        return queryset if debut is None else queryset.filter(date_observation__gte=debut)

    @classmethod
    def symptomes(cls, utilisateur, debut):
        base = cls._depuis(EnregistrementSymptome.objects.filter(utilisateur=utilisateur), debut)
        return cls._par_element(base, "symptome", avec_evolution=False)

    @classmethod
    def humeurs(cls, utilisateur, debut):
        base = cls._depuis(EnregistrementHumeur.objects.filter(utilisateur=utilisateur), debut)
        return cls._par_element(base, "humeur", avec_evolution=True)

    @classmethod
    def sopk(cls, utilisateur, debut):
        base = cls._depuis(
            SuiviManifestationSOPK.objects.filter(suivi__utilisateur=utilisateur), debut
        )
        return cls._par_element(base, "manifestation", avec_evolution=True)

    @staticmethod
    def derniers_enregistrements(utilisateur):
        """Les dernières saisies de symptômes et d'humeurs, de la plus récente à la plus ancienne."""
        n = NOMBRE_DERNIERS_ENREGISTREMENTS
        symptomes = EnregistrementSymptome.objects.filter(utilisateur=utilisateur).select_related(
            "symptome"
        )[:n]
        humeurs = EnregistrementHumeur.objects.filter(utilisateur=utilisateur).select_related(
            "humeur"
        )[:n]
        return list(symptomes), list(humeurs)
