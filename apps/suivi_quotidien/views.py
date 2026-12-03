from rest_framework import viewsets

from common.views import CatalogueMixin, ProprietaireMixin

from .models import EnregistrementHumeur, EnregistrementSymptome, Humeur, Symptome
from .serializers import (
    EnregistrementHumeurSerializer,
    EnregistrementSymptomeSerializer,
    HumeurSerializer,
    SymptomeSerializer,
)


class SymptomeViewSet(CatalogueMixin, viewsets.ModelViewSet):
    queryset = Symptome.objects.all()
    serializer_class = SymptomeSerializer
    filterset_fields = ["actif"]
    search_fields = ["nom", "description"]


class HumeurViewSet(CatalogueMixin, viewsets.ModelViewSet):
    queryset = Humeur.objects.all()
    serializer_class = HumeurSerializer
    filterset_fields = ["actif"]
    search_fields = ["nom"]


class EnregistrementSymptomeViewSet(ProprietaireMixin, viewsets.ModelViewSet):
    queryset = EnregistrementSymptome.objects.all()
    serializer_class = EnregistrementSymptomeSerializer
    filterset_fields = ["symptome", "date_observation"]
    ordering_fields = ["date_observation", "intensite"]


class EnregistrementHumeurViewSet(ProprietaireMixin, viewsets.ModelViewSet):
    queryset = EnregistrementHumeur.objects.all()
    serializer_class = EnregistrementHumeurSerializer
    filterset_fields = ["humeur", "date_observation"]
    ordering_fields = ["date_observation", "intensite"]
