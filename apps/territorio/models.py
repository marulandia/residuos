"""Jerarquía territorial: Region → Comuna → Localidad."""
from django.db import models


class Region(models.Model):
    codigo = models.CharField(max_length=5, unique=True)
    nombre = models.CharField(max_length=120)

    def __str__(self):
        return self.nombre


class Comuna(models.Model):
    nombre = models.CharField(max_length=120)
    region = models.ForeignKey(Region, on_delete=models.PROTECT, related_name="comunas")
    provincia = models.CharField(max_length=120, blank=True)
    observacion_territorial = models.TextField(blank=True)

    class Meta:
        unique_together = ("nombre", "region")
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre


class Localidad(models.Model):
    nombre = models.CharField(max_length=150)
    comuna = models.ForeignKey(Comuna, on_delete=models.PROTECT, related_name="localidades")

    class Meta:
        unique_together = ("nombre", "comuna")

    def __str__(self):
        return self.nombre
