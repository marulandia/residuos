# 📐 Módulo de Muestreo (CASEN) — Modelo reconciliado

> **Reemplaza/reconcilia** `metodologia_muestreo_empresas_rsi_django.md` con la arquitectura vigente
> ([ARQUITECTURA_GENERICA.md](ARQUITECTURA_GENERICA.md), [ENCUESTAS_MODELO.md](ENCUESTAS_MODELO.md)).
> Toma de ese documento la **metodología y las cifras** (provienen del informe RSI) y descarta los
> modelos que **duplican** lo que ya existe (`Rubro`, `Comuna`, `RespuestaEncuesta`).

---

## 1. Qué se reusa y qué se descarta del material subido

| Del material subido | Decisión |
|---|---|
| Fórmula muestral, e=0,07, Z=1,96, ajuste no-respuesta, distribución proporcional, cobertura mínima | ✅ se adopta (es la metodología oficial) |
| `UniversoEmpresarial`, `DisenoMuestral`, `MuestraRubroComuna` | ✅ se adoptan (modelos propios del muestreo) |
| Tabla `Rubro`, `Comuna` | ❌ ya existen en `core`/`territorio` (se reusan, se les agrega `ciiu`/`observacion`) |
| Tabla `Actor` | ❌ → es nuestro `empresas.Empresa` (extendido con seguimiento) |
| Tabla `RespuestaEncuesta` | ❌ → ya existe en `encuestas` ([ENCUESTAS_MODELO.md](ENCUESTAS_MODELO.md)); no se duplica |

---

## 2. El puente clave: CIIU (SII) ↔ nuestros rubros

El SII clasifica por **letra CIIU**, más gruesa que nuestros 11 rubros. El muestreo se calcula a
**nivel CIIU × comuna** (porque así viene el universo del SII); el **rubro fino** se deriva después,
desde la pregunta de "actividad" de la encuesta ([ENCUESTAS_MODELO.md](ENCUESTAS_MODELO.md) §3).

| CIIU | Nombre (SII) | Rubros nuestros |
|---|---|---|
| A | Agricultura, ganadería, silvicultura y pesca | AGRI, GANA, SILVIC, PESCA, ACUI |
| B | Explotación de minas y canteras | MINERIA |
| C | Industria manufacturera | MANUF |
| D | Electricidad, gas | *(ENERGIA — pendiente)* |
| E | Agua; gestión de residuos | GESTORES |
| F | Construcción | CONSTRUC |
| G | Comercio | COMERCIO |
| H | Transporte y almacenamiento | TRANSPORTE |
| I | Alojamiento y servicios de comida | TURISMO |

→ Implica un campo `ciiu` en `core.Rubro`. El universo/muestra vive por CIIU; la generación, por rubro fino.

---

## 3. Metodología de cálculo (oficial del informe)

**Tamaño muestral por rubro CIIU, con corrección de población finita:**

```
n = (N · Z² · S²) / (e² · N + Z² · S²)

Z = 1,96  (95% confianza)
e = 0,07  (error máximo, ← parámetro del informe)
S² = p·(1-p)  con p=0,5 (varianza máxima) si no hay mejor estimación
N = universo del rubro CIIU en la región
```

**Ajuste por no-respuesta:** `n_ajustada = n / tasa_respuesta_esperada` (ej. 0,70 → 157 ⇒ 224 contactos).

**Distribución territorial proporcional:** `n_hk = n_k · (N_hk / N_k)` (comuna h, rubro k).

**Cobertura mínima:** si `N_hk > 0` y `round(n_hk)=0` y el rubro es relevante en la comuna ⇒ `n_hk = 1`.

> Nota: con e=0,07, el `n` por rubro converge a ~150–166 aunque N varíe entre 1.000 y 3.300
> (efecto de la corrección de población finita). Por eso todos los rubros dan muestras similares.

---

## 4. Modelos reconciliados (`apps/muestreo/`)

Reusan `core.Rubro` (con `ciiu`), `territorio.Comuna` y `empresas.Empresa`.

```python
from core.models import Rubro, Campana
from territorio.models import Comuna
from catalogo.models import FuenteDatos

class UniversoEmpresarial(models.Model):
    """N de empresas por rubro CIIU y comuna (del SII). = 'Estrato' de la arquitectura."""
    rubro          = models.ForeignKey(Rubro, on_delete=models.CASCADE)   # nivel CIIU
    comuna         = models.ForeignKey(Comuna, on_delete=models.CASCADE)
    numero_empresas= models.IntegerField()
    fuente_datos   = models.ForeignKey(FuenteDatos, on_delete=models.PROTECT)  # SII 2024
    periodo        = models.CharField(max_length=10, default='2024')
    class Meta:
        unique_together = ('rubro', 'comuna', 'periodo')

class DisenoMuestral(models.Model):
    """Parámetros y resultado regional por rubro. = 'PlanMuestreo'."""
    rubro             = models.ForeignKey(Rubro, on_delete=models.CASCADE)
    campana           = models.ForeignKey(Campana, on_delete=models.PROTECT)
    universo_regional = models.IntegerField()
    nivel_confianza   = models.DecimalField(max_digits=4, decimal_places=2, default=0.95)
    error_maximo      = models.DecimalField(max_digits=4, decimal_places=2, default=0.07)
    p                 = models.DecimalField(max_digits=4, decimal_places=2, default=0.5)
    tasa_respuesta    = models.DecimalField(max_digits=4, decimal_places=2, default=0.70)
    muestra_estimada  = models.IntegerField()       # n (calculado)
    muestra_ajustada  = models.IntegerField()       # n / tasa_respuesta

class MuestraRubroComuna(models.Model):
    """Cuota por comuna. = 'TamanoMuestra' a nivel comuna."""
    diseno          = models.ForeignKey(DisenoMuestral, related_name='cuotas', on_delete=models.CASCADE)
    comuna          = models.ForeignKey(Comuna, on_delete=models.CASCADE)
    universo_comunal= models.IntegerField()
    cuota_muestral  = models.IntegerField()          # n_hk proporcional
    cuota_ajustada  = models.IntegerField()          # tras cobertura mínima
    metodo_asignacion = models.CharField(max_length=20, default='PROPORCIONAL')
```

