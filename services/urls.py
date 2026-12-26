from rest_framework.routers import DefaultRouter

from services import views

router = DefaultRouter()
router.register("services", views.ServiceViewSet, basename="service")

urlpatterns = router.urls
