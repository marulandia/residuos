# 👥 Módulo "Universo de Actores" — dashboard de construcción

> Catastro integrado de actores del sector construcción (Aysén): identifica, perfila,
> prioriza y selecciona empresas/contratistas/entidades para encuestas, entrevistas y visitas.
> Implementa el spec `actores_RCD_dashboard_perfilamiento.md` y sus mockups.

## 1. Estado: backend implementado y verificado ✅
`python manage.py actores_demo` arma el catastro, calcula priorización y muestra KPIs + ranking
(estructura idéntica a los mockups). Cuando lleguen las bases reales, el importador puebla estas tablas.

## 2. Modelo de datos (app `empresas`)
- **`Empresa`** = actor único (dedup por **RUT**): razón social, comuna, tipo_actor, subrubro CIIU,
  `potencial_rcd`, `estado_actor`, `nivel_trazabilidad`, contacto, seguimiento de terreno.
- **`ActorFuente`** = presencia por fuente (SII, MINVU, MOP, Mercado Público, SINADER, SIDREP…) →
  multipresencia = mayor trazabilidad. Llave `(empresa, fuente)`.
- **`ActorContrato`** = obras/contratos adjudicados (Mercado Público/MOP): tipo_obra, comuna, monto, potencial.
- **`PriorizacionActor`** = puntajes por criterio + total + prioridad + recomendación.
- `GeneracionResiduo.empresa` (FK) = declaraciones SINADER/SIDREP a nivel de actor.

## 3. Motor de priorización ([priorizacion.py](apps/empresas/priorizacion.py))
Fórmula del spec (§13):
```
puntaje = 0.25·contratos + 0.25·potencial_rcd + 0.15·monto + 0.10·formalidad(MOP/MINVU)
        + 0.10·declaracion(SINADER/SIDREP) + 0.10·territorial + 0.05·contactabilidad
```
Umbrales: ≥80 ALTA (encuestar) · 60-79 MEDIA (entrevistar) · 40-59 BAJA (monitorear) · <40 REFERENCIAL.
Marca **brecha de trazabilidad**: alto potencial + sin declaración → prioritario.

## 4. Niveles de actor (no mezclar, como exige el spec)
| Nivel | Qué es | Fuente | KPI |
|---|---|---|---|
| Universo estadístico | total del rubro | SII agregado | 1.220 empresas |
| Universo nominal | actores con RUT | SII nominal | 736 registros |
| Universo operativo | con contrato/declaración/habilitación | MOP, Mercado Público, SINADER… | 96 O1, 35 MOP, 29 MINVU, 7 SINADER |

## 5. Vistas del dashboard (frontend, pendiente)
Resumen · Perfilamiento (filtros + tabla + ficha + ranking) · Obras públicas · Edificación ·
Trazabilidad · Selección de muestra. KPIs, filtros, ficha lateral y exportables según mockups.
El backend ya entrega los datos; la capa visual se embebe en Flourish / consume la API.

## 6. Cruce con generación e ingesta
- `ActorContrato` ↔ obras públicas (mismo `Código BIP` que el pipeline de generación, ver [PIPELINE_RCD.md](PIPELINE_RCD.md)).
- Las fuentes (SII `PUB_*.xlsb`, MOP, Mercado Público, SINADER/SIDREP de `_FUENTES_TRANSVERSALES`) se
  ingestan filtrando Aysén + CIIU F y se deduplican por RUT → `Empresa` + `ActorFuente`.

## 7. Pendiente
Importador real de actores (SII nominal + MOP + Mercado Público + SINADER) → poblar el catastro;
API + frontend de las 6 vistas.
