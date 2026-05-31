"""Capa de datos: VariablesProduccion (VP, JSON) y GeneracionResiduo (tabla de hechos)."""
from django.db import models
from django.core.validators import MinValueValidator


class VariablesProduccion(models.Model):
    """Actividad base por rubro: datos JSON libres (superficie, monto, cabezas...)."""
    rubro = models.ForeignKey("core.Rubro", on_delete=models.PROTECT, related_name="variables")
    campana = models.ForeignKey("core.Campana", on_delete=models.PROTECT)
    comuna = models.ForeignKey("territorio.Comuna", null=True, blank=True, on_delete=models.SET_NULL)
    datos = models.JSONField(default=dict)                       # {superficie_m2:..., monto_mop_mm:...}
    fuente_datos = models.ForeignKey("catalogo.FuenteDatos", null=True, blank=True, on_delete=models.SET_NULL)

    def __str__(self):
        return f"VP {self.rubro.codigo} {self.campana}"


class GeneracionResiduo(models.Model):
    """Tabla de hechos: una cifra de generación calificada por todas sus dimensiones."""
    METODOS = [("ESTIMADA", "Estimada"), ("DECLARADA", "Declarada"),
               ("MEDIDA_TERRENO", "Medida en terreno"), ("TEORICA", "Teórica")]
    AJUSTES = [("TEORICA", "Teórica"), ("MANEJABLE", "Manejable")]
    ESCENARIOS_SENS = [("MIN", "Mínimo"), ("CEN", "Central"), ("MAX", "Máximo")]
    NIVELES = [("REGIONAL", "Regional"), ("COMUNAL", "Comunal"), ("SITIO", "Sitio")]
    DESTINOS = [("DF", "Disposición Final"), ("REC", "Reciclaje"), ("VAL", "Valorización")]

    rubro = models.ForeignKey("core.Rubro", on_delete=models.PROTECT, related_name="generacion")
    tipo_residuo = models.ForeignKey("core.TipoResiduo", on_delete=models.PROTECT)
    peligrosidad = models.ForeignKey("core.Peligrosidad", on_delete=models.PROTECT)
    clasificacion = models.ForeignKey("core.ClasificacionResiduo", null=True, blank=True, on_delete=models.SET_NULL)
    comuna = models.ForeignKey("territorio.Comuna", null=True, blank=True, on_delete=models.SET_NULL)
    nivel_territorial = models.CharField(max_length=10, choices=NIVELES, default="REGIONAL")
    campana = models.ForeignKey("core.Campana", on_delete=models.PROTECT)
    mes = models.IntegerField(null=True, blank=True)

    metodo = models.CharField(max_length=15, choices=METODOS)
    ajuste = models.CharField(max_length=10, choices=AJUSTES, default="TEORICA")
    escenario_sens = models.CharField(max_length=3, choices=ESCENARIOS_SENS, default="CEN")
    fuente_datos = models.ForeignKey("catalogo.FuenteDatos", null=True, blank=True, on_delete=models.SET_NULL)
    version_doc = models.CharField(max_length=40, blank=True)    # resumen_ejecutivo | capitulo_x

    cantidad = models.DecimalField(max_digits=15, decimal_places=2, validators=[MinValueValidator(0)])
    unidad = models.CharField(max_length=10, default="TON")
    destino = models.CharField(max_length=10, choices=DESTINOS, blank=True)

    # actor declarante (para declaraciones a nivel de empresa: SINADER/SIDREP)
    empresa = models.ForeignKey("empresas.Empresa", null=True, blank=True, on_delete=models.SET_NULL, related_name="declaraciones")
    # trazabilidad / linaje
    escenario = models.ForeignKey("calculo.Escenario", null=True, blank=True, on_delete=models.CASCADE, related_name="generacion")
    factor_aplicado = models.ForeignKey("catalogo.Factor", null=True, blank=True, on_delete=models.SET_NULL)
    variables_produccion = models.ForeignKey(VariablesProduccion, null=True, blank=True, on_delete=models.SET_NULL)
    trazabilidad = models.JSONField(default=dict, blank=True)

    fecha_calculo = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["rubro", "campana", "metodo"]),
            models.Index(fields=["escenario"]),
        ]

    def __str__(self):
        return f"{self.rubro.codigo} {self.tipo_residuo.codigo} {self.metodo} {self.cantidad} {self.unidad}"
