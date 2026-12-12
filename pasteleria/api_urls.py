from rest_framework.routers import DefaultRouter

from .api_views import LineaViewSet, ProductoViewSet

router = DefaultRouter()
router.register('lineas', LineaViewSet, basename='linea')
router.register('productos', ProductoViewSet, basename='producto')

urlpatterns = router.urls
