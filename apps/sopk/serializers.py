from rest_framework import serializers

from common.exceptions import RegleMetierError
from common.serializers import utilisateur_courant

from .models import ManifestationSOPK, SuiviManifestationSOPK, SuiviSOPK


class SuiviSOPKSerializer(serializers.ModelSerializer):
    utilisateur = utilisateur_courant()

    class Meta:
        model = SuiviSOPK
        fields = "__all__"
        read_only_fields = ["date_declaration"]

    def validate(self, attrs):
        if self.instance is None:
            utilisateur = self.context["request"].user
            if SuiviSOPK.objects.filter(utilisateur=utilisateur).exists():
                raise RegleMetierError("SOPK_DEJA_DECLARE", "Le suivi SOPK est déjà déclaré.")
        return attrs


class ManifestationSOPKSerializer(serializers.ModelSerializer):
    class Meta:
        model = ManifestationSOPK
        fields = "__all__"


class SuiviActifCourant:
    """Valeur par défaut de `suivi` : le suivi SOPK de la personne connectée."""

    requires_context = True

    def __call__(self, serializer_field):
        utilisateur = serializer_field.context["request"].user
        suivi = SuiviSOPK.objects.filter(utilisateur=utilisateur).first()
        if suivi is None or not suivi.actif:
            raise RegleMetierError(
                "SOPK_NON_ACTIVE", "Le suivi SOPK n'est pas déclaré ou est en pause."
            )
        return suivi


class SuiviManifestationSOPKSerializer(serializers.ModelSerializer):
    suivi = serializers.HiddenField(default=SuiviActifCourant())

    class Meta:
        model = SuiviManifestationSOPK
        fields = "__all__"
