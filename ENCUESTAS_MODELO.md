# 📋 Módulo de Encuestas — Modelo reconciliado

> **Reemplaza** a `MODELOS_DJANGO_ENCUESTAS_COMPLETO.md` y `ESPECIFICACION_ENCUESTAS_COMPLETA.md`
> (escritos sobre la arquitectura vieja). Alinea las encuestas al modelo genérico de
> [ARQUITECTURA_GENERICA.md](ARQUITECTURA_GENERICA.md): **una sola** `GeneracionResiduo`,
> `VariablesProduccion` con `datos` JSON, y linaje vía `FuenteDatos`/`UsoFuente`.

---

## 1. Qué se conserva y qué se corrige del material subido

| Del material subido | Decisión |
|---|---|
| `TipoEncuesta` + `PreguntaEncuesta` (catálogo) | ✅ se conserva (buen diseño data-driven) |
| Formulario dinámico, validaciones, `EncuestaCircularidad`, `DuplicadoEncuesta` | ✅ se conserva |
| `MapeoEncuestaGeneracion` | ✅ se conserva, **retargeteado** a `GeneracionResiduo` |
| `GeneracionRSI` / `GeneracionRCD` / `GeneracionRSAD` (3 modelos) | ❌ → **1 sola** `GeneracionResiduo` (campo `metodo=ESTIMADA/DECLARADA`) |
| `EmpresaRSI` | ❌ → `empresas.Empresa` (genérico, multi-rubro) |
| `VariableProduccion` con campos fijos (`superficie_ha`…) | ❌ → `VariablesProduccion.datos` (JSON) |
| `%` como comentario, `descripciÃ³n`, `rut unique=True`, mojibake | ❌ bugs, corregidos abajo |

---

## 2. Taxonomía canónica (reconciliada con el Drive)

El Drive tiene **9 formularios livianos (Google Forms)** + gestores + (energético pendiente),
y **3 instrumentos intensivos (PDF)**. Una misma encuesta puede alimentar **varios rubros**
(el rubro se deriva de una pregunta interna de "actividad").

| Encuesta (TipoEncuesta) | Rubro(s) destino | Instrumento |
|---|---|---|
| Agropecuario | AGRI + GANA (según actividad) | liviana (Forms) + intensiva (PDF) |
| Silvicultura | SILVIC | liviana + intensiva |
| Pesca y Acuicultura | PESCA + ACUI | liviana + intensiva |
| Construcción | CONSTRUC | liviana |
| Minería | MINERIA | liviana |
| Manufactura | MANUF | liviana |
| Comercio | COMERCIO | liviana |
| Transporte | TRANSPORTE | liviana |
| Turismo | TURISMO | liviana |
| Gestores de residuos | GESTORES | liviana |
| Energético | *(pendiente)* | liviana |

> El "RSAD - Gestión Ambiental General" del material subido queda **superado** por los formularios
> separados de Comercio y Turismo que existen en el Drive.

---

## 3. Modelos reconciliados (alineados al modelo genérico)

