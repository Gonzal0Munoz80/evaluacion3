from django.db.models import F

from .models import producto


def descontar_stock(producto_id, cantidad):
    return producto.objects.filter(
        pk=producto_id,
        visible_en_catalogo=True,
        stock__gte=cantidad,
    ).update(stock=F('stock') - cantidad)
