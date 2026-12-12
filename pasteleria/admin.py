from django.contrib import admin
from django.utils.html import format_html

from .models import linea, producto, encargo


# Register your models here.
@admin.register(linea)
class LineaAdmin(admin.ModelAdmin):
    list_display = ('nombre',)
    search_fields = ('nombre',)


class DisponibilidadFilter(admin.SimpleListFilter):
    title = 'Disponibilidad'
    parameter_name = 'disponibilidad'

    def lookups(self, request, model_admin):
        return (
            ('disponible', 'Disponible'),
            ('agotado', 'Agotado por hoy'),
        )

    def queryset(self, request, queryset):
        if self.value() == 'disponible':
            return queryset.filter(stock__gt=0)
        if self.value() == 'agotado':
            return queryset.filter(stock__lte=0)
        return queryset


@admin.register(producto)
class ProductoAdmin(admin.ModelAdmin):
    list_display = (
        'nombre',
        'linea',
        'descripcion',
        'precio_formateado',
        'stock',
        'apto_celiacos',
        'disponibilidad',
        'porcion',
        'imagen_preview',
        'visible_en_catalogo',

    )
    list_filter = (DisponibilidadFilter, 'linea', 'apto_celiacos')
    search_fields = ('nombre',)
    readonly_fields = ('imagen_preview',)
    fields = (
        'nombre',
        'linea',
        'descripcion',
        'precio',
        'stock',
        'porcion',
        'apto_celiacos',
        'imagen',
        'imagen_preview',
        'visible_en_catalogo',
    )

    @admin.display(description='Vista previa')
    def imagen_preview(self, obj):
        if obj is None:
            return 'Guarda el producto para ver la vista previa.'
        if not obj.imagen:
            return 'Sin imagen'
        return format_html(
            '<img src="{}" alt="{}" style="max-width: 180px; max-height: 120px; object-fit: contain;">',
            obj.imagen.url,
            obj.nombre,
        )

    @admin.display(description='Precio', ordering='precio')
    def precio_formateado(self, obj):
        return f'CLP ${obj.precio:,.0f}'.replace(',', '.')

    @admin.display(description='Disponibilidad', ordering='stock')
    def disponibilidad(self, obj):
        if obj.stock <= 0:
            return 'Agotado por hoy'
        return 'Disponible'


@admin.register(encargo)
class EncargoAdmin(admin.ModelAdmin):
    list_display = (
        'usuario',
        'nombre',
        'correo',
        'telefono',
        'producto',
        'cantidad',
        'total_formateado',
        'fecha_retiro',
    )
    search_fields = (
        'usuario__username',
        'usuario__first_name',
        'nombre',
        'correo',
        'telefono',
        'producto__nombre',
    )

    @admin.display(description='Total')
    def total_formateado(self, obj):
        return f'CLP ${obj.total:,.0f}'.replace(',', '.')
