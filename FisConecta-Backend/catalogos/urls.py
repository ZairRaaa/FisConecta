from rest_framework.routers import DefaultRouter

from .views import AreaInteresViewSet, TecnologiaViewSet

router = DefaultRouter()
router.register("areas", AreaInteresViewSet, basename="area")
router.register("tecnologias", TecnologiaViewSet, basename="tecnologia")

urlpatterns = router.urls