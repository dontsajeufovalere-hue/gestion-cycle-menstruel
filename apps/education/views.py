from django.db.models import ProtectedError
from django_filters import rest_framework as filters
from rest_framework import mixins, viewsets

from common.exceptions import RegleMetierError
from common.permissions import LectureTousEcritureSuperAdmin

from .models import Categorie, ContenuEducatif
from .serializers import CategorieSerializer, ContenuDetailSerializer, ContenuListeSerializer
from .services import ContenuSearchService


class CategorieViewSet(
    mixins.ListModelMixin,
    mixins.CreateModelMixin,
    mixins.UpdateModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    """GET (liste) pour toute utilisatrice connectée ; POST, PATCH, DELETE : super admin."""

    permission_classes = [LectureTousEcritureSuperAdmin]
    queryset = Categorie.objects.all()
    serializer_class = CategorieSerializer
    search_fields = ["nom"]
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def perform_destroy(self, instance):
        nombre = instance.contenus.count()
        if nombre:
            raise RegleMetierError(
                "CATEGORIE_NON_VIDE",
                f"Cette catégorie contient {nombre} contenu(s) : supprimez-les ou déplacez-les d'abord.",
                details={"nombre_contenus": nombre},
            )
        try:
            instance.delete()
        except ProtectedError:  # un contenu publié entre-temps
            raise RegleMetierError(
                "CATEGORIE_NON_VIDE", "Cette catégorie contient des contenus."
            )


class ContenuFiltre(filters.FilterSet):
    """?categorie=<uuid> et ?recherche=mot (la recherche ignore casse et accents)."""

    categorie = filters.UUIDFilter(field_name="categorie")
    recherche = filters.CharFilter(method="rechercher")

    class Meta:
        model = ContenuEducatif
        fields = []

    def rechercher(self, queryset, name, valeur):
        return ContenuSearchService.rechercher(queryset, valeur)


class ContenuEducatifViewSet(viewsets.ModelViewSet):
    """Lecture pour toute utilisatrice connectée ; publication et édition : super admin."""

    permission_classes = [LectureTousEcritureSuperAdmin]
    queryset = ContenuEducatif.objects.select_related("categorie")
    filterset_class = ContenuFiltre
    ordering_fields = ["date_publication"]
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def get_serializer_class(self):
        return ContenuListeSerializer if self.action == "list" else ContenuDetailSerializer
