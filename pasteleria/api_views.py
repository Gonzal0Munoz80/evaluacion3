from rest_framework.permissions import AllowAny
from rest_framework.viewsets import ReadOnlyModelViewSet

from .models import linea, producto
from .serializers import LineaSerializer, ProductoSerializer


class LineaViewSet(ReadOnlyModelViewSet):
    queryset = linea.objects.all().order_by('nombre')
    serializer_class = LineaSerializer
    permission_classes = (AllowAny,)


class ProductoViewSet(ReadOnlyModelViewSet):
    serializer_class = ProductoSerializer
    permission_classes = (AllowAny,)

    def get_queryset(self):
        productos = producto.objects.filter(
            visible_en_catalogo=True,
            stock__gt=0,
        ).select_related('linea')

        linea_id = self.request.query_params.get('linea', '').strip()
        if linea_id:
            if not linea_id.isdigit():
                return productos.none()
            productos = productos.filter(linea_id=int(linea_id))

        buscar = self.request.query_params.get('buscar', '').strip()
        if buscar:
            productos = productos.filter(nombre__icontains=buscar)

        return productos.order_by('linea__nombre', 'nombre')
