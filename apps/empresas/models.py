"""
Catastro integrado de actores (universo de actores del sector construcción).

Integra SII, MINVU, MOP, Mercado Público, SINADER/SIDREP en un actor único (dedup por RUT),
con presencia por fuente, contratos, declaraciones y un puntaje de priorización.
Base del módulo "Actores RCD" del dashboard de construcción.
"""
from django.db import models


class Empresa(models.Model):
    ESTADOS = [("ACTIVO", "Activo"), ("VIGENTE", "Vigente"), ("NO_VIGENTE", "No vigente"),
               ("REFERENCIAL", "Referencial"), ("NO_IDENTIFICADO", "No identificado")]
    NIVELES = [("ALTO", "Alto"), ("MEDIO", "Medio"), ("BAJO", "Bajo")]
    POTENCIAL = [("MUY_ALTO", "Muy alto"), ("ALTO", "Alto"), ("MEDIO", "Medio"), ("BAJO", "Bajo"), ("NINGUNO", "Ninguno")]

    rut = models.CharField(max_length=12, unique=True)
    razon_social = models.CharField(max_length=255)
    nombre_fantasia = models.CharField(max_length=255, blank=True)
    rubro = models.ForeignKey("core.Rubro", null=True, blank=True, on_delete=models.SET_NULL)
    comuna = models.ForeignKey("territorio.Comuna", null=True, blank=True, on_delete=models.SET_NULL, related_name="actores")
    subrubro = models.CharField(max_length=120, blank=True)       # CIIU 6 / descripción
    tipo_actor = models.CharField(max_length=40, blank=True)      # constructora|contratista|consultor|entidad MINVU|generador|proveedor|gestor|mandante
    # gobernanza del catastro
    fuente_principal = models.CharField(max_length=30, blank=True)
    estado_actor = models.CharField(max_length=20, choices=ESTADOS, default="ACTIVO")
    nivel_trazabilidad = models.CharField(max_length=10, choices=NIVELES, blank=True)
    potencial_rcd = models.CharField(max_length=10, choices=POTENCIAL, blank=True)
    contacto = models.CharField(max_length=200, blank=True)       # email/teléfono si existe
    # seguimiento de terreno
    estado_contacto = models.CharField(max_length=30, default="NO_CONTACTADO")
    prioridad_contacto = models.CharField(max_length=10, blank=True)
    instrumento = models.CharField(max_length=20, blank=True)
    fecha_contacto = models.DateField(null=True, blank=True)
    responsable = models.CharField(max_length=120, blank=True)
    observaciones = models.TextField(blank=True)
    # selección de muestra (módulo de selección)
    en_muestra = models.BooleanField(default=False)

    class Meta:
        ordering = ["razon_social"]

    def __str__(self):
        return f"{self.razon_social} ({self.rut})"


class ActorFuente(models.Model):
    """Presencia del actor en cada fuente (multipresencia = mayor trazabilidad)."""
    EVIDENCIAS = [("AGREGADA", "Agregada"), ("NOMINAL", "Nominal"), ("CONTRATO", "Contrato"),
                  ("DECLARACION", "Declaración"), ("ENTREVISTA", "Entrevista"), ("TERRENO", "Terreno")]
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, related_name="fuentes")
    fuente = models.CharField(max_length=30)                      # SII|MINVU|MOP|Mercado Público|SINADER|SIDREP|PDT|catastro
    identificador_fuente = models.CharField(max_length=120, blank=True)
    vigente = models.BooleanField(default=True)
    evidencia = models.CharField(max_length=15, choices=EVIDENCIAS, default="NOMINAL")
    confiabilidad = models.CharField(max_length=10, default="alta")
    url_origen = models.CharField(max_length=300, blank=True)

    class Meta:
        unique_together = ("empresa", "fuente")

    def __str__(self):
        return f"{self.empresa.rut}@{self.fuente}"


class ActorContrato(models.Model):
    """Contratos/obras adjudicadas por actor (Mercado Público / MOP / BIP)."""
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, related_name="contratos")
    contrato_codigo = models.CharField(max_length=60)
    fuente = models.CharField(max_length=30, default="Mercado Público")
    tipo_obra = models.CharField(max_length=60, blank=True)
    comuna = models.ForeignKey("territorio.Comuna", null=True, blank=True, on_delete=models.SET_NULL)
    monto_mm = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    fecha_adjudicacion = models.DateField(null=True, blank=True)
    estado = models.CharField(max_length=20, blank=True)         # adjudicado|ejecucion|terminado
    potencial_rcd = models.CharField(max_length=10, blank=True)
    rcd_estimado_ton = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)

    def __str__(self):
        return f"{self.contrato_codigo} · {self.empresa.razon_social}"


class PriorizacionActor(models.Model):
    """Puntaje de priorización para encuestas/entrevistas/visitas (fórmula §13 del spec)."""
    PRIORIDADES = [("ALTA", "Alta"), ("MEDIA", "Media"), ("BAJA", "Baja"), ("REFERENCIAL", "Referencial")]
    empresa = models.OneToOneField(Empresa, on_delete=models.CASCADE, related_name="priorizacion")
    puntaje_contratos = models.IntegerField(default=0)
    puntaje_potencial = models.IntegerField(default=0)
    puntaje_monto = models.IntegerField(default=0)
    puntaje_formalidad = models.IntegerField(default=0)
    puntaje_declaracion = models.IntegerField(default=0)
    puntaje_territorial = models.IntegerField(default=0)
    puntaje_contactabilidad = models.IntegerField(default=0)
    puntaje_total = models.IntegerField(default=0)
    prioridad = models.CharField(max_length=12, choices=PRIORIDADES, default="REFERENCIAL")
    recomendacion = models.CharField(max_length=20, blank=True)  # encuestar|entrevistar|visitar|monitorear|descartar
    motivo = models.CharField(max_length=200, blank=True)

    def __str__(self):
        return f"{self.empresa.razon_social}: {self.puntaje_total} ({self.prioridad})"
