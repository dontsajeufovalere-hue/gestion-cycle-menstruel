from rest_framework import serializers

from common.serializers import ObservationQuotidienneSerializer

from .acces import verifier_suivi_actif
from .models import ManifestationSOPK, SuiviManifestationSOPK, SuiviSOPK


class SuiviSOPKSerializer(serializers.ModelSerializer):
    """Lecture seule : le suivi se crée par POST /sopk/ (sans corps) et se modifie par
    PATCH /sopk/ (voir ModifierSuiviSOPKSerializer)."""

    class Meta:
        model = SuiviSOPK
        fields = ["id", "date_declaration", "actif"]
        read_only_fields = fields


class ModifierSuiviSOPKSerializer(serializers.Serializer):
    """PATCH /sopk/ : `actif` est obligatoire (pause ou reprise du suivi)."""

    actif = serializers.BooleanField()


class ManifestationSOPKSerializer(serializers.ModelSerializer):
    class Meta:
        model = ManifestationSOPK
        fields = ["id", "nom", "description", "actif"]


class SuiviActifCourant:
    """Valeur par défaut de `suivi` : le suivi SOPK de la personne connectée."""

    requires_context = True

    def __call__(self, serializer_field):
        utilisateur = serializer_field.context["request"].user
        return verifier_suivi_actif(utilisateur)


class SuiviManifestationSOPKSerializer(ObservationQuotidienneSerializer):
    champ_element = "manifestation"
    # Le suivi de la personne connectée, jamais lu dans le corps
    suivi = serializers.HiddenField(default=SuiviActifCourant())
    manifestation = serializers.PrimaryKeyRelatedField(queryset=ManifestationSOPK.objects.all())

    class Meta(ObservationQuotidienneSerializer.Meta):
        model = SuiviManifestationSOPK
        fields = [
            "id",
            "suivi",
            "manifestation",
            "date_observation",
            "intensite",
            "zones_concernees",
        ]

    def filtre_proprietaire(self, instance):
        return {"suivi": instance.suivi}

    def validate_manifestation(self, valeur):
        return self.verifier_actif(valeur)
