"""Services métier des menstruations (document de conception, section 8.1).

- CycleCalculationService : lit les menstruations d'une utilisatrice et en tire durées et moyennes.
- MenstruationService     : ajout / modification / suppression + recalcul des dateFin.
- CyclePredictionService  : trois situations de prédiction, enregistrement dans CyclePrediction.

Les vues et serializers ne contiennent aucune règle : ils appellent ces services.
Toute règle non respectée lève RegleMetierError (convertie en réponse 400).
"""
import calendar
from datetime import date, timedelta

from django.db import transaction
from django.utils import timezone

from apps.comptes.models import Profil
from common.exceptions import RegleMetierError
from common.validators import DUREE_REGLES_MAX, DUREE_REGLES_MIN

from . import calculs
from .models import CyclePrediction, Flux, Menstruation


def _date_max_autorisee():
    """Décision 16 : la date locale envoyée par l'application peut être « demain » pour le serveur."""
    return timezone.localdate() + timedelta(days=1)


def _verrouiller(utilisateur):
    """Sérialise les écritures concurrentes d'une même utilisatrice (sans effet sous SQLite)."""
    type(utilisateur).objects.select_for_update().filter(pk=utilisateur.pk).first()


# --------------------------------------------------------------------------- calculs
class CycleCalculationService:
    @staticmethod
    def duree_cycle_profil(utilisateur):
        return (
            Profil.objects.filter(utilisateur=utilisateur)
            .values_list("duree_cycle_habituelle", flat=True)
            .first()
        )

    @staticmethod
    def donnees(utilisateur):
        """Dates de début (triées), durées de règles, durées de cycles réels, durée du profil."""
        lignes = list(
            Menstruation.objects.filter(utilisateur=utilisateur)
            .order_by("date_debut")
            .values_list("date_debut", "duree_regles")
        )
        debuts = [d for d, _ in lignes]
        return {
            "debuts": debuts,
            "durees_regles": [r for _, r in lignes],
            "cycles_reels": calculs.durees_cycles_reels(debuts),
            "duree_profil": CycleCalculationService.duree_cycle_profil(utilisateur),
        }

    @staticmethod
    def duree_cycle_reference(utilisateur):
        d = CycleCalculationService.donnees(utilisateur)
        return calculs.duree_cycle_de_reference(d["cycles_reels"], d["duree_profil"])


