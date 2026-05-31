# 🏗️ CONSTRUCCIÓN (RCD)

Subrubros: **construcción residencial, no residencial, obra pública (MOP)**.
Tipo de residuo: **RCD** (clases NCh3562 A–D + homologación LER).

> **Modelo de cálculo replicado y verificado** en [../../MODELO_RCD.md](../../MODELO_RCD.md)
> (`apps/calculo/` reproduce las cifras del informe). Subir cada base en su subcarpeta con `ficha.yaml`:
> `permisos_edificacion_ine/`, `censo_materialidad/`, `contratos_mop/`, `plan_rcd_mop_ord331/`,
> `sinader/`, `sidrep/`, `campana_verano/`, `sii_empresas/`, `series_inacor/`.

## Archivos esperados

| Archivo | Rol | Columnas sugeridas |
|---|---|---|
| `construccion_2024_variables.xlsx` | VP (actividad) | `comuna`, `tipo_obra` (residencial/no_residencial/obra_publica), `superficie_m2`, `monto_mop_$mm`, `nº_contratos` |
| `construccion_2024_residuos.xlsx` | generación | `comuna`, `nombre_obra`, `clase_a_ton`, `clase_b_ton`, `clase_c_ton`, `clase_d_ton`, `recic_pct`, `df_pct` |
| `construccion_2024_declarado.xlsx` | declaración | `comuna`, `fuente` (SINADER/SIDREP/MOP-DGOP), `toneladas` |
| `construccion_2024_terreno.xlsx` | campaña | `comuna`, `sitio`, `material`, `kg`, `origen` (particular/municipal) |

## Factores conocidos del informe (se cargan como configuración, no en el Excel)

| Segmento | Factor | Valor |
|---|---|---|
| Residencial | m³/m² | 0,274 |
| No residencial | m³/m² | 0,260 |
| Ampliaciones | m³/m² | 0,17 |
| Obra pública MOP | ton/$MM | 3,03 central · 3,67 sensib. alta |
| Hormigón/mortero | kg/m² | 6,0 |
| Madera | kg/m² | 6,0 |
| Cerámica/ladrillo | kg/m² | 2,2 |
| Yeso/volcanita | kg/m² | 1,8 |

**Índice de proyección:** INACOR-proxy (superficie autorizada, ejecución MOP, ocupados construcción).
**Línea base 2024:** 175.915 ton/año (edificación estimada + MOP declarado).
