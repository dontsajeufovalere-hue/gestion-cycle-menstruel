from django.db import transaction
from rest_framework import serializers

from apps.menstruations.services import MenstruationService
from common.exceptions import RegleMetierError
from common.validators import (
    date_pas_dans_le_futur,
    duree_cycle_validators,
    duree_regles_validators,
)

from .models import Profil, Utilisateur


class ProfilSerializer(serializers.ModelSerializer):
    """GET/PATCH /profil/ : le profil de la personne connectée (module 2)."""

    email = serializers.EmailField(source="utilisateur.email", read_only=True)

    class Meta:
        model = Profil
        fields = [
            "id",
            "email",
            "nom",
            "prenom",
            "pseudonyme",
            "date_naissance",
            "langue",
            "duree_cycle_habituelle",
            "duree_regles_habituelle",
            "date_debut_dernieres_menstruations",
            "date_modification",
        ]
        read_only_fields = ["id", "date_modification"]

    def validate_date_naissance(self, valeur):
        date_pas_dans_le_futur(valeur)
        return valeur

    def validate(self, attrs):
        # Décision 13 : non modifiable après l'inscription (la 1re menstruation prend le relais)
        if (
            "date_debut_dernieres_menstruations" in attrs
            and attrs["date_debut_dernieres_menstruations"]
            != self.instance.date_debut_dernieres_menstruations
        ):
            raise serializers.ValidationError(
                {
                    "date_debut_dernieres_menstruations": "Non modifiable après l'inscription : "
                    "corrigez la première menstruation à la place."
                }
            )
        return attrs

    @transaction.atomic
    def update(self, instance, validated_data):
        ancienne_duree = instance.duree_cycle_habituelle
        profil = super().update(instance, validated_data)
        if profil.duree_cycle_habituelle != ancienne_duree:
            # La durée du profil sert à dateFin de la plus récente et aux prédictions
            MenstruationService.recalculer(profil.utilisateur)
        return profil


class InscriptionSerializer(serializers.Serializer):
    """POST /auth/inscription/ : tout est facultatif sauf email et mot de passe."""

    email = serializers.EmailField()
    mot_de_passe = serializers.CharField(
        min_length=8, trim_whitespace=False, write_only=True, style={"input_type": "password"}
    )
    nom = serializers.CharField(max_length=100, required=False, allow_blank=True)
    prenom = serializers.CharField(max_length=100, required=False, allow_blank=True)
    pseudonyme = serializers.CharField(max_length=100, required=False, allow_blank=True)
    date_naissance = serializers.DateField(
        required=False, allow_null=True, validators=[date_pas_dans_le_futur]
    )
    langue = serializers.CharField(max_length=10, default="fr")
    duree_cycle_habituelle = serializers.IntegerField(
        required=False, allow_null=True, validators=duree_cycle_validators
    )
    duree_regles_habituelle = serializers.IntegerField(
        required=False, allow_null=True, validators=duree_regles_validators
    )
    date_debut_dernieres_menstruations = serializers.DateField(
        required=False, allow_null=True, validators=[date_pas_dans_le_futur]
    )

    def validate_email(self, valeur):
        valeur = valeur.strip().lower()
        if Utilisateur.objects.filter(email__iexact=valeur).exists():
            raise RegleMetierError(
                "EMAIL_DEJA_UTILISE", "Un compte existe déjà avec cet email.", "email"
            )
        return valeur

    def validate(self, attrs):
        # Une menstruation ne peut pas exister sans durée (section 6.1, décision 13)
        if attrs.get("date_debut_dernieres_menstruations") and not attrs.get(
            "duree_regles_habituelle"
        ):
            raise serializers.ValidationError(
                {
                    "duree_regles_habituelle": "Obligatoire quand la date des dernières "
                    "règles est renseignée."
                }
            )
        return attrs


class ConnexionSerializer(serializers.Serializer):
    email = serializers.CharField()
    mot_de_passe = serializers.CharField(trim_whitespace=False)


class JetonRafraichissementSerializer(serializers.Serializer):
    rafraichissement = serializers.CharField()


class EmailSerializer(serializers.Serializer):
    email = serializers.EmailField()


class ReinitialisationSerializer(serializers.Serializer):
    code = serializers.CharField()
    nouveau_mot_de_passe = serializers.CharField(min_length=8, trim_whitespace=False)


class ChangementMotDePasseSerializer(serializers.Serializer):
    ancien_mot_de_passe = serializers.CharField(trim_whitespace=False)
    nouveau_mot_de_passe = serializers.CharField(min_length=8, trim_whitespace=False)


class SuppressionCompteSerializer(serializers.Serializer):
    mot_de_passe = serializers.CharField(trim_whitespace=False)
