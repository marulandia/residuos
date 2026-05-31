# 🗃️ Fuentes transversales

Bases regionales que **cruzan todos los rubros**. Se cargan una vez (cada una en su subcarpeta con
`ficha.yaml`, `transversal: true`) y la plataforma las usa para conciliar declaraciones, ubicar
actores y construir índices de proyección.

| Subcarpeta sugerida | Fuente | Uso principal |
|---|---|---|
| `sinader_2024/` | **SINADER** | declaración formal de residuos (todos los rubros) |
| `sidrep_2024/` | **SIDREP** | declaración de residuos peligrosos (RESPEL) |
| `licitaciones_2024/` | **LICITACIONES** (Mercado Público) | actividad/contratos públicos |
| `snifa_2024/` | **SNIFA** (SMA) | fiscalización ambiental, RCA asociadas |
| `sea_2024/` | **SEA** | proyectos en evaluación ambiental |
| `censo_ine_2017/` | **CENSO INE** (poblacional) | población/territorio (base para RSAD) — *no* el censo agropecuario |
| `sii_empresas_2024/` | **SII** | universo de empresas por comuna y rubro (base del muestreo) |
| `ine_estadisticas/` | **INE** | estadísticas sectoriales (empleo, producción, etc.) |
| `bcentral_pib/` | **Banco Central** | PIB regional/sectorial (driver de proyección) |

> El **Censo agropecuario** NO va aquí: es multi-rubro (agrícola + ganadero), se carga en su rubro
> y se declara su uso por rubro vía la tabla de `UsoFuente` (Opción B).

**Columnas mínimas:** `comuna`, `rubro` (si aplica), el indicador o `toneladas`, `año`.
Estas fuentes alimentan `metodo=DECLARADA` y los modelos `IndiceRegional`.
