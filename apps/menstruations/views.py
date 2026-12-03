from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from common.views import ProprietaireMixin

from .models import CyclePrediction, Flux, Menstruation
from .serializers import (
    CyclePredictionSerializer,
    FluxSerializer,
    MenstruationSerializer,
    PredictionActuelleSerializer,
)
from .services import CyclePredictionService, MenstruationService


class MenstruationViewSet(ProprietaireMixin, viewsets.ModelViewSet):
    queryset = Menstruation.objects.all()
    serializer_class = MenstruationSerializer
    ordering_fields = ["date_debut"]

    def perform_destroy(self, instance):
        MenstruationService.supprimer(instance)


class FluxViewSet(ProprietaireMixin, viewsets.ModelViewSet):
    champ_proprietaire = "menstruation__utilisateur"
    queryset = Flux.objects.all()
    serializer_class = FluxSerializer
    filterset_fields = ["menstruation", "abondance"]
    ordering_fields = ["date_observation"]


class CyclePredictionViewSet(ProprietaireMixin, viewsets.ReadOnlyModelViewSet):
    """Lecture seule : une prédiction est calculée par l'application, jamais saisie."""

    queryset = CyclePrediction.objects.all()
    serializer_class = CyclePredictionSerializer
    ordering_fields = ["date_calcul"]

    @action(detail=False, methods=["get"])
    def actuelle(self, request):
        """GET /api/v1/predictions/actuelle/ : la prédiction de la personne connectée."""
        prediction = CyclePredictionService.actuelle(request.user.pk)
        if prediction is None:
            return Response(
                {"detail": "Aucune prédiction : enregistrez vos règles pour en obtenir une."},
                status=404,
            )
        return Response(PredictionActuelleSerializer(prediction).data)
