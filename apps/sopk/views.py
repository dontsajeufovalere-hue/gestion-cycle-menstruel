from django.db import IntegrityError, transaction
from django_filters import rest_framework as filters
from rest_framework import viewsets
from rest_framework.exceptions import NotFound
from rest_framework.response import Response
from rest_framework.views import APIView

from common.exceptions import RegleMetierError
from common.filters import FiltreIntervalleDates
from common.views import CatalogueViewSet, ProprietaireMixin, UnEnregistrementParJourMixin

from .acces import verifier_suivi_actif
from .models import ManifestationSOPK, SuiviManifestationSOPK, SuiviSOPK
from .serializers import (
    ManifestationSOPKSerializer,
    ModifierSuiviSOPKSerializer,
    SuiviManifestationSOPKSerializer,
    SuiviSOPKSerializer,
)


class SuiviSOPKView(APIView):
    """/sopk/ : le suivi SOPK de la personne connectée (jamais d'identifiant dans l'URL).

    Il n'est jamais créé automatiquement : le POST vaut déclaration d'un diagnostic déjà
    posé par un professionnel de santé.
    """

    def _suivi(self, request):
        suivi = SuiviSOPK.objects.filter(utilisateur=request.user).first()
        if suivi is None:
            raise NotFound()  # 404 INTROUVABLE : jamais déclaré
        return suivi

    def get(self, request):
        return Response(SuiviSOPKSerializer(self._suivi(request)).data)

    def post(self, request):
        """Déclarer le diagnostic et activer le suivi : aucun corps attendu."""
        deja = RegleMetierError("SOPK_DEJA_DECLARE", "Le suivi SOPK est déjà déclaré.")
        if SuiviSOPK.objects.filter(utilisateur=request.user).exists():
            raise deja
        try:
            with transaction.atomic():
                suivi = SuiviSOPK.objects.create(utilisateur=request.user)
        except IntegrityError:  # deux déclarations simultanées
            raise deja
        return Response(SuiviSOPKSerializer(suivi).data, status=201)

    def patch(self, request):
        """Mettre en pause (`actif: false`) ou reprendre : l'historique est conservé."""
        suivi = self._suivi(request)
        serializer = ModifierSuiviSOPKSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        suivi.actif = serializer.validated_data["actif"]
        suivi.save(update_fields=["actif"])
        return Response(SuiviSOPKSerializer(suivi).data)

    def delete(self, request):
        """Supprimer le suivi ET toutes ses observations (activation par erreur, par exemple)."""
        self._suivi(request).delete()
        return Response(status=204)


class ManifestationSOPKViewSet(CatalogueViewSet):
    queryset = ManifestationSOPK.objects.all()
    serializer_class = ManifestationSOPKSerializer
    search_fields = ["nom", "description"]


class ObservationFiltre(FiltreIntervalleDates):
    manifestation = filters.UUIDFilter(field_name="manifestation")

    class Meta:
        model = SuiviManifestationSOPK
        fields = []


class SuiviManifestationSOPKViewSet(
    UnEnregistrementParJourMixin, ProprietaireMixin, viewsets.ModelViewSet
):
    """/sopk/observations/ : exige un suivi actif (sinon 403 SOPK_NON_ACTIVE)."""

    champ_element = "manifestation"
    champs_mis_a_jour = ["intensite", "zones_concernees"]
    champ_proprietaire = "suivi__utilisateur"
    queryset = SuiviManifestationSOPK.objects.all()
    serializer_class = SuiviManifestationSOPKSerializer
    filterset_class = ObservationFiltre
    ordering_fields = ["date_observation", "intensite"]
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)  # authentification et permissions d'abord
        verifier_suivi_actif(request.user)