```python
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from core.models import Campana, Rubro, ClasificacionResiduo
from territorio.models import Comuna
from empresas.models import Empresa
from catalogo.models import FuenteDatos

class TipoEncuesta(models.Model):
    codigo            = models.CharField(max_length=20, unique=True)   # AGROPEC, SILVIC, PESCA_ACUI...
    nombre            = models.CharField(max_length=200)
    descripcion       = models.TextField(blank=True)
    rubros            = models.ManyToManyField(Rubro)                  # ← multi-rubro (agropec = AGRI+GANA)
    google_form_id    = models.CharField(max_length=120, blank=True)
    url               = models.URLField(blank=True)
    instrumento       = models.CharField(max_length=20, default='LIVIANA')  # LIVIANA | INTENSIVA
    tiempo_estimado_min = models.IntegerField(default=15)
    fuente_datos      = models.ForeignKey(FuenteDatos, null=True, on_delete=models.SET_NULL)
    activa            = models.BooleanField(default=True)

class PreguntaEncuesta(models.Model):
    TIPO = [('RADIO','Radio'),('CHECKBOX','Checkbox'),('NUMERAL','Numérico'),('TEXTO','Texto'),
            ('EMAIL','Email'),('TELEFONO','Teléfono'),('FECHA','Fecha'),('ESCALA','Escala 1-5'),
            ('TEXTAREA','Área de texto')]
    tipo_encuesta = models.ForeignKey(TipoEncuesta, related_name='preguntas', on_delete=models.CASCADE)
    codigo        = models.CharField(max_length=50, unique=True)       # AGRI_Q1
    numero_orden  = models.IntegerField()
    texto         = models.TextField()
    ayuda         = models.TextField(blank=True)
    tipo_pregunta = models.CharField(max_length=20, choices=TIPO)
    opciones      = models.JSONField(null=True, blank=True)            # [{valor, etiqueta}]
    obligatoria   = models.BooleanField(default=False)
    unidad_medida = models.CharField(max_length=20, blank=True)        # kg, ton, m3, ha
    # mapeo declarativo: a qué parte del modelo va esta respuesta
    rol_dato      = models.CharField(max_length=20, blank=True)        # VP | GENERACION | CLASIFICACION | DESTINO | CIRCULARIDAD | CONTACTO
    variable_destino = models.CharField(max_length=50, blank=True)    # ej. volumen_m3 / cabezas_bovino
    # lógica condicional
    mostrar_si_pregunta  = models.ForeignKey('self', null=True, blank=True, on_delete=models.SET_NULL)
    mostrar_si_respuesta = models.CharField(max_length=200, blank=True)
    class Meta:
        ordering = ['tipo_encuesta', 'numero_orden']
        unique_together = ('tipo_encuesta', 'numero_orden')

class RegistroEncuesta(models.Model):
    ESTADO = [('BORRADOR','Borrador'),('COMPLETADA','Completada'),('VALIDADA','Validada'),
              ('RECHAZADA','Rechazada'),('DUPLICADA','Duplicada'),('PROCESADA','Procesada')]
    tipo_encuesta = models.ForeignKey(TipoEncuesta, on_delete=models.CASCADE)
    campana       = models.ForeignKey(Campana, on_delete=models.PROTECT)
    empresa       = models.ForeignKey(Empresa, null=True, blank=True, on_delete=models.SET_NULL)
    rubro_detectado = models.ForeignKey(Rubro, null=True, on_delete=models.SET_NULL)  # derivado de la respuesta de "actividad"
    comuna        = models.ForeignKey(Comuna, null=True, on_delete=models.SET_NULL)
    rut_respondente   = models.CharField(max_length=12)               # ← NO unique
    nombre_respondente= models.CharField(max_length=200, blank=True)
    email_respondente = models.EmailField(blank=True)
    estado        = models.CharField(max_length=20, choices=ESTADO, default='BORRADOR')
    fecha_respuesta   = models.DateTimeField(null=True, blank=True)
    fuente_importacion= models.CharField(max_length=50, blank=True)   # Google Forms | Manual | API
    id_externo    = models.CharField(max_length=200, blank=True)      # id de respuesta del Form
    class Meta:
        indexes = [models.Index(fields=['tipo_encuesta','campana']), models.Index(fields=['estado'])]
        constraints = [models.UniqueConstraint(fields=['tipo_encuesta','rut_respondente','campana'],
                                               name='uniq_encuesta_rut_campana')]

class RespuestaEncuesta(models.Model):
    registro          = models.ForeignKey(RegistroEncuesta, related_name='respuestas', on_delete=models.CASCADE)
    pregunta          = models.ForeignKey(PreguntaEncuesta, on_delete=models.CASCADE)
    respuesta_texto   = models.TextField(blank=True)
    respuesta_numeral = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    respuesta_opciones= models.JSONField(null=True, blank=True)
    respuesta_fecha   = models.DateField(null=True, blank=True)
    unidad_respuesta  = models.CharField(max_length=20, blank=True)
    valida            = models.BooleanField(default=True)
    class Meta:
        unique_together = ('registro', 'pregunta')

class ValidacionRespuesta(models.Model):
    TIPO = [('RANGO','Fuera de rango'),('FORMATO','Formato'),('REQUERIDO','Requerido'),
            ('COHERENCIA','Incoherencia'),('OUTLIER','Outlier'),('ADVERTENCIA','Advertencia')]
    respuesta      = models.OneToOneField(RespuestaEncuesta, on_delete=models.CASCADE)
    es_valida      = models.BooleanField(default=True)
    tipo           = models.CharField(max_length=20, choices=TIPO)
    mensaje        = models.TextField()
    es_outlier     = models.BooleanField(default=False)

class EncuestaCircularidad(models.Model):
    """Prácticas de economía circular (alimenta indicador TDR 4.12)."""
    registro            = models.OneToOneField(RegistroEncuesta, on_delete=models.CASCADE)
    separacion_origen   = models.BooleanField(null=True)
    cumple_normativa    = models.BooleanField(null=True)
    contrata_gestor     = models.BooleanField(null=True)
    iniciativas         = models.JSONField(default=list)   # compostaje, biodigestor, reutilización...
    interes_simbiosis   = models.CharField(max_length=50, blank=True)
    desea_capacitacion  = models.BooleanField(default=False)

class MapeoEncuestaGeneracion(models.Model):
    """Convierte respuestas en GeneracionResiduo (modelo ÚNICO). Reemplaza el split RSI/RCD/RSAD."""
    tipo_encuesta        = models.ForeignKey(TipoEncuesta, on_delete=models.CASCADE)
    pregunta_volumen     = models.ForeignKey(PreguntaEncuesta, related_name='mapeo_volumen', on_delete=models.CASCADE)
    pregunta_clasificacion = models.ForeignKey(PreguntaEncuesta, related_name='mapeo_clasif', null=True, blank=True, on_delete=models.SET_NULL)
    pregunta_destino     = models.ForeignKey(PreguntaEncuesta, related_name='mapeo_destino', null=True, blank=True, on_delete=models.SET_NULL)
    clasificacion_default= models.ForeignKey(ClasificacionResiduo, null=True, on_delete=models.SET_NULL)
    destino_default      = models.CharField(max_length=10, default='DF')   # DF | REC | VAL
    metodo               = models.CharField(max_length=20, default='DECLARADA')  # ENCUESTA = dato declarado por la empresa

class DuplicadoEncuesta(models.Model):
    registro_original  = models.ForeignKey(RegistroEncuesta, related_name='posibles_copias', on_delete=models.CASCADE)
    registro_duplicado = models.ForeignKey(RegistroEncuesta, related_name='posible_copia_de', on_delete=models.CASCADE)
    similitud_pct      = models.IntegerField()
    campos_coincidentes= models.JSONField()
    es_duplicado       = models.BooleanField(null=True)
```

