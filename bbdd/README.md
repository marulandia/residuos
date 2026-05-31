# 📂 BBDD — Carpeta de carga de información

Aquí se sube la información cruda que alimenta el dashboard. La estructura es **genérica**:
cada rubro tiene su carpeta, pero **todas siguen el mismo convenio de archivos**.
Ver el diseño completo en [`../ARQUITECTURA_GENERICA.md`](../ARQUITECTURA_GENERICA.md).

> **Modo de carga inicial:** la primera vez se **recalcula todo** desde estos Excel.
> Después, solo se vuelve a subir un archivo cuando hay **información nueva**.

---

## 1. Unidad de carga: la BASE DE DATOS (una subcarpeta con ficha)

Un rubro tiene **muchas bases de datos** (CONAF, INE, ODEPA, SII, SINADER…). Cada una se sube
en **su propia subcarpeta**, que contiene **una ficha + su(s) archivo(s)**:

```
{RUBRO}/{base_de_datos}/
        ├── ficha.yaml        ← OBLIGATORIA (caracterización + linaje). Ver _PLANTILLA_ficha.yaml
        └── <archivo(s)>.xlsx
```

Ejemplo:

```
AGROPECUARIO/
├── catastro_forestal_conaf_2024/
│   ├── ficha.yaml
│   └── catastro_forestal.xlsx
├── censo_agropecuario_ine_2021/
│   ├── ficha.yaml
│   └── censo.xlsx
└── masa_ganadera_odepa_2024/
    ├── ficha.yaml
    └── masa_ganadera.xlsx
```

### Roles (se declaran en la ficha, campo `rol`)

| Rol | Qué contiene | Obligatorio |
|---|---|---|
| `variables` | **Producción / actividad base (VP)** — m³, m², $MM, cabezas, desembarque… | ✅ sí (para recalcular) |
| `residuos` | **Generación medida o estimada** — toneladas por clasificación + % destino | recomendado |
| `declarado` | **Declaración formal** — SINADER / SIDREP / MOP-DGOP | opcional |
| `terreno` | **Medición en terreno** — campañas (kg por sitio, composición, origen) | opcional |

> La **ficha es la fuente de verdad** del rol, rubro, subrubro y mapeo de columnas.
> El nombre del archivo es secundario (sugerido: `{subrubro}_{año}_{rol}.xlsx`).

---

## 2. Reglas que TODO Excel debe cumplir

1. **Columna de territorio:** debe existir `localidad` **o** `comuna`. Sin territorio, el dato no se puede ubicar.
2. **Una fila = una unidad de medición** (un predio, una empresa, una obra, un sitio).
3. **Una sola tabla por hoja**, con encabezados en la primera fila (sin celdas combinadas ni títulos arriba).
4. **Unidades explícitas** en el nombre de la columna cuando aplique: `_ton`, `_m3`, `_kg`, `_pct`, `_$mm`.
5. Los **nombres de columna pueden ser distintos en cada rubro** — eso se resuelve en el mapeo. Lo único fijo es lo de arriba.

---

## 2b. Ficha de caracterización (obligatoria por base)

Cada base de datos debe traer un `ficha.yaml` (copiar de [`_PLANTILLA_ficha.yaml`](_PLANTILLA_ficha.yaml)). Documenta:

- **Identidad:** título, institución, descripción, período, cobertura.
- **Diccionario de campos:** cada columna con descripción, unidad, tipo y `rol_columna` (territorio/variable/cantidad/destino…).
- **Linaje:** qué variable alimenta qué ecuación (`estimacion`/`calendario`/`proyeccion`) y con qué factor/índice.
- **Calidad y gobernanza:** confiabilidad, limitaciones, supuestos, licencia/confidencialidad.
- **Control:** responsable, fecha de carga, `estado_uso`.

A partir de las fichas + el linaje real, la plataforma genera la
**recopilación de las bases efectivamente utilizadas en los modelos** (qué base alimentó qué cifra).
"Efectivamente utilizada" lo confirma el linaje (que una cifra oficial se trace hasta la base),
no solo lo declarado en la ficha.

---

## 3. Estructura de carpetas

**11 rubros** (uno por carpeta):

| Carpeta | Rubro | Residuo principal |
|---|---|---|
| `AGRICOLA/` | agrícola | RSI |
| `GANADERO/` | ganadero | RSI |
| `SILVICOLA_FORESTAL/` | silvícola / forestal | RSI |
| `PESCA/` | pesca extractiva | RSI |
| `ACUICULTURA/` | acuicultura | RSI |
| `TURISMO/` | turismo | RSAD |
| `COMERCIO/` | comercio | RSAD |
| `TRANSPORTE/` | transporte | RSI / RESPEL |
| `CONSTRUCCION/` | construcción (residencial, no residencial, obra pública) | RCD |
| `MINERIA/` | minería | RSI / RESPEL |
| `MANUFACTURA/` | manufactura | RSI industrial |
| `GESTORES/` | gestores de residuos (reciben/valorizan, no generan) | destinos REC/VAL/DF |
| `_FUENTES_TRANSVERSALES/` | SINADER, SIDREP, LICITACIONES, SNIFA, SEA, CENSO INE, SII, INE, Banco Central (PIB) | — |

> **Pendiente:** rubro **energético** — existe un formulario en Drive pero no está confirmado como rubro; sin carpeta por ahora.

Cada carpeta tiene su propio `README.md` con las columnas esperadas para ese rubro.

---

## 4. Año base y horizonte

- **Año base:** 2024.
- **Horizonte de proyección:** **2044** (confirmado).

---

## 5. Qué pasa después de subir

1. La plataforma lee el archivo según su **rol** y su **rubro**.
2. Aplica el **mapeo declarativo** (traduce las columnas crudas al modelo).
3. **Recalcula** la generación con `Generación = VP × FG` (factores cargados como configuración).
4. **Concilia** contra lo declarado/medido y marca divergencias.
5. Actualiza generación → indicadores → proyección, en cascada.
