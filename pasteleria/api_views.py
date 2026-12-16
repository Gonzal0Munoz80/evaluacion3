from django.db import transaction
from django.db.models import QuerySet
from rest_framework import mixins, serializers, status, viewsets
from rest_framework.permissions import AllowAny
from rest_framework.permissions import IsAdminUser, IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.authentication import JWTAuthentication

from .models import encargo, linea, producto
from .serializers import (
    EncargoCreateSerializer,
    EncargoSerializer,
    LineaSerializer,
    ProductoActualizacionSerializer,
    ProductoSerializer,
)
from .services import descontar_stock


class LineaViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = linea.objects.all().order_by('nombre')
    serializer_class = LineaSerializer
    permission_classes = (AllowAny,)


class ProductoViewSet(mixins.UpdateModelMixin, viewsets.ReadOnlyModelViewSet):
    serializer_class = ProductoSerializer
    authentication_classes = (JWTAuthentication,)
    http_method_names = ('get', 'patch', 'head', 'options')

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            permission_classes = (AllowAny,)
        elif self.action == 'partial_update':
            permission_classes = (IsAdminUser,)
        else:
            permission_classes = (AllowAny,)
        return [permission() for permission in permission_classes]

    def get_serializer_class(self):
        if self.action == 'partial_update':
            return ProductoActualizacionSerializer
        return ProductoSerializer

    def get_queryset(self):
        usuario = self.request.user
        es_staff_autenticado = usuario.is_authenticated and usuario.is_staff
        productos = producto.objects.select_related('linea')
        if self.action != 'partial_update' and not es_staff_autenticado:
            productos = productos.filter(
                visible_en_catalogo=True,
                stock__gt=0,
            )

        linea_id = self.request.query_params.get('linea', '').strip()
        if linea_id:
            if not linea_id.isdigit():
                return productos.none()
            productos = productos.filter(linea_id=int(linea_id))

        buscar = self.request.query_params.get('buscar', '').strip()
        if buscar:
            productos = productos.filter(nombre__icontains=buscar)

        return productos.order_by('linea__nombre', 'nombre')


class EncargoViewSet(
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    queryset = encargo.objects.select_related('producto')
    serializer_class = EncargoSerializer
    authentication_classes = (JWTAuthentication,)
    permission_classes = (IsAuthenticated,)
    http_method_names = ('get', 'post', 'head', 'options')

    def get_queryset(self) -> QuerySet:
        return (
            super()
            .get_queryset()
            .filter(usuario=self.request.user)
            .order_by('-creado', '-pk')
        )

    def get_serializer_class(self):
        if self.action == 'create':
            return EncargoCreateSerializer
        return EncargoSerializer

    def create(self, request, *_args, **_kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        datos = serializer.validated_data
        producto_actual = datos['producto']
        cantidad = datos['cantidad']

        with transaction.atomic():
            if not descontar_stock(producto_actual.pk, cantidad):
                try:
                    producto_actual.refresh_from_db(
                        fields=('stock', 'visible_en_catalogo')
                    )
                except producto.DoesNotExist:
                    raise serializers.ValidationError(
                        {'producto': 'El producto no está disponible.'}
                    )
                if not producto_actual.visible_en_catalogo:
                    raise serializers.ValidationError(
                        {'producto': 'El producto no está disponible.'}
                    )
                raise serializers.ValidationError(
                    {
                        'cantidad': (
                            f'Solo hay {producto_actual.stock} '
                            'unidades disponibles.'
                        )
                    }
                )

            producto_actual.refresh_from_db(fields=('precio',))
            nuevo_encargo = encargo.objects.create(
                usuario=request.user,
                nombre=(
                    request.user.get_full_name() or request.user.username
                ),
                correo=request.user.email,
                producto=producto_actual,
                cantidad=cantidad,
                fecha_retiro=datos['fecha_retiro'],
                precio_unitario=producto_actual.precio,
            )

        respuesta = EncargoSerializer(
            nuevo_encargo,
            context=self.get_serializer_context(),
        )
        return Response(respuesta.data, status=status.HTTP_201_CREATED)