**`empresas.Empresa` extendido** (registro de actores + seguimiento de terreno; reemplaza el `Actor` del doc):

```python
class Empresa(models.Model):
    rut           = models.CharField(max_length=12, unique=True)
    razon_social  = models.CharField(max_length=255)
    rubro         = models.ForeignKey('core.Rubro', null=True, on_delete=models.SET_NULL)
    comuna        = models.ForeignKey('territorio.Comuna', null=True, on_delete=models.SET_NULL)
    subrubro      = models.CharField(max_length=100, blank=True)
    tipo_actor    = models.CharField(max_length=40, blank=True)  # empresa|productor|gremio|gestor|servicio_publico|organizacion
    fuente_datos  = models.ForeignKey('catalogo.FuenteDatos', null=True, on_delete=models.SET_NULL)  # SII, gremio...
    # --- seguimiento del levantamiento ---
    estado_contacto = models.CharField(max_length=30, default='NO_CONTACTADO')
    # NO_CONTACTADO|CONTACTADO|ENCUESTA_ENVIADA|RESPONDIO_PARCIAL|RESPONDIO_COMPLETA|
    # ENTREVISTA|VISITA|RECHAZO|NO_UBICABLE|REQUIERE_SEGUIMIENTO
    instrumento     = models.CharField(max_length=20, blank=True)  # encuesta|entrevista|visita|telefono
    fecha_contacto  = models.DateField(null=True, blank=True)
    responsable     = models.CharField(max_length=120, blank=True)
    observaciones   = models.TextField(blank=True)
```

> La **respuesta** de terreno NO se modela aquí: se usa `encuestas.RegistroEncuesta` (ligado a `Empresa`).
> El avance se obtiene cruzando `MuestraRubroComuna` (planificado) con `RegistroEncuesta` (logrado).

---

## 5. Qué muestra el dashboard (4 niveles)

1. **Regional:** universo, muestra estimada, contactos, encuestas completas, entrevistas, visitas, tasa de respuesta, cobertura territorial.
2. **Por rubro:** universo, muestra estimada, comunas con presencia vs con respuesta, completas, **brecha**, estado.
3. **Por comuna:** rubros presentes, cuota, logradas, **brecha comunal**, observación territorial.
4. **Por empresa:** estado de contacto, instrumento, fecha, responsable.

**Brecha = cuota planificada − respuestas logradas.** Todo se grafica en **Flourish** (§13 arquitectura).

---

## 6. Alimentación desde el SII (lo que pediste)

La metodología **se liga a la base SII** que quedará disponible:

```
Base SII 2024 (transversal)  →  UniversoEmpresarial (rubro CIIU × comuna)
   →  DisenoMuestral (n por rubro)  →  MuestraRubroComuna (cuotas por comuna)
   →  define a quién encuestar  →  encuestas (nativas) registran respuestas
   →  dashboard de avance y brechas (Flourish)
```

**Formato de carga inicial** (CSV del SII procesado):

```csv
rubro_ciiu,rubro_nombre,comuna,universo_empresas,muestra_estimada,fuente,periodo
A,Agricultura ganadería silvicultura y pesca,Coyhaique,623,76,SII,2024
A,Agricultura ganadería silvicultura y pesca,Aysén,277,34,SII,2024
```

> Cuando subas la base SII, la cargo en `UniversoEmpresarial` y disparo el cálculo de muestra.

---

## 7. Datos semilla del informe (referencia)

**Universo y muestra por rubro CIIU (región):**

| CIIU | Universo N | Muestra n |
|---|---:|---:|
| G Comercio | 3.278 | 166 |
| I Alojamiento y comidas (turismo) | 1.416 | 158 |
| A Agro+silvic+pesca | 1.293 | 157 |
| H Transporte | 1.226 | 156 |
| F Construcción | 1.220 | 156 |
| C Manufactura | 1.053 | 153 |
| **Total principales** | **10.486** | **946** |

**Distribución comunal (extracto, empresas a encuestar):**

| Comuna | A | I | H | B(minería) |
|---|---:|---:|---:|---:|
| Coyhaique | 76 | 59 | 83 | 11 |
| Aysén | 34 | 26 | 39 | 6 |
| Cisnes | 16 | 21 | 11 | 1 |
| Chile Chico | 8 | 12 | 7 | 3 |
| Río Ibáñez | 10 | 17 | 6 | 1 |
| Cochrane | 7 | 11 | 5 | 1 |
| Guaitecas | 2 | 3 | 2 | 0 |
| Lago Verde | 3 | 2 | 1 | 1 |
| O'Higgins | 1 | 3 | 1 | 0 |
| Tortel | 0 | 4 | 1 | 0 |

---

## 8. Pendientes

- Confirmar el puente **CIIU ↔ rubro** (§2): muestreo a nivel CIIU, generación a nivel rubro fino.
- Recibir la **base SII** procesada (CSV §6) para poblar `UniversoEmpresarial`.
- Definir reglas de "rubro relevante" para la cobertura mínima (§3).
