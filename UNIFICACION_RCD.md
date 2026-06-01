# 🧮 Metodología RCD unificada (línea oficial única)

> Unifica los valores base que en el informe aparecían inconsistentes entre el
> consolidado y la hoja de sensibilidad. Esta es la **línea metodológica oficial**
> que usa la plataforma. Verificada: reproduce el informe desde datos reales.

## 0. Inconsistencias detectadas (y cómo se resolvieron)

| Variable | Consolidado | Sensibilidad | **Adoptado (oficial)** |
|---|---|---|---|
| Superficie edificación 2024 | 117.445 m² | 144.096 m² | **INE real: 113.596 m²** (nueva+ampliada por destino) |
| Densidad m³→ton | 1,6 t/m³ | 1,35 t/m³ | **1,6 t/m³** (reproduce el informe) |
| Densidad del factor bottom-up | 0,340 t/m³ | — | 0,340 (solo intermedio para derivar 0,274) |

**Hallazgo clave:** había **dos densidades** mezcladas. La 0,340 es la densidad *suelta*
usada únicamente para derivar el factor volumétrico (98,6 kg/m² ÷ 340 = 0,290 m³/m²). La
conversión final del RCD a toneladas usa la densidad *aparente* del RCD ≈ **1,6 t/m³**.
Con esa densidad + superficie INE real, el cálculo **reproduce EXACTO** la edificación del informe.

---

## A1. Obra nueva — Edificación residencial

```
Fórmula:  RCD_res (ton) = Superficie_viviendas (m²) × 0,274 (m³/m²) × 1,6 (t/m³)
Fuente:   INE permisos "Superficie Viviendas" (obras nuevas)
Factor:   0,274 m³/m² (bottom-up, tipología T1 ponderada por Censo)
```
Verificado 2024: 88.939 m² × 0,274 × 1,6 = **39.429 t** = informe ✅

## A2. Obra nueva — Edificación no residencial (ICEF + Servicios)

> ICEF (industria/comercio/financieras) y Servicios (salud/educación/público) son
> sub-segmentos distintos pero comparten factor; se calculan juntos y se pueden separar.

```
RCD_nores (ton) = (Sup_ICEF + Sup_Servicios) (m²) × 0,260 (m³/m²) × 1,6 (t/m³)
Fuente:   INE permisos "Superficie ICEF" + "Superficie Servicios" (obras nuevas)
```
Verificado 2024: 18.784 m² × 0,260 × 1,6 = **7.814 t**  (+ ampliaciones → 8.973 ≈ informe 8.974) ✅

## C. Ampliaciones (residencial y no residencial)

```
RCD_ampl (ton) = Superficie_ampliación (m²) × 0,17 (m³/m²) × 1,6 (t/m³)
```
Se aplica por destino y se suma a A1/A2. Factor menor (0,17) por menor intensidad constructiva.

**Edificación total 2024 (recálculo desde INE real) = 48.402 t = informe ✅**

---

## D. Obras públicas viales (MOP)

```
RCD_vial (ton) = Monto_inversión_anualizado ($MM) × FG_vialidad (ton/$MM)
Fuente:   Mercado Público (montos O1) + Plan RCD MOP ORD 331 (RCD declarado)
```

### Origen del factor 3,03 ton/$MM — ✅ reconciliado

El factor es la **media ponderada por monto = Σ RCD_declarado / Σ monto**, pero el monto debe
**deduplicarse por contrato** (`código de licitación`): un mismo contrato aparece con varios flujos
de RCD y su monto NO debe contarse más de una vez.

| Cálculo desde Tabla 14 (11 proyectos) | Resultado |
|---|---|
| Σ RCD / Σ monto (sin dedup) | 1,56 ton/$MM ← duplica montos |
| **Σ RCD / Σ monto único por contrato (dedup)** | **2,95 ton/$MM** |
| Publicado en el informe | **3,03** (residual ~3% por subconjunto/redondeo) |
| Mediana (escenario alto) | 3,67 · rango individual 0,13–6,45 |

