from rest_framework.routers import SimpleRouter

from .views import CategorieViewSet, ContenuEducatifViewSet

router = SimpleRouter()
router.register("categories", CategorieViewSet)
router.register("contenus-educatifs", ContenuEducatifViewSet)

urlpatterns = router.urls
