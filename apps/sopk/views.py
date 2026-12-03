from rest_framework import viewsets

from common.exceptions import RegleMetierError
from common.views import CatalogueMixin, ProprietaireMixin

from .models import ManifestationSOPK, SuiviManifestationSOPK, SuiviSOPK
from .serializers import (
    ManifestationSOPKSerializer,
    SuiviManifestationSOPKSerializer,
    SuiviSOPKSerializer,
)


class SuiviSOPKViewSet(ProprietaireMixin, viewsets.ModelViewSet):
    queryset = SuiviSOPK.objects.all()
    serializer_class = SuiviSOPKSerializer
    filterset_fields = ["actif"]


class ManifestationSOPKViewSet(CatalogueMixin, viewsets.ModelViewSet):
    queryset = ManifestationSOPK.objects.all()
    serializer_class = ManifestationSOPKSerializer
    filterset_fields = ["actif"]
    search_fields = ["nom", "description"]


class SuiviManifestationSOPKViewSet(ProprietaireMixin, viewsets.ModelViewSet):
    champ_proprietaire = "suivi__utilisateur"
    queryset = SuiviManifestationSOPK.objects.all()
    serializer_class = SuiviManifestationSOPKSerializer
    filterset_fields = ["manifestation", "date_observation"]
    ordering_fields = ["date_observation", "intensite"]

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)  # authentification et permissions d'abord
        suivi = SuiviSOPK.objects.filter(utilisateur=request.user).first()
        if suivi is None or not suivi.actif:
            raise RegleMetierError(
                "SOPK_NON_ACTIVE", "Le suivi SOPK n'est pas déclaré ou est en pause."
            )