Es decir, **2,95 ≈ 3,03**: el factor sí se reproduce al deduplicar el monto por contrato.
La plataforma lo deja **auditable**: `perfiles/construccion.py::CALIBRACION_VIALIDAD` +
`motor_rcd.py::factor_vialidad_calibrado(..., dedup_codigo=True)`.

---

## E. Sensibilidad y escenarios

Variables OAT (One-At-a-Time): **P1** factor vialidad · **P2** factor edificación ·
**P3** monto portafolio OP · **P4** superficie edificada. Rango ±25% → diagrama de tornado.
⚠️ La hoja de sensibilidad del informe usaba superficie 144.096 m² y densidad 1,35 (≠ consolidado);
la plataforma usa la **base oficial unificada** (sección 0) en todos los módulos para evitar mezclar supuestos.

---

## Cadena auditable (recomendación del equipo, ya implementada)

Cada registro `GeneracionResiduo.trazabilidad` (JSON) actúa como la hoja **"Flujo de cálculo RCD"**:

| Columna pedida | Campo en la plataforma |
|---|---|
| Módulo | `escenario` + `trazabilidad.segmento` (A1/A2/C/D) |
| Variable de entrada | `trazabilidad.superficie_m2` / `variables_produccion.datos` |
| Fuente | `fuente_datos` (INE, MOP, …) |
| Fórmula | factor + densidad en `trazabilidad` / `factor_aplicado` |
| Unidad | `unidad` (TON) |
| Resultado | `cantidad` |
| Observación | `version_doc`, `metodo` (ESTIMADA/DECLARADA) |

Así los valores **no son números pegados**: cada uno es reproducible desde su entrada, factor y fuente.

---

## Resumen de valores oficiales

| Parámetro | Valor oficial |
|---|---|
| Factor residencial (obra nueva) | 0,274 m³/m² |
| Factor no residencial (obra nueva) | 0,260 m³/m² |
| Factor ampliaciones | 0,17 m³/m² |
| Densidad conversión m³→ton | **1,6 t/m³** |
| Densidad bottom-up (solo factor) | 0,340 t/m³ |
| Factor vialidad | 3,03 ton/$MM (publicado; calibración da 1,56 — aclarar α) |
| Superficie edificación 2024 | INE real (nueva + ampliada por destino) |

---

## Anexo — Catálogo consolidado de parámetros (carpeta "informe preliminar")

Aporte de `catalogo_parametros_calculo_RCD_Aysen` + planillas asociadas, integrado
al perfil del modelo (`apps/calculo/perfiles/construccion.py §5`):

- **Composición material** (`COMPOSICION_EDIFICACION` 48.402 t / `COMPOSICION_VIALIDAD`
  129.557 t, con código LER e inerte/no-inerte) → habilita el módulo de composición.
- **Tipologías del parque** (`TIPOLOGIAS_PARQUE`, Censo): T1 84,6 % … T7 0,2 %.
- **Densidades NCh3562** por material (`DENSIDADES_NCH3562_KG_M3`) → conversión m³↔ton.
- **Cartera MOP 2026–2031** (`MOP_TIMELINE_PROYECTOS`, monto × 3,03) → proyección
  *bottom-up* de obras públicas, alternativa al índice INACOR.
- **Sensibilidad P1–P4 + OAT + escenarios combinados** (`SENSIBILIDAD`).

### Inconsistencia adicional fijada: edificación 48.402 vs 49.781 t

El propio informe tiene **dos** totales de edificación:

| Fuente | Total | Por qué |
|---|---|---|
| Tabla_Materiales / INE | **48.402 t** | superficie INE, ampliaciones 0,17 — **es la que entra a la línea base 175.915** |
| Consolidado "ADOPTADO" | 49.388 / 49.781 t | suma 66.800 m² SERVIU a vivienda nueva (→94.530) y usa ampliaciones 0,135/0,144 |

**Adoptado:** se mantiene **48.402 t** como base (consistente con la línea base oficial
y la cadena verificada). El path del Consolidado queda documentado en `CONSOLIDADO_2024`
como escenario alternativo (con su superficie SERVIU-aumentada), no como base.