# --------------------------------------------------------------------------- menstruations
class MenstruationService:
    # ---- validations -------------------------------------------------------
    @staticmethod
    def _valider_valeurs(date_debut, duree_regles):
        if not isinstance(duree_regles, int) or not (
            DUREE_REGLES_MIN <= duree_regles <= DUREE_REGLES_MAX
        ):
            raise RegleMetierError(
                "VALIDATION_ERROR",
                f"La durée des règles doit être comprise entre {DUREE_REGLES_MIN} "
                f"et {DUREE_REGLES_MAX} jours.",
                "duree_regles",
            )
        if date_debut > _date_max_autorisee():
            raise RegleMetierError(
                "VALIDATION_ERROR", "La date de début ne peut pas être dans le futur.", "date_debut"
            )

    @staticmethod
    def _valider_ajout(utilisateur, date_debut, fin_regles):
        """Ajout : seulement après la plus récente, ou avant la première (jamais entre deux)."""
        existantes = Menstruation.objects.filter(utilisateur=utilisateur)
        if not existantes.exists():
            return
        if existantes.filter(date_debut=date_debut).exists():
            raise RegleMetierError(
                "MENSTRUATION_EN_DOUBLE",
                "Une menstruation commençant à cette date existe déjà.",
                "date_debut",
            )
        derniere = existantes.order_by("-date_debut").first()
        premiere = existantes.order_by("date_debut").first()
        if date_debut > derniere.date_debut:
            if date_debut <= derniere.fin_regles:
                raise RegleMetierError(
                    "MENSTRUATION_AJOUT_INTERDIT",
                    "Le début doit suivre la fin des règles de la menstruation la plus récente "
                    f"({derniere.fin_regles.isoformat()}).",
                    "date_debut",
                )
        elif date_debut < premiere.date_debut:
            if fin_regles >= premiere.date_debut:
                raise RegleMetierError(
                    "MENSTRUATION_CHEVAUCHEMENT",
                    f"Chevauche la menstruation du {premiere.date_debut.isoformat()}.",
                    "date_debut",
                )
        else:
            raise RegleMetierError(
                "MENSTRUATION_AJOUT_INTERDIT",
                "Une menstruation ne peut être ajoutée qu'après la plus récente "
                "ou avant la première, jamais entre deux menstruations existantes.",
                "date_debut",
            )

    @staticmethod
    def _valider_modification(menstruation, date_debut, fin_regles):
        """Modification : les jours de règles ne chevauchent aucune menstruation voisine."""
        autres = Menstruation.objects.filter(utilisateur=menstruation.utilisateur).exclude(
            pk=menstruation.pk
        )
        if autres.filter(date_debut=date_debut).exists():
            raise RegleMetierError(
                "MENSTRUATION_EN_DOUBLE",
                "Une menstruation commençant à cette date existe déjà.",
                "date_debut",
            )
        precedente = (
            autres.filter(date_debut__lt=menstruation.date_debut).order_by("-date_debut").first()
        )
        suivante = (
            autres.filter(date_debut__gt=menstruation.date_debut).order_by("date_debut").first()
        )
        if precedente and date_debut <= precedente.fin_regles:
            raise RegleMetierError(
                "MENSTRUATION_HORS_INTERVALLE",
                "La date de début doit suivre la fin des règles de la menstruation "
                f"précédente ({precedente.fin_regles.isoformat()}).",
                "date_debut",
            )
        if suivante and fin_regles >= suivante.date_debut:
            raise RegleMetierError(
                "MENSTRUATION_HORS_INTERVALLE",
                "Les règles doivent se terminer avant le début de la menstruation "
                f"suivante ({suivante.date_debut.isoformat()}).",
                "duree_regles",
            )
        # Un flux ne peut pas tomber hors de la nouvelle période (décision 7)
        hors_periode = menstruation.flux.exclude(date_observation__range=(date_debut, fin_regles))
        if hors_periode.exists():
            message = (
                "Des flux enregistrés tomberaient hors de la nouvelle période de règles : "
                "supprimez-les d'abord."
            )
            raise RegleMetierError(
                "DUREE_INCOMPATIBLE_FLUX",
                message,
                details={
                    "duree_regles": [message],
                    "flux_hors_periode": [
                        d.isoformat() for d in hors_periode.values_list("date_observation", flat=True)
                    ],
                },
            )

    # ---- opérations --------------------------------------------------------
    @staticmethod
    @transaction.atomic
    def creer(utilisateur, date_debut, duree_regles):
        _verrouiller(utilisateur)
        MenstruationService._valider_valeurs(date_debut, duree_regles)
        fin_regles = date_debut + timedelta(days=duree_regles - 1)
        MenstruationService._valider_ajout(utilisateur, date_debut, fin_regles)
        menstruation = Menstruation.objects.create(
            utilisateur=utilisateur, date_debut=date_debut, duree_regles=duree_regles
        )
        MenstruationService.recalculer(utilisateur)
        menstruation.refresh_from_db()
        return menstruation

    @staticmethod
    @transaction.atomic
    def creer_menstruation_inscription(profil):
        """Première menstruation créée à partir du profil (section 6.1).

        À appeler dans la transaction qui crée le compte et le profil. Sans date des
        dernières règles : rien n'est créé (les informations du cycle sont facultatives).
        """
        if not profil.date_debut_dernieres_menstruations:
            return None
        if not profil.duree_regles_habituelle:
            raise RegleMetierError(
                "VALIDATION_ERROR",
                "La durée habituelle des règles est obligatoire quand la date des "
                "dernières règles est renseignée.",
                "duree_regles_habituelle",
            )
        return MenstruationService.creer(
            profil.utilisateur,
            profil.date_debut_dernieres_menstruations,
            profil.duree_regles_habituelle,
        )

    @staticmethod
    @transaction.atomic
    def modifier(menstruation, date_debut=None, duree_regles=None):
        utilisateur = menstruation.utilisateur
        _verrouiller(utilisateur)
        menstruation.refresh_from_db()
        date_debut = date_debut if date_debut is not None else menstruation.date_debut
        duree_regles = duree_regles if duree_regles is not None else menstruation.duree_regles
        MenstruationService._valider_valeurs(date_debut, duree_regles)
        fin_regles = date_debut + timedelta(days=duree_regles - 1)
        MenstruationService._valider_modification(menstruation, date_debut, fin_regles)
        menstruation.date_debut = date_debut
        menstruation.duree_regles = duree_regles
        menstruation.save()  # recalcule fin_regles
        MenstruationService.recalculer(utilisateur)
        menstruation.refresh_from_db()
        return menstruation

    @staticmethod
    @transaction.atomic
    def supprimer(menstruation):
        """Seule la menstruation la plus récente peut être supprimée (décision 8)."""
        utilisateur = menstruation.utilisateur
        _verrouiller(utilisateur)
        plus_recente = (
            Menstruation.objects.filter(utilisateur=utilisateur).order_by("-date_debut").first()
        )
        if plus_recente is None or plus_recente.pk != menstruation.pk:
            raise RegleMetierError(
                "MENSTRUATION_NON_DERNIERE",
                "Seule la menstruation la plus récente peut être supprimée.",
            )
        menstruation.delete()  # supprime aussi ses flux (CASCADE)
        MenstruationService.recalculer(utilisateur)

    # ---- recalcul ----------------------------------------------------------
    @staticmethod
    def recalculer_dates_fin(utilisateur):
        """dateFin = veille du début de la suivante ; pour la plus récente, début + cycle - 1.

        `update()` plutôt que `save()` : dateFin est dérivée, elle ne doit pas changer
        date_modification.
        """
        d = CycleCalculationService.donnees(utilisateur)
        cycle = calculs.duree_cycle_de_reference(d["cycles_reels"], d["duree_profil"])
        menstruations = list(Menstruation.objects.filter(utilisateur=utilisateur).order_by("date_debut"))
        for i, m in enumerate(menstruations):
            if i + 1 < len(menstruations):
                attendue = menstruations[i + 1].date_debut - timedelta(days=1)
            else:
                attendue = calculs.date_fin_menstruation_recente(m.date_debut, cycle)
            if m.date_fin != attendue:
                Menstruation.objects.filter(pk=m.pk).update(date_fin=attendue)

    @staticmethod
    def recalculer(utilisateur):
        """Point d'entrée unique après tout ajout, modification ou suppression (section 6.2)."""
        MenstruationService.recalculer_dates_fin(utilisateur)
        return CyclePredictionService.recalculer(utilisateur)

    @staticmethod
    def valider_date_flux(menstruation, date_observation, flux_existant=None):
        """Règle 6.3 : jour compris entre dateDebut et finRegles, un seul flux par jour."""
        if not (menstruation.date_debut <= date_observation <= menstruation.fin_regles):
            raise RegleMetierError(
                "FLUX_HORS_PERIODE",
                f"La date doit être comprise entre le {menstruation.date_debut.isoformat()} "
                f"et le {menstruation.fin_regles.isoformat()}.",
                "date_observation",
            )
        if date_observation > _date_max_autorisee():
            raise RegleMetierError(
                "VALIDATION_ERROR",
                "La date d'observation ne peut pas être dans le futur.",
                "date_observation",
            )
        doublons = Flux.objects.filter(menstruation=menstruation, date_observation=date_observation)
        if flux_existant is not None:
            doublons = doublons.exclude(pk=flux_existant.pk)
        if doublons.exists():
            raise RegleMetierError(
                "FLUX_EN_DOUBLE",
                "Un flux existe déjà pour ce jour.",
                "date_observation",
            )


