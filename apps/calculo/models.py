"""Persistencia de cálculos: Escenario, ResultadoCalculo, Proyeccion.

El motor de fórmulas vive en motor_rcd.py (funciones puras) y los perfiles en perfiles/.
Aquí se guardan las CORRIDAS: cada cambio de parámetro crea un escenario nuevo (no sobrescribe).
"""
from django.db import models


class Escenario(models.Model):
    nombre = models.CharField(max_length=120)
    descripcion = models.TextField(blank=True)
    rubro = models.ForeignKey("core.Rubro", on_delete=models.PROTECT, related_name="escenarios")
    campana = models.ForeignKey("core.Campana", on_delete=models.PROTECT)
    parametros = models.JSONField(default=dict)              # snapshot de factores/supuestos usados
    usuario = models.CharField(max_length=120, blank=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.nombre} [{self.rubro.codigo} {self.campana}]"


class ResultadoCalculo(models.Model):
    """Resultados consolidados por escenario (línea base, integrada, brecha, etc.)."""
    escenario = models.ForeignKey(Escenario, on_delete=models.CASCADE, related_name="resultados")
    modulo = models.CharField(max_length=30)                # edificacion|obras_publicas|linea_base|brecha
    clave = models.CharField(max_length=60)                 # residencial|no_residencial|integrada...
    comuna = models.ForeignKey("territorio.Comuna", null=True, blank=True, on_delete=models.SET_NULL)
    valor = models.DecimalField(max_digits=16, decimal_places=2)
    unidad = models.CharField(max_length=10, default="TON")

    def __str__(self):
        return f"{self.escenario_id}:{self.modulo}/{self.clave}={self.valor}"


class Proyeccion(models.Model):
    escenario = models.ForeignKey(Escenario, on_delete=models.CASCADE, related_name="proyecciones")
    anio = models.IntegerField()
    valor_ton = models.DecimalField(max_digits=16, decimal_places=2)
    indice_valor = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)

    class Meta:
        unique_together = ("escenario", "anio")
        ordering = ["anio"]

    def __str__(self):
        return f"{self.escenario_id}:{self.anio}={self.valor_ton}"
