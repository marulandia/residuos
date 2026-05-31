"""Catálogo base: Rubro, Peligrosidad, TipoResiduo, ClasificacionResiduo, Campana."""
from django.db import models


class Rubro(models.Model):
    # 11 generadores + GESTORES; pendiente ENERGIA
    codigo = models.CharField(max_length=20, unique=True)        # CONSTRUC, SILVIC, AGRI...
    nombre = models.CharField(max_length=150)
    ciiu = models.CharField(max_length=5, blank=True)            # letra CIIU del SII (F, A, C...)
    grupo = models.ForeignKey("self", null=True, blank=True, on_delete=models.SET_NULL, related_name="subrubros")
    actividad_tdr = models.CharField(max_length=10, blank=True)  # A8, A9, A10
    es_generador = models.BooleanField(default=True)
    activo = models.BooleanField(default=True)

    class Meta:
        ordering = ["codigo"]

    def __str__(self):
        return f"{self.nombre} ({self.codigo})"


class Peligrosidad(models.Model):
    codigo = models.CharField(max_length=10, unique=True)        # NPEL / PEL
    nombre = models.CharField(max_length=100)

    def __str__(self):
        return self.nombre


class TipoResiduo(models.Model):
    codigo = models.CharField(max_length=20, unique=True)        # RSI, RSAD, RCD, RPM
    nombre = models.CharField(max_length=150)
    peligrosidad = models.ForeignKey(Peligrosidad, on_delete=models.PROTECT, related_name="tipos")

    def __str__(self):
        return f"{self.nombre} ({self.codigo})"


class ClasificacionResiduo(models.Model):
    codigo = models.CharField(max_length=30, unique=True)        # RCD_A, NPR_ORG, RESPEL...
    nombre = models.CharField(max_length=150)
    tipo_residuo = models.ForeignKey(TipoResiduo, on_delete=models.PROTECT, related_name="clasificaciones")
    peligrosidad = models.ForeignKey(Peligrosidad, on_delete=models.PROTECT)
    ler_codigo = models.CharField(max_length=20, blank=True)

    def __str__(self):
        return f"{self.codigo} - {self.nombre}"


class Campana(models.Model):
    TIPOS = [("VERANO", "Verano"), ("INVIERNO", "Invierno")]
    nombre = models.CharField(max_length=100)                    # "Verano 2024"
    tipo = models.CharField(max_length=10, choices=TIPOS)
    etapa = models.IntegerField(null=True, blank=True)           # Etapa 4/5/6
    anio = models.IntegerField()

    class Meta:
        unique_together = ("tipo", "anio")

    def __str__(self):
        return self.nombre
