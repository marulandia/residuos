# 🏗️ Modelo RCD (Construcción) — replicado y verificado

> Replica el informe *Caracterización RCD, campaña verano, región de Aysén* (Etapa 4).
> El motor de cálculo está implementado y **reproduce las cifras oficiales del informe**
> (ver `apps/calculo/verificar_rcd.py`). Spec funcional del dashboard y modelo de datos:
> `README_dashboard_RCD.md` e `interaccion_bases_datos_RCD.md` (aportados por el equipo).

---

## 1. Estado: motor verificado ✅

`python3 apps/calculo/verificar_rcd.py` confirma, calculando desde los primitivos:

| Resultado | Motor | Informe |
|---|--:|--:|
| Factor másico T1 | 98,6 kg/m² | 98,6 |
| Factor volumétrico T1 | 0,290 m³/m² | 0,290 |
| **Factor regional ponderado** | **0,274 m³/m²** | 0,274 |
| RCD obras públicas portafolio | 154.908 ton | 154.908 |
| **Línea base mixta 2024** | **175.915 ton** | 175.915 |
| Estimación integrada 2024 | 205.310 ton | 205.310 |
| Brecha MOP | 27.396 ton (17,7%) | 27.400 (18%) |
| Declaración formal total | 131.139 ton | 131.139 |
| **Proyección 2044** | **409.576 ton/año** | 409.576 |

Archivos: [perfiles/construccion.py](apps/calculo/perfiles/construccion.py) (parámetros) ·
[motor_rcd.py](apps/calculo/motor_rcd.py) (funciones) · [verificar_rcd.py](apps/calculo/verificar_rcd.py).

---

## 2. Entrada de información (qué se carga, de dónde)

Cada base es una subcarpeta en `bbdd/CONSTRUCCION/` con su `ficha.yaml` (Opción B).
Mapea 1:1 con las "tablas de entrada" de `interaccion_bases_datos_RCD.md`:

| Base de datos | Fuente | Alimenta el cálculo de | Tabla destino |
|---|---|---|---|
| Permisos de edificación (superficie m² por destino) | INE | edificación residencial / no residencial / ampliaciones | `permisos_edificacion` |
| Censo 2024 — materialidad de viviendas | INE | factor bottom-up (tipologías) | `materialidad_censo` |
| Contratos / portafolio MOP (monto $MM) | MOP-DGOP / Mercado Público | obras públicas | `contratos_mop` |
| Plan de gestión RCD MOP (ORD 331) | MOP-DGOP | MOP declarado | `declaraciones_residuos` |
| SINADER / SIDREP | RETC / MINSAL | declaración formal, brecha | `declaraciones_residuos` |
| Campaña de terreno (kg por sitio) | levantamiento propio | composición observada | `campanias_terreno` |
| Universo empresarial | SII | actores, muestreo | `empresas` |
| Series INACOR-proxy (permisos, MOP, ocupados, PIB) | INE / BCCh / SENCE | proyección | `param_inacor` |

**Convenio de etiqueta (clave metodológica):** cada cifra de generación se guarda como
`ESTIMADA` | `DECLARADA` | `MEDIDA_TERRENO` (no se mezclan), con su `fuente_datos` y `version_doc`.

---

## 3. Cálculo de los factores de generación (cascada)

```
A. FACTOR EDIFICACIÓN (bottom-up, desde Censo)
   materiales (kg/m² × % descarte) → fₘ por tipología (kg/m²)
   fₘ / densidad → factor volumétrico (m³/m²)
   Σ factorᵢ × peso_censalᵢ → FACTOR REGIONAL = 0,274 m³/m²

B. ESTIMACIÓN
   RCD_edificación = superficie_m² × factor_m³/m² × densidad_ton/m³
   RCD_obras_públicas = inversión_MOP_$MM × 3,03 ton/$MM

C. LÍNEA BASE MIXTA 2024
   = edificación ESTIMADA + obras públicas DECLARADAS = 175.915 ton

D. BRECHA = estimado − declarado   (MOP: 27.400 ton, 18%)

E. PROYECCIÓN 2024–2044
   RCD_año = línea_base × (INACOR_proxy_año / INACOR_proxy_2024)
   INACOR_proxy = 0,25·permisos + 0,50·MOP + 0,25·ocupados   (base 2019=100)
```

**Parámetros editables** (los del dashboard, mockup "Modelo de generación"): factor nacional
0,260 · factor Aysén 0,274 · factor censo 0,290 · obras públicas 3,03 (2,27–3,79) · ampliaciones
0,17 · ajuste regional α 0,5 · densidad 0,340 ton/m³. Cambiarlos **recalcula y guarda un escenario
nuevo**, no sobrescribe la línea base.

---

## 4. Interacción de bases de datos → dashboard

Se adopta el modelo relacional de `interaccion_bases_datos_RCD.md` (tablas dimensión + hecho +
parámetros/escenarios) y los 10 módulos de `README_dashboard_RCD.md`:
Resumen ejecutivo · Modelo de generación · Edificación · Obras públicas · Declaración vs estimación ·
Campañas de terreno · Proyección · Datos y fuentes · Supuestos/metodología · Reportes.

Reconciliación con la arquitectura genérica del proyecto:
- **Backend de cálculo = Python** (este motor) — coincide con [ARQUITECTURA_GENERICA.md](ARQUITECTURA_GENERICA.md) §5.
- **Visualización = Flourish** (§13) — los gráficos de los mockups se publican en Flourish y se
  embeben; el backend solo entrega los datasets vía `api/`.
- **Trazabilidad** = `FuenteDatos`/`UsoFuente` (§4.5) — equivale a las tablas `fuentes`/`log_calculos`.

---

## 5. Pendiente para reproducir edificación desde m² (no solo el total)

El motor reproduce los **totales** del informe. Para recomputar la edificación **desde la superficie
autorizada** (y no usar el total ya calculado) falta:
1. Cargar `permisos_edificacion` (INE) con superficie m² por **destino** (vivienda / ICEF / servicios)
   y tipo de obra (nueva / ampliación), 2024.
2. Resolver una **ambigüedad de unidades del informe**: la edificación se reporta en "ton" pero el
   factor es m³/m²; hay que fijar la densidad efectiva por tipología al convertir (el informe mezcla
   m³ y ton en algunas tablas). Se calibra con el dato de superficie real al cargarlo.

Con esos dos insumos, el módulo Edificación recalcula por comuna/destino, no solo el agregado.
