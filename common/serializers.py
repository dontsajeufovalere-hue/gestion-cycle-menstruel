from rest_framework import serializers


def utilisateur_courant():
    """Champ `utilisateur` rempli par le serveur avec le compte connecté.

    Jamais lu dans le corps de la requête ni renvoyé ; reste pris en compte par les
    validateurs d'unicité (ex. un symptôme par jour).
    """
    return serializers.HiddenField(default=serializers.CurrentUserDefault())


class RelationDuProprietaire(serializers.PrimaryKeyRelatedField):
    """Clé étrangère limitée aux objets de l'utilisatrice connectée.

    Un identifiant appartenant à une autre utilisatrice est refusé exactement comme un
    identifiant inexistant : on ne révèle pas l'existence de la donnée.
    """

    def __init__(self, champ_proprietaire="utilisateur", **kwargs):
        self.champ_proprietaire = champ_proprietaire
        super().__init__(**kwargs)

    def get_queryset(self):
        queryset = super().get_queryset()
        return queryset.filter(**{self.champ_proprietaire: self.context["request"].user})