# --------------------------------------------------------------------------- prédictions
class CyclePredictionService:
    CHAMPS = (
        "date_debut_estimee",
        "date_fin_estimee",
        "fin_regles_estimee",
        "duree_regles_estimee",
        "message_explicatif",
    )

    @staticmethod
    @transaction.atomic
    def recalculer(utilisateur):
        """Trois situations (7.2). Une nouvelle ligne n'est créée que si le résultat change (décision 11).

        Retourne la prédiction à afficher, ou None si aucune menstruation n'est enregistrée.
        """
        d = CycleCalculationService.donnees(utilisateur)
        if not d["debuts"]:
            # Plus aucune donnée réelle : une estimation ancienne n'aurait plus de base.
            CyclePrediction.objects.filter(utilisateur=utilisateur).delete()
            return None

        resultat = calculs.calculer_prediction(
            d["debuts"][-1], d["durees_regles"], d["cycles_reels"], d["duree_profil"]
        )
        derniere = CyclePrediction.objects.filter(utilisateur=utilisateur).first()  # -date_calcul
        if derniere and all(
            getattr(derniere, c) == getattr(resultat, c) for c in CyclePredictionService.CHAMPS
        ):
            return derniere
        # « La plus récente » se lit par dateCalcul : deux calculs rapprochés ne doivent
        # jamais avoir la même valeur (l'horloge de Windows n'a qu'une précision d'environ
        # 15 ms), sinon `actuelle()` pourrait renvoyer l'ancienne prédiction.
        maintenant = timezone.now()
        if derniere and maintenant <= derniere.date_calcul:
            maintenant = derniere.date_calcul + timedelta(microseconds=1)
        return CyclePrediction.objects.create(
            utilisateur=utilisateur, date_calcul=maintenant, **resultat._asdict()
        )

    @staticmethod
    def actuelle(utilisateur_id):
        """Prédiction affichée : la plus récente (dateCalcul)."""
        return CyclePrediction.objects.filter(utilisateur_id=utilisateur_id).first()

    @staticmethod
    def retard_jours(prediction):
        """Décision 10 : estimation conservée ; retard = aujourd'hui - date estimée (None si pas en retard)."""
        if prediction is None or prediction.date_debut_estimee is None:
            return None
        retard = (timezone.localdate() - prediction.date_debut_estimee).days
        return retard if retard > 0 else None


