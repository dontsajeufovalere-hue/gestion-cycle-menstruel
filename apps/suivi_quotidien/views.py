from django_filters import rest_framework as filters
from rest_framework import viewsets

from common.filters import FiltreIntervalleDates
from common.views import CatalogueViewSet, ProprietaireMixin, UnEnregistrementParJourMixin

from .models import EnregistrementHumeur, EnregistrementSymptome, Humeur, Symptome
from .serializers import (
    EnregistrementHumeurSerializer,
    EnregistrementSymptomeSerializer,
    HumeurSerializer,
    SymptomeSerializer,
)


class SymptomeViewSet(CatalogueViewSet):
    queryset = Symptome.objects.all()
    serializer_class = SymptomeSerializer
    search_fields = ["nom", "description"]


class HumeurViewSet(CatalogueViewSet):
    queryset = Humeur.objects.all()
    serializer_class = HumeurSerializer
    search_fields = ["nom"]


class EnregistrementSymptomeFiltre(FiltreIntervalleDates):
    symptome = filters.UUIDFilter(field_name="symptome")

    class Meta:
        model = EnregistrementSymptome
        fields = []


class EnregistrementHumeurFiltre(FiltreIntervalleDates):
    humeur = filters.UUIDFilter(field_name="humeur")

    class Meta:
        model = EnregistrementHumeur
        fields = []


class EnregistrementSymptomeViewSet(
    UnEnregistrementParJourMixin, ProprietaireMixin, viewsets.ModelViewSet
):
    champ_element = "symptome"
    queryset = EnregistrementSymptome.objects.all()
    serializer_class = EnregistrementSymptomeSerializer
    filterset_class = EnregistrementSymptomeFiltre
    ordering_fields = ["date_observation", "intensite"]
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]


class EnregistrementHumeurViewSet(
    UnEnregistrementParJourMixin, ProprietaireMixin, viewsets.ModelViewSet
):
    champ_element = "humeur"
    queryset = EnregistrementHumeur.objects.all()
    serializer_class = EnregistrementHumeurSerializer
    filterset_class = EnregistrementHumeurFiltre
    ordering_fields = ["date_observation", "intensite"]
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]
