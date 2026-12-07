from rest_framework.routers import SimpleRouter

from .views import (
    EnregistrementHumeurViewSet,
    EnregistrementSymptomeViewSet,
    HumeurViewSet,
    SymptomeViewSet,
)

router = SimpleRouter()
router.register("symptomes", SymptomeViewSet)
router.register("humeurs", HumeurViewSet)
router.register("enregistrements-symptomes", EnregistrementSymptomeViewSet)
router.register("enregistrements-humeurs", EnregistrementHumeurViewSet)

urlpatterns = router.urls
