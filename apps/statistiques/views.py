from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.menstruations.models import Menstruation
from apps.menstruations.serializers import MenstruationSerializer, representer_prediction
from apps.menstruations.services import CyclePredictionService
from apps.sopk.acces import verifier_suivi_actif
from apps.suivi_quotidien.serializers import (
    EnregistrementHumeurSerializer,
    EnregistrementSymptomeSerializer,
)

from .services import PERIODE_PAR_DEFAUT, PERIODES, StatisticsService, debut_de_periode


class StatistiqueView(APIView):
    """Base des routes de statistiques : paramètre commun `periode` (1M, 3M, 6M ou TOUT)."""

    def lire_periode(self, request):
        periode = request.query_params.get("periode", PERIODE_PAR_DEFAUT).strip().upper()
        if periode not in PERIODES:
            raise serializers.ValidationError(
                {"periode": ["Valeur attendue : 1M, 3M, 6M ou TOUT."]}
            )
        return periode, debut_de_periode(periode)


class TableauDeBordView(StatistiqueView):
    """GET /statistiques/tableau-de-bord/ : prochaine menstruation estimée, durées moyennes,
    dernière menstruation et dernières saisies."""

    def get(self, request):
        periode, debut = self.lire_periode(request)
        prediction = CyclePredictionService.actuelle(request.user.pk)
        derniere = Menstruation.objects.filter(utilisateur=request.user).first()  # la plus récente
        _, moyennes, _ = StatisticsService.cycles(request.user, debut)
        symptomes, humeurs = StatisticsService.derniers_enregistrements(request.user)
        return Response(
            {
                "periode": periode,
                "prediction": representer_prediction(prediction),
                "derniere_menstruation": MenstruationSerializer(derniere).data if derniere else None,
                "moyennes": moyennes,
                "derniers_symptomes": EnregistrementSymptomeSerializer(symptomes, many=True).data,
                "dernieres_humeurs": EnregistrementHumeurSerializer(humeurs, many=True).data,
            }
        )


class CyclesView(StatistiqueView):
    """GET /statistiques/cycles/ : durée de chaque cycle et de chaque période de règles."""

    def get(self, request):
        periode, debut = self.lire_periode(request)
        cycles, moyennes, message = StatisticsService.cycles(request.user, debut)
        corps = {"periode": periode, "cycles": cycles, "moyennes": moyennes}
        if message:
            corps["message"] = message
        return Response(corps)


class SymptomesView(StatistiqueView):
    """GET /statistiques/symptomes/ : fréquence et intensité moyenne par symptôme."""

    def get(self, request):
        periode, debut = self.lire_periode(request)
        symptomes = StatisticsService.symptomes(request.user, debut)
        corps = {"periode": periode, "symptomes": symptomes}
        if not symptomes:
            corps["message"] = "Aucun symptôme enregistré sur cette période."
        return Response(corps)


class HumeursView(StatistiqueView):
    """GET /statistiques/humeurs/ : évolution de l'intensité par humeur."""

    def get(self, request):
        periode, debut = self.lire_periode(request)
        humeurs = StatisticsService.humeurs(request.user, debut)
        corps = {"periode": periode, "humeurs": humeurs}
        if not humeurs:
            corps["message"] = "Aucune humeur enregistrée sur cette période."
        return Response(corps)


class SopkView(StatistiqueView):
    """GET /statistiques/sopk/ : évolution des manifestations SOPK (suivi actif exigé)."""

    def get(self, request):
        verifier_suivi_actif(request.user)  # 403 SOPK_NON_ACTIVE
        periode, debut = self.lire_periode(request)
        manifestations = StatisticsService.sopk(request.user, debut)
        corps = {"periode": periode, "manifestations": manifestations}
        if not manifestations:
            corps["message"] = "Aucune manifestation enregistrée sur cette période."
        return Response(corps)
