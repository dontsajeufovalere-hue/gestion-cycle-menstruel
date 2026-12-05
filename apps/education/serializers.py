from rest_framework import serializers

from .models import Categorie, ContenuEducatif


class CategorieSerializer(serializers.ModelSerializer):
    class Meta:
        model = Categorie
        fields = ["id", "nom"]


class ContenuDetailSerializer(serializers.ModelSerializer):
    """Contenu complet. En entrée la catégorie est un UUID ; en sortie `{id, nom}`."""

    categorie = serializers.PrimaryKeyRelatedField(queryset=Categorie.objects.all())

    class Meta:
        model = ContenuEducatif
        fields = [
            "id",
            "titre",
            "sous_titre",
            "contenu",
            "mots_cles",
            "auteur",
            "categorie",
            "date_publication",
            "date_modification",
        ]
        # Remplies par le serveur : à la publication et à chaque modification
        read_only_fields = ["date_publication", "date_modification"]

    def to_representation(self, instance):
        donnees = super().to_representation(instance)
        donnees["categorie"] = {"id": instance.categorie_id, "nom": instance.categorie.nom}
        return donnees


class ContenuListeSerializer(ContenuDetailSerializer):
    """La liste n'envoie ni le texte complet ni la date de modification : elle reste légère."""

    class Meta(ContenuDetailSerializer.Meta):
        fields = [
            "id",
            "titre",
            "sous_titre",
            "mots_cles",
            "auteur",
            "categorie",
            "date_publication",
        ]
