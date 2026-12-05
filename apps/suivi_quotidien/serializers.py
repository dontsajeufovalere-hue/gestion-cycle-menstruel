from rest_framework import serializers

from common.serializers import ObservationQuotidienneSerializer, utilisateur_courant

from .models import EnregistrementHumeur, EnregistrementSymptome, Humeur, Symptome


class SymptomeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Symptome
        fields = ["id", "nom", "description", "actif"]


class HumeurSerializer(serializers.ModelSerializer):
    class Meta:
        model = Humeur
        fields = ["id", "nom", "actif"]


class EnregistrementBaseSerializer(ObservationQuotidienneSerializer):
    utilisateur = utilisateur_courant()  # le compte connecté, jamais lu dans le corps

    def filtre_proprietaire(self, instance):
        return {"utilisateur": instance.utilisateur}

    class Meta(ObservationQuotidienneSerializer.Meta):
        read_only_fields = ["id", "date_creation"]


class EnregistrementSymptomeSerializer(EnregistrementBaseSerializer):
    champ_element = "symptome"
    symptome = serializers.PrimaryKeyRelatedField(queryset=Symptome.objects.all())

    class Meta(EnregistrementBaseSerializer.Meta):
        model = EnregistrementSymptome
        fields = ["id", "utilisateur", "symptome", "date_observation", "intensite", "date_creation"]

    def validate_symptome(self, valeur):
        return self.verifier_actif(valeur)


class EnregistrementHumeurSerializer(EnregistrementBaseSerializer):
    champ_element = "humeur"
    humeur = serializers.PrimaryKeyRelatedField(queryset=Humeur.objects.all())

    class Meta(EnregistrementBaseSerializer.Meta):
        model = EnregistrementHumeur
        fields = ["id", "utilisateur", "humeur", "date_observation", "intensite", "date_creation"]

    def validate_humeur(self, valeur):
        return self.verifier_actif(valeur)
