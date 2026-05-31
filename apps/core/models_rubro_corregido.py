"""
Modelos corregidos: Estructura RUBRO → PELIGROSIDAD → TIPO_RESIDUO → GENERACIÓN
"""

from django.db import models
from django.contrib.postgres.fields import ArrayField
from django.core.validators import MinValueValidator


# ============================================================================
# MODELOS TRANSVERSALES
# ============================================================================

class Rubro(models.Model):
    """
    Actividades económicas base: Silvicultura, Agricultura, Construcción, etc.
    Este es el nivel superior de la jerarquía.
    """
    codigo = models.CharField(
        max_length=20, 
        unique=True,
        help_text="Código único: SILVIC, AGRI, GANA, PESCA, ACUI, FORESTAL, CONSTRUC, TURISMO"
    )
    nombre = models.CharField(max_length=150)
    descripcion = models.TextField(blank=True, null=True)
    
    # Referencia a actividad TDR
    actividad_tdr = models.CharField(
        max_length=10,
        help_text="Código actividad del TDR: A8, A9, A10, etc."
    )
    
    # Campos dinámicos esperados en variables de producción (JSON)
    # Ejemplo para Silvicultura: ["superficie_ha", "volumen_m3", "empleos"]
    # Ejemplo para Construcción: ["m2_construidos", "valor_obras_pesos", "empleos"]
    campos_produccion_esperados = models.JSONField(
        default=list,
        blank=True,
        help_text="Lista de campos que se esperan para este rubro"
    )
    
    # Metadata
    activo = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Rubro"
        verbose_name_plural = "Rubros"
        ordering = ['codigo']
    
    def __str__(self):
        return f"{self.nombre} ({self.codigo})"


class Peligrosidad(models.Model):
    """
    Clasificación de residuos por peligrosidad.
    Nivel intermedio en la jerarquía.
    """
    TIPOS = [
        ('NPEL', 'No Peligroso'),
        ('PEL', 'Peligroso'),
    ]
    
    codigo = models.CharField(
        max_length=10,
        choices=TIPOS,
        unique=True
    )
    nombre = models.CharField(max_length=100)
    descripcion = models.TextField(blank=True, null=True)
    
    activo = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Peligrosidad"
        verbose_name_plural = "Peligrosidades"
        ordering = ['codigo']
    
    def __str__(self):
        return f"{self.nombre}"


class TipoResiduo(models.Model):
    """
    Tipos específicos de residuos: RSI, RSAD, RCD, RPM, etc.
    """
    TIPOS = [
        ('RSI', 'Residuos Sólidos Industriales'),
        ('RSAD', 'Residuos Asimilables a Domiciliarios'),
        ('RCD', 'Residuos Construcción/Demolición'),
        ('RPM', 'Residuos Peligrosos (Ministerio)'),
        ('OTRO', 'Otro Tipo'),
    ]
    
    codigo = models.CharField(
        max_length=20,
        unique=True,
        choices=TIPOS
    )
    nombre = models.CharField(max_length=150)
    descripcion = models.TextField(blank=True, null=True)
    
    # A qué peligrosidad pertenece
    peligrosidad = models.ForeignKey(
        Peligrosidad,
        on_delete=models.PROTECT,
        related_name='tipos_residuo'
    )
    
    # Qué rubros pueden generar este tipo de residuo
    rubros = models.ManyToManyField(
        Rubro,
        through='RubroTipoResiduo',
        related_name='tipos_residuo'
    )
    
    activo = models.BooleanField(default=True)
    
    class Meta:
        verbose_name = "Tipo de Residuo"
        verbose_name_plural = "Tipos de Residuo"
        ordering = ['codigo']
    
    def __str__(self):
        return f"{self.nombre} ({self.codigo})"