Y el `Empresa` que faltaba (nuevo `apps/empresas/`):

```python
class Empresa(models.Model):
    rut          = models.CharField(max_length=12, unique=True)
    razon_social = models.CharField(max_length=255)
    rubro        = models.ForeignKey('core.Rubro', null=True, on_delete=models.SET_NULL)
    comuna       = models.ForeignKey('territorio.Comuna', null=True, on_delete=models.SET_NULL)
    fuente_datos = models.ForeignKey('catalogo.FuenteDatos', null=True, on_delete=models.SET_NULL)  # SII, encuesta...
```

---

## 4. Flujo respuesta → modelo genérico (corregido)

```
Respuesta de encuesta (Forms/manual)
  → RegistroEncuesta (+ deriva rubro_detectado desde la pregunta de "actividad")
  → ValidacionRespuesta (rango, outlier, requerido)
  Si válida:
    → Empresa (update_or_create por RUT)
    → VariablesProduccion.datos = {variable_destino: valor, ...}   (preguntas rol_dato=VP)
    → GeneracionResiduo (preguntas rol_dato=GENERACION):
         metodo=DECLARADA, fuente_datos=<la encuesta>, escenario=CEN,
         clasificacion / destino según mapeo
    → EncuestaCircularidad (preguntas rol_dato=CIRCULARIDAD → indicador 4.12)
  → entra al linaje (recopilación §4.5) y se grafica en Flourish
```

**Clave:** las respuestas de encuesta entran como `metodo=DECLARADA` (lo declara la empresa),
no como `ESTIMADA`. Conviven con la estimación `VP×FG` y se concilian (§5 de la arquitectura).

---

## 5. Integración Google Forms — **decidido: B (encuestas nativas)**

Se reconstruyen los formularios **dentro de la plataforma** (Django) y se recolecta ahí.
Los Google Forms actuales son el **origen del contenido** (se replican en fixtures `PreguntaEncuesta`);
`google_form_id`/`url` quedan como referencia/migración.

Implica:
- Cargar el **catálogo de preguntas** de cada encuesta como fixtures (con `rol_dato` y `variable_destino`).
- Formularios dinámicos + validación client/server + guardado en borrador + preview + confirmación.
- (Opcional a futuro) importar las respuestas históricas ya recogidas en Google Forms vía su Sheet.

> Descartado por ahora: A (solo importar) y C (ambas).

---

## 6. Pendientes

- Definir modo de integración Google Forms (A/B/C).
- Cargar el catálogo de preguntas (doc 2 trae el detalle de AGRI, SIL, PESCA, RCD, MIN…) como fixtures `PreguntaEncuesta`, con su `rol_dato`/`variable_destino`.
- Localizar los 3 instrumentos intensivos (PDF) en el Drive para las encuestas detalladas.
- Confirmar la lista canónica de §2.
