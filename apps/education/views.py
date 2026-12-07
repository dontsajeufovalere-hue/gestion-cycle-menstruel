from rest_framework import viewsets

from common.permissions import LectureTousEcritureSuperAdmin

from .models import Categorie, ContenuEducatif
from .serializers import CategorieSerializer, ContenuEducatifSerializer


class CategorieViewSet(viewsets.ModelViewSet):
    permission_classes = [LectureTousEcritureSuperAdmin]
    queryset = Categorie.objects.all()
    serializer_class = CategorieSerializer
    search_fields = ["nom"]


class ContenuEducatifViewSet(viewsets.ModelViewSet):
    permission_classes = [LectureTousEcritureSuperAdmin]
    queryset = ContenuEducatif.objects.select_related("categorie")
    serializer_class = ContenuEducatifSerializer
    filterset_fields = ["categorie"]
    # Recherche simple par mot-clé (ContenuSearchService viendra plus tard)
    search_fields = ["titre", "sous_titre", "mots_cles", "contenu"]
    ordering_fields = ["date_publication"]