class RubroTipoResiduo(models.Model):
    """
    Matriz de combinaciones válidas: Qué Rubro puede generar qué TipoResiduo.
    
    Ejemplo:
    - Silvicultura → RSI (no peligroso)
    - Silvicultura → RPM (peligroso)
    - Construcción → RCD
    """
    rubro = models.ForeignKey(
        Rubro,
        on_delete=models.CASCADE,
        related_name='tipos_residuo_permitidos'
    )
    tipo_residuo = models.ForeignKey(
        TipoResiduo,
        on_delete=models.CASCADE
    )
    
    # Clasificaciones internas esperadas para esta combinación
    # Ejemplo Silvicultura+RSI: ['PEL_TAC', 'NPR_ORG', 'NPR_OTRO']
    # Ejemplo Construcción+RCD: ['CLASE_A', 'CLASE_B', 'CLASE_C', 'CLASE_D']
    clasificaciones_esperadas = models.JSONField(
        default=list,
        blank=True,
        help_text="Clasificaciones válidas dentro de este tipo de residuo para este rubro"
    )
    
    class Meta:
        unique_together = ('rubro', 'tipo_residuo')
        verbose_name = "Rubro - Tipo Residuo"
        verbose_name_plural = "Rubros - Tipos Residuo"
    
    def __str__(self):
        return f"{self.rubro.codigo} → {self.tipo_residuo.codigo}"


# ============================================================================
# MODELOS DE PRODUCCIÓN Y GENERACIÓN
# ============================================================================

class VariablesProduccion(models.Model):
    """
    Variables de producción base del rubro.
    Ej: Para Silvicultura: superficie_ha, volumen_m3, empleos
    Ej: Para Construcción: m2_construidos, valor_obras, empleos
    
    Estas variables son la BASE para calcular generación de residuos.
    """
    rubro = models.ForeignKey(
        Rubro,
        on_delete=models.CASCADE,
        related_name='variables_produccion'
    )
    campana = models.ForeignKey(
        'core.Campana',
        on_delete=models.PROTECT,
        related_name='variables_produccion_rubro'
    )
    localidad = models.ForeignKey(
        'territorio.Localidad',
        on_delete=models.PROTECT,
        related_name='variables_produccion_rubro'
    )
    
    # Datos dinámicos en JSON
    # Se valida contra rubro.campos_produccion_esperados
    datos = models.JSONField(
        default=dict,
        blank=True,
        help_text="Variables específicas del rubro: {superficie_ha, volumen_m3, produccion_ton, empleos, etc.}"
    )
    
    # Metadata
    fuente_dato = models.CharField(
        max_length=50,
        choices=[
            ('ENCUESTA', 'Encuesta'),
            ('SINADER', 'SINADER'),
            ('ESTIMACION', 'Estimación'),
            ('OTRO', 'Otro'),
        ]
    )
    notas = models.TextField(blank=True, null=True)
    fecha_levantamiento = models.DateField(null=True, blank=True)
    fecha_importacion = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ('rubro', 'campana', 'localidad')
        verbose_name = "Variables de Producción"
        verbose_name_plural = "Variables de Producción"
    
    def __str__(self):
        return f"{self.rubro.codigo} - {self.localidad.nombre} ({self.campana})"


