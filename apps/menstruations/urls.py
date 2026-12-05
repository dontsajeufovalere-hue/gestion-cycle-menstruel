from django.urls import path
from rest_framework.routers import SimpleRouter

from .views import CalendrierView, CyclePredictionViewSet, FluxViewSet, MenstruationViewSet

router = SimpleRouter()
router.register("menstruations", MenstruationViewSet)
router.register("flux", FluxViewSet)
router.register("predictions", CyclePredictionViewSet)

urlpatterns = [path("calendrier/", CalendrierView.as_view()), *router.urls]
