import re

from django.utils import timezone
from django_filters import rest_framework as filters
from rest_framework import mixins, serializers, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from common.views import ProprietaireMixin

from .models import CyclePrediction, Flux, Menstruation
from .serializers import (
    CyclePredictionSerializer,
    FluxSerializer,
    MenstruationDetailSerializer,
    MenstruationPrecedenteSerializer,
    MenstruationSerializer,
    representer_prediction,
)
from .services import CalendrierService, CyclePredictionService, MenstruationService


class MenstruationFiltre(filters.FilterSet):
    """?dateDebutMin=2026-01-01&dateDebutMax=2026-12-31 (la casse est gérée par le middleware)."""

    date_debut_min = filters.DateFilter(field_name="date_debut", lookup_expr="gte")
    date_debut_max = filters.DateFilter(field_name="date_debut", lookup_expr="lte")

    class Meta:
        model = Menstruation
        fields = []


class MenstruationViewSet(ProprietaireMixin, viewsets.ModelViewSet):
    queryset = Menstruation.objects.all()
    serializer_class = MenstruationSerializer
    filterset_class = MenstruationFiltre
    ordering_fields = ["date_debut"]
    # La spécification ne prévoit que PATCH pour corriger (pas PUT)
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def get_queryset(self):
        queryset = super().get_queryset()
        if self.action == "retrieve":
            queryset = queryset.prefetch_related("flux")
        return queryset

    def get_serializer_class(self):
        if self.action == "retrieve":
            return MenstruationDetailSerializer
        return super().get_serializer_class()

    # ---- réponse commune du POST et du PATCH ---------------------------------
    def _reponse_complete(self, menstruation):
        """{menstruation, menstruationPrecedente, prediction} (spécification, module 3)."""
        precedente = (
            Menstruation.objects.filter(
                utilisateur=menstruation.utilisateur, date_debut__lt=menstruation.date_debut
            )
            .order_by("-date_debut")
            .first()
        )
        prediction = CyclePredictionService.actuelle(menstruation.utilisateur_id)
        return {
            "menstruation": MenstruationSerializer(
                menstruation, context=self.get_serializer_context()
            ).data,
            "menstruation_precedente": (
                MenstruationPrecedenteSerializer(precedente).data if precedente else None
            ),
            "prediction": representer_prediction(prediction),
        }

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        menstruation = serializer.save()
        return Response(self._reponse_complete(menstruation), status=201)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        serializer = self.get_serializer(self.get_object(), data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        menstruation = serializer.save()
        return Response(self._reponse_complete(menstruation))

    def perform_destroy(self, instance):
        MenstruationService.supprimer(instance)

    # ---- flux d'une menstruation -----------------------------------------------
    @action(detail=True, methods=["get", "post"], url_path="flux")
    def flux(self, request, pk=None):
        """GET : flux de la menstruation trié par date. POST : abondance d'un jour (201)."""
        menstruation = self.get_object()  # 404 si elle n'est pas à la personne connectée
        if request.method == "POST":
            serializer = FluxSerializer(
                data=request.data,
                context={**self.get_serializer_context(), "menstruation": menstruation},
            )
            serializer.is_valid(raise_exception=True)
            serializer.save(menstruation=menstruation)
            return Response(serializer.data, status=201)
        page = self.paginate_queryset(menstruation.flux.all())
        serializer = FluxSerializer(page, many=True)
        return self.get_paginated_response(serializer.data)


class FluxViewSet(
    ProprietaireMixin,
    mixins.UpdateModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    """PATCH et DELETE /flux/{id}/ ; la création et la liste passent par la menstruation."""

    champ_proprietaire = "menstruation__utilisateur"
    queryset = Flux.objects.all()
    serializer_class = FluxSerializer
    http_method_names = ["patch", "delete", "head", "options"]


class CyclePredictionViewSet(ProprietaireMixin, mixins.ListModelMixin, viewsets.GenericViewSet):
    """Lecture seule : une prédiction est calculée par l'application, jamais saisie."""

    queryset = CyclePrediction.objects.all()
    serializer_class = CyclePredictionSerializer
    ordering_fields = ["date_calcul"]

    @action(detail=False, methods=["get"])
    def courante(self, request):
        """GET /predictions/courante/ : toujours 200, trois formes (complète, partielle, aucune)."""
        prediction = CyclePredictionService.actuelle(request.user.pk)
        return Response(representer_prediction(prediction))


MOIS_ATTENDU = re.compile(r"^(\d{4})-(0[1-9]|1[0-2])$")


class CalendrierView(APIView):
    """GET /calendrier/?mois=2027-01 : règles réelles et règles estimées du mois.

    Sans paramètre, le mois en cours. La réponse sépare clairement le réel (`reglesReelles`)
    de l'estimé (`reglesEstimees`, `null` si la prédiction est partielle, absente, ou ne
    tombe pas dans ce mois).
    """

    def get(self, request):
        brut = request.query_params.get("mois")
        if brut:
            correspond = MOIS_ATTENDU.match(brut)
            if not correspond or not 1900 <= int(correspond.group(1)) <= 2100:
                raise serializers.ValidationError(
                    {"mois": ["Format attendu : AAAA-MM, par exemple 2027-01."]}
                )
            annee, mois = int(correspond.group(1)), int(correspond.group(2))
        else:
            aujourdhui = timezone.localdate()
            annee, mois = aujourdhui.year, aujourdhui.month
        reelles, estimees = CalendrierService.mois(request.user, annee, mois)
        return Response(
            {
                "mois": f"{annee:04d}-{mois:02d}",
                "regles_reelles": [
                    {"menstruation_id": m.pk, "debut": m.date_debut, "fin": m.fin_regles}
                    for m in reelles
                ],
                "regles_estimees": estimees,
            }
        )
