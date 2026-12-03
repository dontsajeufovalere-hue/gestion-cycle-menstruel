from rest_framework.routers import SimpleRouter

from .views import ManifestationSOPKViewSet, SuiviManifestationSOPKViewSet, SuiviSOPKViewSet

router = SimpleRouter()
router.register("suivis-sopk", SuiviSOPKViewSet)
router.register("manifestations-sopk", ManifestationSOPKViewSet)
router.register("observations-sopk", SuiviManifestationSOPKViewSet)

urlpatterns = router.urls
