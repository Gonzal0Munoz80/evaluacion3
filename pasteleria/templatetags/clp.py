from django import template

register = template.Library()


@register.filter
def clp(value):
    return format(value, ',.0f').replace(',', '.')
