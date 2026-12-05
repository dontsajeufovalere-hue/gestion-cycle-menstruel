from rest_framework import serializers

from .exceptions import RegleMetierError
from .validators import date_pas_dans_le_futur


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


class ObservationQuotidienneSerializer(serializers.ModelSerializer):
    """Règles communes aux observations « un élément du catalogue, un jour, une intensité »
    (symptômes, humeurs, manifestations SOPK).

    La sous-classe déclare : `champ_element` (« symptome », « humeur », « manifestation »),
    le champ catalogue en UUID, le champ propriétaire caché, `filtre_proprietaire()` et
    `Meta.fields`. En entrée l'élément est un UUID ; en sortie, il est détaillé `{id, nom}`.
    """

    champ_element = None

    class Meta:
        read_only_fields = ["id"]
        # L'unicité (propriétaire, élément, jour) est gérée à la main : un doublon à la
        # création met à jour l'intensité (200), il n'est pas une erreur.
        validators = []

    def filtre_proprietaire(self, instance):
        """Filtre ORM qui désigne les observations du même propriétaire que `instance`."""
        raise NotImplementedError

    def validate_date_observation(self, valeur):
        date_pas_dans_le_futur(valeur)
        return valeur

    def verifier_actif(self, element):
        # Un élément déjà utilisé peut rester référencé après sa désactivation
        deja_utilise = (
            self.instance is not None and getattr(self.instance, self.champ_element) == element
        )
        if not element.actif and not deja_utilise:
            raise RegleMetierError(
                "ELEMENT_CATALOGUE_INACTIF",
                f"« {element.nom} » n'est plus proposé : choisissez un autre élément.",
                self.champ_element,
            )
        return element

    def validate(self, attrs):
        if self.instance is not None:
            # Corriger l'élément ou le jour ne doit pas créer un doublon
            element = attrs.get(self.champ_element, getattr(self.instance, self.champ_element))
            jour = attrs.get("date_observation", self.instance.date_observation)
            doublon = (
                type(self.instance)
                .objects.filter(
                    **self.filtre_proprietaire(self.instance),
                    date_observation=jour,
                    **{self.champ_element: element},
                )
                .exclude(pk=self.instance.pk)
                .exists()
            )
            if doublon:
                raise serializers.ValidationError(
                    "Un enregistrement existe déjà pour cet élément ce jour-là."
                )
        return attrs

    def to_representation(self, instance):
        donnees = super().to_representation(instance)
        element = getattr(instance, self.champ_element)
        donnees[self.champ_element] = {"id": element.pk, "nom": element.nom}
        return donnees
