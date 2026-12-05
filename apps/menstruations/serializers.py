from rest_framework import serializers

from common.serializers import utilisateur_courant

from .models import CyclePrediction, Flux, Menstruation
from .services import CyclePredictionService, MenstruationService


class MenstruationSerializer(serializers.ModelSerializer):
    """Aucune règle ici : création, modification et recalculs passent par MenstruationService."""

    utilisateur = utilisateur_courant()  # le compte connecté, jamais lu dans le corps

    class Meta:
        model = Menstruation
        fields = "__all__"
        # fin_regles et date_fin sont calculées : jamais saisies
        read_only_fields = ["fin_regles", "date_fin", "date_creation", "date_modification"]

    def validate_utilisateur(self, value):
        if self.instance is not None and value != self.instance.utilisateur:
            raise serializers.ValidationError(
                "L'utilisatrice d'une menstruation ne peut pas être modifiée."
            )
        return value

    def create(self, validated_data):
        return MenstruationService.creer(
            validated_data["utilisateur"],
            validated_data["date_debut"],
            validated_data["duree_regles"],
        )

    def update(self, instance, validated_data):
        return MenstruationService.modifier(
            instance,
            date_debut=validated_data.get("date_debut"),
            duree_regles=validated_data.get("duree_regles"),
        )


class FluxSerializer(serializers.ModelSerializer):
    """Un flux est toujours rattaché à une menstruation : elle vient de l'URL
    (`/menstruations/{id}/flux/`) ou du flux lui-même (`/flux/{id}/`), jamais du corps."""

    class Meta:
        model = Flux
        fields = ["id", "date_observation", "abondance", "date_creation"]
        read_only_fields = ["id", "date_creation"]
        # L'unicité (menstruation, jour) est vérifiée par le service : 409 FLUX_EN_DOUBLE
        validators = []

    def validate(self, attrs):
        if self.instance is not None:
            menstruation = self.instance.menstruation
            jour = attrs.get("date_observation", self.instance.date_observation)
        else:
            menstruation = self.context["menstruation"]
            jour = attrs["date_observation"]
        MenstruationService.valider_date_flux(menstruation, jour, self.instance)
        return attrs


class MenstruationDetailSerializer(MenstruationSerializer):
    """Détail d'une menstruation : ses champs plus le flux journalier trié par date."""

    flux = FluxSerializer(many=True, read_only=True)

    class Meta(MenstruationSerializer.Meta):
        pass


class MenstruationPrecedenteSerializer(serializers.ModelSerializer):
    """La menstruation précédente, dont la dateFin vient d'être recalculée."""

    class Meta:
        model = Menstruation
        fields = ["id", "date_debut", "date_fin"]


class CyclePredictionSerializer(serializers.ModelSerializer):
    class Meta:
        model = CyclePrediction
        fields = "__all__"


class PredictionCouranteSerializer(serializers.ModelSerializer):
    """Forme de la spécification (module 5) : predictionPossible, type, enRetardDeJours."""

    prediction_possible = serializers.SerializerMethodField()
    type = serializers.SerializerMethodField()
    en_retard_de_jours = serializers.SerializerMethodField()

    class Meta:
        model = CyclePrediction
        fields = [
            "prediction_possible",
            "type",
            "date_debut_estimee",
            "date_fin_estimee",
            "fin_regles_estimee",
            "duree_regles_estimee",
            "date_calcul",
            "message_explicatif",
            "en_retard_de_jours",
        ]

    def get_prediction_possible(self, obj):
        return True

    def get_type(self, obj):
        return "COMPLETE" if obj.date_debut_estimee else "PARTIELLE"

    def get_en_retard_de_jours(self, obj):
        return CyclePredictionService.retard_jours(obj)


def representer_prediction(prediction):
    """Bloc « prediction » des réponses : les trois cas de la spécification (200 dans tous)."""
    if prediction is None:
        return {
            "prediction_possible": False,
            "message": "Indiquez la date de début de vos dernières règles "
            "pour obtenir une première estimation.",
        }
    return PredictionCouranteSerializer(prediction).data
