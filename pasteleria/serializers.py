from django.utils import timezone
from rest_framework import serializers

from .models import encargo, linea, producto


class LineaSerializer(serializers.ModelSerializer):
    class Meta:
        model = linea
        fields = ('id', 'nombre')


class ProductoSerializer(serializers.ModelSerializer):
    linea = serializers.CharField(source='linea.nombre', read_only=True)
    agotado = serializers.SerializerMethodField()
    imagen = serializers.ImageField(read_only=True)

    class Meta:
        model = producto
        fields = (
            'id',
            'nombre',
            'linea',
            'descripcion',
            'precio',
            'stock',
            'agotado',
            'imagen',
        )

    def get_agotado(self, obj):
        return obj.stock <= 0


class ProductoActualizacionSerializer(serializers.ModelSerializer):
    precio = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=0,
        required=False,
    )
    stock = serializers.IntegerField(min_value=0, required=False)

    class Meta:
        model = producto
        fields = ('precio', 'stock', 'visible_en_catalogo')


class EncargoSerializer(serializers.ModelSerializer):
    producto = serializers.CharField(source='producto.nombre', read_only=True)
    total = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        read_only=True,
    )

    class Meta:
        model = encargo
        fields = (
            'id',
            'codigo',
            'producto',
            'nombre',
            'correo',
            'cantidad',
            'fecha_retiro',
            'precio_unitario',
            'total',
            'creado',
        )


class EncargoCreateSerializer(serializers.Serializer):
    producto = serializers.PrimaryKeyRelatedField(
        queryset=producto.objects.filter(
            visible_en_catalogo=True,
            stock__gt=0,
        ),
        error_messages={
            'does_not_exist': 'El producto no está disponible.',
        },
    )
    cantidad = serializers.IntegerField(
        min_value=1,
        max_value=3,
        error_messages={
            'min_value': 'La cantidad debe ser al menos 1 unidad.',
            'max_value': 'La cantidad máxima por encargo es 3 unidades.',
        },
    )
    fecha_retiro = serializers.DateField()

    def validate_fecha_retiro(self, value):
        if value < timezone.localdate():
            raise serializers.ValidationError(
                'La fecha de retiro no puede ser anterior a hoy.'
            )
        return value

    def validate(self, attrs):
        producto_actual = attrs['producto']
        cantidad = attrs['cantidad']
        if cantidad > producto_actual.stock:
            raise serializers.ValidationError(
                {
                    'cantidad': (
                        f'Solo hay {producto_actual.stock} '
                        'unidades disponibles.'
                    )
                }
            )
        return attrs
