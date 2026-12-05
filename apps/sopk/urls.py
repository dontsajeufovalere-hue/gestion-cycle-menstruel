from django.urls import path
from rest_framework.routers import SimpleRouter

from .views import ManifestationSOPKViewSet, SuiviManifestationSOPKViewSet, SuiviSOPKView

router = SimpleRouter()
router.register("sopk/observations", SuiviManifestationSOPKViewSet)
router.register("catalogues/manifestations-sopk", ManifestationSOPKViewSet)

urlpatterns = [path("sopk/", SuiviSOPKView.as_view()), *router.urls]
