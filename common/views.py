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
