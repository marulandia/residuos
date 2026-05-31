"""
Modelos para rastrear importaciones desde BBDD.
"""

from django.db import models


class RegistroImportacion(models.Model):
    RUBROS = [
        ('RSI', 'Residuos Industriales'),
        ('RCD', 'Construcción y Demolición'),
        ('RSAD', 'Asimilables a Domiciliarios'),
    ]
    
    ESTADOS = [
        ('EN_PROGRESO', 'En Progreso'),
        ('COMPLETADO', 'Completado'),
        ('COMPLETADO_CON_ERRORES', 'Completado con Errores'),
        ('FALLIDO', 'Fallido'),
    ]
    
    rubro = models.CharField(max_length=10, choices=RUBROS)
    subrubro = models.CharField(max_length=50, blank=True, null=True)
    campana = models.CharField(max_length=20, choices=[('VERANO', 'Verano'), ('INVIERNO', 'Invierno')])
    nombre_archivo = models.CharField(max_length=255)
    registros_importados = models.IntegerField(default=0)
    cantidad_errores = models.IntegerField(default=0)
    estado = models.CharField(max_length=30, choices=ESTADOS, default='EN_PROGRESO')
    fecha_importacion = models.DateTimeField(auto_now_add=True)
    fecha_finalizacion = models.DateTimeField(null=True, blank=True)
    notas = models.TextField(blank=True, null=True)
    usuario = models.CharField(max_length=100, blank=True, null=True)
    
    class Meta:
        verbose_name = "Registro de Importación"
        verbose_name_plural = "Registros de Importación"
        ordering = ['-fecha_importacion']
    
    def __str__(self):
        return f"{self.rubro} ({self.campana}) - {self.nombre_archivo}"


class ErrorImportacion(models.Model):
    """Registra errores específicos ocurridos durante importación."""
    
    registro = models.ForeignKey(
        RegistroImportacion,
        on_delete=models.CASCADE,
        related_name='errores'
    )
    numero_fila = models.IntegerField(null=True, blank=True)
    tipo_error = models.CharField(max_length=50)  # ValidationError, KeyError, etc.
    mensaje = models.TextField()
    datos_problematicos = models.JSONField(null=True, blank=True)
    fecha_registro = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Error de Importación"
        verbose_name_plural = "Errores de Importación"
        ordering = ['-fecha_registro']
    
    def __str__(self):
        return f"Error Fila {self.numero_fila}: {self.tipo_error}"
