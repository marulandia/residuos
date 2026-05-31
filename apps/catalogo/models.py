"""Configuración de cálculo y gobernanza: FuenteDatos, UsoFuente, Factor, IndiceRegional."""
from django.db import models


class FuenteDatos(models.Model):
    codigo = models.CharField(max_length=40, unique=True)        # INE-PERMISOS-2024, MOP-DGOP-2024
    titulo = models.CharField(max_length=200)
    institucion = models.CharField(max_length=120)               # INE, MOP-DGOP, SINADER, SIDREP, SII
    descripcion = models.TextField(blank=True)
    transversal = models.BooleanField(default=False)
    rol = models.CharField(max_length=20, blank=True)            # variables | residuos | declarado | terreno
    periodo = models.CharField(max_length=20, blank=True)
    cobertura = models.CharField(max_length=20, blank=True)      # regional | comunal | sitio
    confiabilidad = models.CharField(max_length=10, blank=True)  # alta | media | baja
    fecha_carga = models.DateField(null=True, blank=True)
    estado_uso = models.CharField(max_length=10, default="USADA")

    def __str__(self):
        return f"{self.codigo} ({self.institucion})"


class UsoFuente(models.Model):
    """Opción B: una fuente puede alimentar varios rubros/ecuaciones."""
    fuente = models.ForeignKey(FuenteDatos, on_delete=models.CASCADE, related_name="usos")
    rubro = models.ForeignKey("core.Rubro", null=True, blank=True, on_delete=models.SET_NULL)
    variable = models.CharField(max_length=60, blank=True)
    ecuacion = models.CharField(max_length=20)                   # estimacion|calendario|proyeccion|ajuste|declaracion
    produce = models.CharField(max_length=120, blank=True)

    def __str__(self):
        return f"{self.fuente.codigo} → {self.rubro_id or 'todos'} / {self.ecuacion}"


class Factor(models.Model):
    """FG: el corazón del motor. Versionado y con sensibilidad central/mín/máx."""
    rubro = models.ForeignKey("core.Rubro", on_delete=models.CASCADE, related_name="factores")
    clasificacion = models.ForeignKey("core.ClasificacionResiduo", null=True, blank=True, on_delete=models.SET_NULL)
    segmento = models.CharField(max_length=40, blank=True)       # residencial|no_residencial|obra_publica...
    metrica = models.CharField(max_length=20)                    # m3/m2, ton/$MM, ton/m3
    valor_central = models.DecimalField(max_digits=12, decimal_places=4)
    valor_min = models.DecimalField(max_digits=12, decimal_places=4, null=True, blank=True)
    valor_max = models.DecimalField(max_digits=12, decimal_places=4, null=True, blank=True)
    fuente = models.CharField(max_length=200, blank=True)
    vigencia_anio = models.IntegerField()
    version = models.CharField(max_length=20, default="v1")

    class Meta:
        unique_together = ("rubro", "segmento", "metrica", "vigencia_anio", "version")

    def __str__(self):
        return f"{self.rubro.codigo}/{self.segmento}={self.valor_central} {self.metrica}"


class IndiceRegional(models.Model):
    """Índice macro de proyección (INACOR-proxy, PIB, IAS-RSI)."""
    codigo = models.CharField(max_length=30, unique=True)
    descripcion = models.CharField(max_length=200, blank=True)
    componentes = models.JSONField(default=dict)                 # {var: peso}
    parametros = models.JSONField(default=dict)                  # {valor_base, pendiente, anio_base...}

    def __str__(self):
        return self.codigo
