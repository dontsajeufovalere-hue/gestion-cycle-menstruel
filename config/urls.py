from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/", include("apps.comptes.urls")),
    path("api/v1/", include("apps.menstruations.urls")),
    path("api/v1/", include("apps.suivi_quotidien.urls")),
    path("api/v1/", include("apps.sopk.urls")),
    path("api/v1/", include("apps.assistant.urls")),
    path("api/v1/", include("apps.education.urls")),
    path("api/v1/", include("apps.statistiques.urls")),
]

# Erreurs hors DRF : JSON sous /api/, pages Django ailleurs
handler404 = "common.exceptions.erreur_404"
handler500 = "common.exceptions.erreur_500"
