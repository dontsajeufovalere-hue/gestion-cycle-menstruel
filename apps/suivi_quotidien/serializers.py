from rest_framework import serializers

from common.serializers import utilisateur_courant

from .models import EnregistrementHumeur, EnregistrementSymptome, Humeur, Symptome


class SymptomeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Symptome
        fields = "__all__"


class HumeurSerializer(serializers.ModelSerializer):
    class Meta:
        model = Humeur
        fields = "__all__"


class EnregistrementSymptomeSerializer(serializers.ModelSerializer):
    utilisateur = utilisateur_courant()

    class Meta:
        model = EnregistrementSymptome
        fields = "__all__"


class EnregistrementHumeurSerializer(serializers.ModelSerializer):
    utilisateur = utilisateur_courant()

    class Meta:
        model = EnregistrementHumeur
        fields = "__all__"
