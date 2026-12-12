from rest_framework import serializers

from .models import linea, producto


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
