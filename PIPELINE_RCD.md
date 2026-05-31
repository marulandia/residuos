# 🔄 Pipeline de ingesta RCD — del archivo al modelo

> Cómo cada archivo de `bbdd/CONSTRUCCION/` entra al modelo de estimación/proyección.
> Resultado del estudio detallado de los archivos (perfilados uno a uno).

## 1. Proceso obligatorio por archivo (lectura → análisis → modelo)

Todo archivo nuevo pasa por:
```
python manage.py analizar_fuente "<ruta>"
```
1. **LECTURA** — `perfilador.py` detecta hojas, **fila de encabezado** (auto), columnas, filas, muestra.
2. **ANÁLISIS** — lo clasifica contra `registro_fuentes.py` (rol + ecuación).
3. **MODELO** — informa a qué alimenta y las reglas de dedup/cruce. Si no está registrado, entrega el perfil para mapearlo.

Componentes: [apps/importacion/perfilador.py](apps/importacion/perfilador.py) ·
[apps/importacion/registro_fuentes.py](apps/importacion/registro_fuentes.py) ·
[apps/importacion/management/commands/analizar_fuente.py](apps/importacion/management/commands/analizar_fuente.py)

## 2. Mapa fuente → modelo (RCD)

| Fuente (archivo) | Rol | Ecuación | Alimenta | Header |
|---|---|---|---|---|
| INE permisos obras-nuevas | variables | estimación edificación | `superficie_m2` resid/no-resid | fila 2 (auto) |
| INE permisos ampliaciones | variables | estimación edificación | `superficie_ampliacion_m2` (×0,17) | fila 2 |
| Censo materialidad (10) | parámetro | factor bottom-up | pesos tipologías T1–T5 → 0,274 | 0 |
| Mercado Público O1 (7 hojas) | variables | estimación obras públicas | monto × 3,03 + calibra factor | 0 |
| plan_rcd ORD 331 | **declarado** | declaración | `GeneracionResiduo` DECLARADA (130.779 t) | 0 |
| Proyectos MOP (.xlsx) | cartera | estimación OP | portafolio activo 2024 | 0 |
| Ejecución presupuestaria MOP (11) | serie | proyección | inversión MOP → INACOR-proxy X2 | auto |
| INACOR oficial / Anuario MINVU | validación | — | contraste (NO sumar) | auto |
| Déficit habitacional | parámetro | demanda | escenario crecimiento parque | auto |
| instrumentos.csv / PIB | contexto | — | contexto territorial/macro | — |

Columnas reales descubiertas (INE obras nuevas): `Año, Mes, Edificación Total, Número de viviendas,
Superficie Viviendas, Superficie ICEF, Superficie Servicios` → **vivienda = residencial**;
**ICEF + Servicios = no residencial**.

## 3. Regla anti-doble-conteo (clave)

Las **4 fuentes MOP** se cruzan por **`Código BIP`** y cumplen roles distintos:
- estimación OP = `Mercado Público` (monto × factor)  **o**  declaración = `plan_rcd` — **nunca se suman**, se comparan (brecha 27.400 t / 18 %).
- `Ejecución presupuestaria` → solo serie del índice (proyección), no es generación.
- `Proyectos MOP` → identifica el portafolio activo (qué contratos están vigentes).

Edificación: **INE es primario**; `Anuario MINVU` solo valida (no se suma).

## 4. Estado y siguiente paso

✅ Capa de **análisis** lista y verificada (header auto-detect funcionando sobre el formato INE).
▶️ Siguiente: **importadores** que leen INE/MOP/plan_rcd, filtran Aysén+CIIU, **recalculan por comuna**
y persisten un `Escenario` (reusando el motor verificado), reproduciendo la entrada/salida del informe.
