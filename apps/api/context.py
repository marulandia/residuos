"""Context processor: expone la config de Flourish a todas las plantillas."""
from django.conf import settings


def flourish(request):
    return {"FLOURISH_VIZ": getattr(settings, "FLOURISH_VIZ", {})}
