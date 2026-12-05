from django.db import IntegrityError, transaction
from rest_framework import mixins, viewsets
from rest_framework.response import Response

from .permissions import LectureTousEcritureSuperAdmin, est_super_admin


class ProprietaireMixin:
    """Une utilisatrice ne voit et ne modifie que ses propres données.

    Le queryset est filtré : la donnée d'une autre utilisatrice répond 404, comme si
    elle n'existait pas (spécification, « Accès »). `champ_proprietaire` est le chemin
    vers l'utilisateur (ex. « menstruation__utilisateur » pour un flux).
    À placer AVANT la classe de viewset dans les bases.
    """

    champ_proprietaire = "utilisateur"

    def get_queryset(self):
        return super().get_queryset().filter(**{self.champ_proprietaire: self.request.user})


class CatalogueMixin:
    """Catalogues, catégories, contenus : lecture pour toutes, écriture super admin.

    Les non-super-admins ne reçoivent que les éléments actifs.
    """

    permission_classes = [LectureTousEcritureSuperAdmin]

    def get_queryset(self):
        queryset = super().get_queryset()
        if est_super_admin(self.request.user):
            return queryset
        return queryset.filter(actif=True)


class CatalogueViewSet(
    CatalogueMixin,
    mixins.ListModelMixin,
    mixins.CreateModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    """Catalogue prédéfini : GET (liste), POST et PATCH réservés aux super admins.

    Pas de DELETE (spécification) : un élément retiré passe à `actif = false`, ce qui
    conserve les anciens enregistrements qui y font référence.
    """

    http_method_names = ["get", "post", "patch", "head", "options"]
    filterset_fields = ["actif"]


class UnEnregistrementParJourMixin:
    """Un seul enregistrement par jour et par élément : le renvoyer met à jour l'intensité.

    POST répond 201 à la création et 200 quand l'enregistrement du jour existait déjà.
    La sous-classe fixe `champ_element` (« symptome », « humeur », « manifestation »).
    À placer AVANT ProprietaireMixin : l'unicité se vérifie dans le queryset du propriétaire.
    """

    champ_element = None
    # Champs mis à jour quand l'enregistrement du jour existe déjà (s'ils sont envoyés)
    champs_mis_a_jour = ["intensite"]

    def get_queryset(self):
        return super().get_queryset().select_related(self.champ_element)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        donnees = serializer.validated_data
        recherche = {
            self.champ_element: donnees[self.champ_element],
            "date_observation": donnees["date_observation"],
        }
        existant = self.get_queryset().filter(**recherche).first()
        if existant is None:
            try:
                with transaction.atomic():
                    serializer.save()
                return Response(serializer.data, status=201)
            except IntegrityError:
                # Deux envois simultanés : l'autre a gagné, on met à jour son enregistrement
                existant = self.get_queryset().filter(**recherche).first()
        modifies = [champ for champ in self.champs_mis_a_jour if champ in donnees]
        for champ in modifies:
            setattr(existant, champ, donnees[champ])
        existant.save(update_fields=modifies)
        return Response(self.get_serializer(existant).data, status=200)
