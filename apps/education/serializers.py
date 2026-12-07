from rest_framework import serializers

from .models import Categorie, ContenuEducatif


class CategorieSerializer(serializers.ModelSerializer):
    class Meta:
        model = Categorie
        fields = "__all__"


class ContenuEducatifSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContenuEducatif
        fields = "__all__"
