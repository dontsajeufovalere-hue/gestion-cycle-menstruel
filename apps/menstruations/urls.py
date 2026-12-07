from rest_framework.routers import SimpleRouter

from .views import CyclePredictionViewSet, FluxViewSet, MenstruationViewSet

router = SimpleRouter()
router.register("menstruations", MenstruationViewSet)
router.register("flux", FluxViewSet)
router.register("predictions", CyclePredictionViewSet)

urlpatterns = router.urls