class CalendrierService:
    """Écran Calendrier : le réel et l'estimé d'un mois, toujours distingués."""

    @staticmethod
    def mois(utilisateur, annee, mois):
        """Retourne (menstruations réelles du mois, règles estimées ou None).

        - réelles : toute menstruation dont les jours de saignement (début à finRegles)
          touchent le mois, même si elle commence le mois précédent ;
        - estimées : seulement si la prédiction est complète ET que ses jours de règles
          estimés touchent ce mois ; sinon None (prédiction partielle, absente, ou autre mois).
        """
        debut_mois = date(annee, mois, 1)
        fin_mois = date(annee, mois, calendar.monthrange(annee, mois)[1])
        reelles = Menstruation.objects.filter(
            utilisateur=utilisateur, date_debut__lte=fin_mois, fin_regles__gte=debut_mois
        ).order_by("date_debut")
        prediction = CyclePredictionService.actuelle(utilisateur.pk)
        estimees = None
        if (
            prediction is not None
            and prediction.date_debut_estimee is not None
            and prediction.date_debut_estimee <= fin_mois
            and prediction.fin_regles_estimee >= debut_mois
        ):
            estimees = {
                "debut": prediction.date_debut_estimee,
                "fin": prediction.fin_regles_estimee,
            }
        return list(reelles), estimees
