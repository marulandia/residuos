"""Filtros para resolver el visualisation_id de Flourish por clave de gráfica."""
from django import template

register = template.Library()


@register.filter
def dictget(d, key):
    """Devuelve d[key] tolerante a None / claves ausentes (para FLOURISH_VIZ)."""
    if not d or not key:
        return ""
    try:
        return d.get(key, "") or ""
    except AttributeError:
        return ""