class GeneracionResiduo(models.Model):
    """
    Generación de residuos: Datos cuantitativos.
    
    Estructura completa:
    Campana → Rubro → Peligrosidad → TipoResiduo → Generación (tons)
    
    Ejemplo Silvicultura Verano 2024 Coyhaique:
    - Campana: Verano 2024, Etapa 4
    - Rubro: Silvicultura
    - Peligrosidad: No Peligroso
    - TipoResiduo: RSI
    - Cantidad: 450 tons
    - Clasificación: NPR_ORG (madera no peligrosa)
    - Destino: Energía (50%), Compostaje (30%), DF (20%)
    """
    
    DESTINOS = [
        ('DF', 'Disposición Final'),
        ('REC', 'Reciclaje'),
        ('VAL', 'Valorización'),
        ('OTRO', 'Otro'),
    ]
    
    ESCENARIOS = [
        ('MIN', 'Mínimo'),
        ('CEN', 'Central'),
        ('MAX', 'Máximo'),
    ]
    
    FUENTES_DATO = [
        ('SINADER', 'SINADER'),
        ('ENCUESTA', 'Encuesta Directa'),
        ('ESTIMACION', 'Estimación'),
        ('OTRO', 'Otro'),
    ]
    
    # Jerarquía completa
    campana = models.ForeignKey(
        'core.Campana',
        on_delete=models.PROTECT,
        related_name='generacion_residuos'
    )
    rubro = models.ForeignKey(
        Rubro,
        on_delete=models.PROTECT,
        related_name='generacion_residuos'
    )
    peligrosidad = models.ForeignKey(
        Peligrosidad,
        on_delete=models.PROTECT,
        related_name='generacion_residuos'
    )
    tipo_residuo = models.ForeignKey(
        TipoResiduo,
        on_delete=models.PROTECT,
        related_name='generacion_residuos'
    )
    localidad = models.ForeignKey(
        'territorio.Localidad',
        on_delete=models.PROTECT,
        related_name='generacion_residuos'
    )
    
    # Datos cuantitativos
    cantidad = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        help_text="Cantidad en toneladas"
    )
    unidad = models.CharField(
        max_length=20,
        default='TON',
        choices=[('TON', 'Toneladas'), ('KG', 'Kilogramos'), ('M3', 'Metros cúbicos')]
    )
    
    # Clasificación interna específica
    # Ej: Para RSI = PEL_TAC, NPR_ORG, etc.
    # Ej: Para RCD = CLASE_A, CLASE_B, etc.
    clasificacion = models.CharField(
        max_length=100,
        help_text="Clasificación específica dentro del tipo de residuo"
    )
    
    # Destino del residuo
    destino = models.CharField(
        max_length=20,
        choices=DESTINOS
    )
    
    # Escenario (MIN, CENTRAL, MAX para análisis de sensibilidad)
    escenario = models.CharField(
        max_length=20,
        choices=ESCENARIOS,
        default='CEN'
    )
    
    # Auditoría
    fuente_dato = models.CharField(
        max_length=50,
        choices=FUENTES_DATO
    )
    
    # Link a variables de producción (si aplica)
    variables_produccion = models.ForeignKey(
        VariablesProduccion,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='generacion_residuos',
        help_text="Variables de producción que generaron estos residuos"
    )
    
    # Trazabilidad completa (JSON)
    trazabilidad = models.JSONField(
        default=dict,
        blank=True,
        help_text="Auditoría: quién, cuándo, de dónde llegó este dato"
    )
    
    # Metadata
    fecha_levantamiento = models.DateField(null=True, blank=True)
    fecha_importacion = models.DateTimeField(auto_now_add=True)
    notas = models.TextField(blank=True, null=True)
    
    class Meta:
        unique_together = (
            'campana', 'rubro', 'peligrosidad', 'tipo_residuo',
            'localidad', 'clasificacion', 'destino', 'escenario'
        )
        verbose_name = "Generación de Residuo"
        verbose_name_plural = "Generación de Residuos"
        indexes = [
            models.Index(fields=['campana', 'rubro']),
            models.Index(fields=['rubro', 'localidad']),
            models.Index(fields=['tipo_residuo', 'destino']),
            models.Index(fields=['fuente_dato']),
        ]
    
    def __str__(self):
        return f"{self.rubro.codigo} - {self.tipo_residuo.codigo} - {self.cantidad} {self.unidad}"


# ============================================================================
# REGISTRO DE IMPORTACIÓN
# ============================================================================

class RegistroImportacionRubro(models.Model):
    """Auditoría de importaciones por rubro."""
    
    ESTADOS = [
        ('EN_PROGRESO', 'En Progreso'),
        ('COMPLETADO', 'Completado'),
        ('COMPLETADO_CON_ERRORES', 'Completado con Errores'),
        ('FALLIDO', 'Fallido'),
    ]
    
    rubro = models.ForeignKey(
        Rubro,
        on_delete=models.PROTECT,
        related_name='importaciones'
    )
    campana = models.ForeignKey(
        'core.Campana',
        on_delete=models.PROTECT,
        related_name='importaciones_rubro'
    )
    nombre_archivo = models.CharField(max_length=255)
    
    # Resultados
    variables_produccion_importadas = models.IntegerField(default=0)
    generaciones_residuo_importadas = models.IntegerField(default=0)
    cantidad_errores = models.IntegerField(default=0)
    
    estado = models.CharField(
        max_length=30,
        choices=ESTADOS,
        default='EN_PROGRESO'
    )
    
    # Metadata
    fecha_importacion = models.DateTimeField(auto_now_add=True)
    fecha_finalizacion = models.DateTimeField(null=True, blank=True)
    usuario = models.CharField(max_length=100, blank=True, null=True)
    notas = models.TextField(blank=True, null=True)
    
    class Meta:
        verbose_name = "Registro Importación Rubro"
        verbose_name_plural = "Registros Importación Rubros"
        ordering = ['-fecha_importacion']
    
    def __str__(self):
        return f"{self.rubro.codigo} ({self.campana}) - {self.estado}"
