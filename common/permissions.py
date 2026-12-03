from rest_framework.permissions import SAFE_METHODS, BasePermission

ROLE_SUPER_ADMIN = "SUPER_ADMIN"


def est_super_admin(user):
    return bool(user and user.is_authenticated and user.role == ROLE_SUPER_ADMIN)


class LectureTousEcritureSuperAdmin(BasePermission):
    """« Connectée (lecture) » de la spécification : lecture pour toute utilisatrice
    connectée, écriture réservée aux SUPER_ADMIN (403 ACCES_REFUSE sinon, 401 sans jeton)."""

    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
        return request.method in SAFE_METHODS or est_super_admin(request.user)
