# 🏗️ Arquitectura Genérica — Dashboard de Residuos Aysén

> **Documento maestro / fuente de verdad única.**
> Unifica y reemplaza a `ARQUITECTURA_CORREGIDA_RUBRO.md` y `RESUMEN_ARQUITECTURA_CORREGIDA.md`.
> Validado contra dos informes reales y muy distintos: **RCD (construcción)** y **RSI (silvoagropecuario + pesca/acuicultura)**.

---

## 1. Principios rectores

1. **Genérico y guiado por datos.** Un rubro nuevo entra **sin escribir código**: una carpeta + filas de configuración (mapeo, factores, índice). La diferencia entre rubros vive en *datos/config*, nunca en clases de Python.
2. **Híbrido almacenar + recalcular.**
   - **Almacenar siempre** la cifra oficial del informe como fuente de verdad (con su versión y fuente).
   - **Recalcular** donde haya datos crudos + factores, para *validar* y *proyectar*.
   - **Conciliar**: cuando dos cifras describen lo mismo, marcar la divergencia en vez de elegir a ciegas.
3. **Una sola tabla de hechos.** Toda "cifra de generación" es un hecho calificado por dimensiones (método, escenario, ajuste, fuente, versión, temporalidad, territorio), no un número suelto.
4. **El motor de estimación es una sola fórmula:** `Generación = VP × FG` (Variable Productiva × Factor de Generación). Lo confirmado por ambos rubros.

---

## 2. La fórmula que unifica todos los rubros

El informe RSI lo declara explícito (`RSI = VP × FG`) y RCD es lo mismo con otro vocabulario:

| Rubro | Variable Productiva (VP) | Factor (FG) | Resultado |
|---|---|---|---|
| RCD residencial | superficie autorizada (m²) | 0,274 m³/m² | m³ → ton |
| RCD obra pública | inversión MOP ($MM) | 3,03 ton/$MM | ton |
| RSI silvícola | volumen aserrío (m³) | factor por subproducto | m³ → ton |
| RSI ganadero | nº cabezas | factor estiércol/cabeza | ton (teórico) |
| RSI pesca | desembarque (ton) | factor por especie/flota | ton |
| RSI acuicultura | producción / infraestructura | factor por flujo | ton |

**Implicación:** el motor de cálculo es genérico. Lo que cambia entre rubros (cuál es la VP, cuál es el FG, qué índice proyecta) está en configuración.

---

## 3. Estructura de carpetas

### 3.1 Capa A — BBDD externa (ENTRADA, archivos crudos)

Vive fuera del código (`/flourish_dashboard/bbdd/`). Cada rubro tiene **el mismo esqueleto de roles** aunque los Excel sean totalmente distintos:

Un rubro tiene **muchas bases de datos**; cada una es una **subcarpeta con su ficha + archivo(s)**:

```
/flourish_dashboard/bbdd/
├── CONSTRUCCION/
│   ├── permisos_edificacion_ine_2024/
│   │   ├── ficha.yaml
│   │   └── permisos.xlsx
│   └── portafolio_mop_2024/
│       ├── ficha.yaml
│       └── contratos_mop.xlsx
├── AGROPECUARIO/
│   ├── catastro_forestal_conaf_2024/   {ficha.yaml + catastro.xlsx}
│   ├── censo_agropecuario_ine_2021/    {ficha.yaml + censo.xlsx}
│   └── masa_ganadera_odepa_2024/       {ficha.yaml + masa.xlsx}
├── PESCA_ACUICULTURA/  ├── MINERIA/  ├── TURISMO/  └── _FUENTES_TRANSVERSALES/
```

**Roles (declarados en la ficha, campo `rol`):**
| Rol | Va a |
|---|---|
| `variables` | `VariablesProduccion` |
| `residuos` | `GeneracionResiduo` (metodo=ESTIMADA/MEDIDA) |
| `declarado` | `GeneracionResiduo` (metodo=DECLARADA) |
| `terreno` | `GeneracionResiduo` (metodo=MEDIDA_TERRENO) |

**Cada base de datos = una subcarpeta + `ficha.yaml` obligatoria** (caracterización + linaje, ver §4.5).
**Única exigencia a cualquier Excel:** (a) columna de territorio (localidad/comuna), (b) una fila = una unidad de medición. Nombres/cantidad/unidad de las demás columnas se resuelven por la **ficha + el mapeo declarativo** (§6).

### 3.2 Capa B — Módulos Django (CÓDIGO, por función, no por rubro)

```
deashboard/
├── manage.py · requirements.txt
├── config/settings/{base,dev,prod}.py
└── apps/
    ├── core/          Rubro, Peligrosidad, TipoResiduo, ClasificacionResiduo, Campana
    ├── territorio/    Region → Comuna → Localidad
    ├── catalogo/      Factor, IndiceRegional, CalendarioGeneracion, DensidadMaterial, MapeoRubro
    ├── importacion/   ImportadorGenerico + registro/errores
    ├── generacion/    VariablesProduccion, GeneracionResiduo (tabla de hechos)
    ├── calculo/       motor VP×FG, manejabilidad, conciliación (servicios, no modelos)
    ├── proyecciones/  Proyeccion (línea base × índice)
    ├── indicadores/   ValorIndicador (TDR 4.x)
    ├── empresas/      Empresa (universo SII; usada por encuestas y muestreo)
    ├── encuestas/     TipoEncuesta, Pregunta, Registro, Respuesta (Google Forms) — §11 / ENCUESTAS_MODELO.md
    ├── muestreo/      Estrato, PlanMuestreo, TamanoMuestra (protocolo CASEN) — §12
    └── api/           endpoints para el dashboard
```

> **No existe `apps/rsi/`, `apps/silvicultura/` ni `apps/construccion/`.** El rubro es un *dato*, no un módulo.

---

## 4. Modelo de datos

### 4.1 Catálogo (configuración, se siembra una vez)

```python
class Rubro(models.Model):
    # 11 rubros generadores: AGRI, GANA, SILVIC, PESCA, ACUI, TURISMO, COMERCIO, TRANSPORTE, CONSTRUC, MINERIA, MANUF
    # + GESTORES (reciben/valorizan, lado del destino). Pendiente: ENERGIA (form en Drive, sin confirmar).
    es_generador = BooleanField(default=True)   # False para GESTORES
    codigo        = CharField(unique=True)
    nombre        = CharField()
    grupo         = ForeignKey('self', null=True)  # agregación opcional (ej. AGROPECUARIO)
    ciiu          = CharField()              # letra CIIU del SII (A,B,C,F,G,H,I...). A agrupa AGRI/GANA/SILVIC/PESCA/ACUI
    actividad_tdr = CharField()              # A8, A9, A10...
    activo        = BooleanField(default=True)

class Peligrosidad(models.Model):
    codigo = CharField(choices=[('NPEL','No Peligroso'), ('PEL','Peligroso')])

class TipoResiduo(models.Model):
    codigo       = CharField(unique=True)    # RSI, RSAD, RCD, RPM
    peligrosidad = ForeignKey(Peligrosidad)

class ClasificacionResiduo(models.Model):
    """Tipologías funcionales + homologación LER. Reemplaza el CharField suelto."""
    codigo       = CharField(unique=True)    # NPR_ORG, RCD_A, ORG_LEÑOSO, RESPEL, REP...
    nombre       = CharField()
    tipo_residuo = ForeignKey(TipoResiduo)
    peligrosidad = ForeignKey(Peligrosidad)
    ler_codigo   = CharField(blank=True)     # código LER homologado

class Campana(models.Model):
    nombre = CharField()                     # "Verano 2024"
    tipo   = CharField(choices=[('VERANO','Verano'),('INVIERNO','Invierno')])
    etapa  = IntegerField(null=True)         # Etapa 4 / 5 / 6
    anio   = IntegerField()
```

`territorio`: `Region → Comuna → Localidad` (FK encadenadas). Comunas reales detectadas: Coyhaique, Aysén, Cisnes, Cochrane, Lago Verde, O'Higgins, Río Ibáñez, Tortel, Chile Chico, Guaitecas.

### 4.2 Configuración de cálculo (paramétrica)

```python
class Factor(models.Model):
    """FG: el corazón del motor. Soporta sensibilidad central/mín/máx."""
    rubro          = ForeignKey(Rubro)
    clasificacion  = ForeignKey(ClasificacionResiduo, null=True)
    segmento       = CharField(blank=True)   # residencial / no_residencial / obra_publica / bovino...
    metrica        = CharField()             # "m3/m2", "ton/$MM", "ton/cabeza", "ton/m3"
    valor_central  = DecimalField()
    valor_min      = DecimalField(null=True)
    valor_max      = DecimalField(null=True) # ej. RCD MOP: 3,03 central / 3,67 alta
    frac_manejable_min = DecimalField(null=True)  # ej. estiércol 0,05
    frac_manejable_max = DecimalField(null=True)  # ej. estiércol 0,15
    fuente         = CharField()
    vigencia_anio  = IntegerField()

class IndiceRegional(models.Model):
    """Índice macro de proyección, enchufable por rubro."""
    codigo      = CharField(unique=True)     # INACOR-proxy (RCD), PIB, IAS-RSI
    componentes = JSONField()                # [{var:'superficie', peso:0.4}, ...] → w1·X1 + w2·X2 + ...
    serie       = JSONField()                # {2024:100, 2025:104, ... 2044:233}

class CalendarioGeneracion(models.Model):
    """Estacionalidad mensual (RSI calendariza por subrubro)."""
    rubro          = ForeignKey(Rubro)
    clasificacion  = ForeignKey(ClasificacionResiduo, null=True)
    distribucion   = JSONField()             # {1:0.02, ..., 10:0.18, 11:0.20, 12:0.15} (suma 1.0)

class DensidadMaterial(models.Model):
    clasificacion  = ForeignKey(ClasificacionResiduo)
    densidad_ton_m3= DecimalField()          # conversión volumen→masa

class MapeoRubro(models.Model):
    """Traduce las columnas crudas (distintas por rubro) al modelo. Ingesta declarativa."""
    rubro             = ForeignKey(Rubro)
    col_localidad     = CharField()          # "localidad" / "comuna" / "ubicacion"
    col_entidad       = CharField(blank=True)# "nombre_obra" / "nombre_empresa" / None
    campos_produccion = JSONField()          # ["volumen_m3","superficie_ha","empleos"]
    unidad_default    = CharField()          # TON / M3 / KG
    columnas_cantidad = JSONField()          # {"aserrín_ton":"NPR_ORG", "claseA_ton":"RCD_A"}
    columnas_destino  = JSONField()          # {"recic_pct":"REC","valorizacion_pct":"VAL","df_pct":"DF"}
```

### 4.3 Hechos (datos)

```python
class VariablesProduccion(models.Model):
    """Capa base de actividad. JSON libre → acepta cualquier variable de cualquier rubro."""
    rubro      = ForeignKey(Rubro)
    campana    = ForeignKey(Campana)
    localidad  = ForeignKey('territorio.Localidad')
    datos      = JSONField()        # {volumen_m3:5000} | {m2:50000, monto_mop:...} | {cabezas:...}
    fuente_datos = ForeignKey('catalogo.FuenteDatos')   # ← linaje: de qué base salió
    class Meta: unique_together = ('rubro','campana','localidad','fuente_datos')

class GeneracionResiduo(models.Model):
    """TABLA DE HECHOS. Una cifra de generación calificada por todas sus dimensiones."""
    # --- qué residuo ---
    rubro          = ForeignKey(Rubro)
    tipo_residuo   = ForeignKey(TipoResiduo)
    peligrosidad   = ForeignKey(Peligrosidad)
    clasificacion  = ForeignKey(ClasificacionResiduo)
    # --- dónde / cuándo ---
    localidad      = ForeignKey('territorio.Localidad', null=True)
    nivel_territorial = CharField(choices=[('REGIONAL','Regional'),('COMUNAL','Comunal'),('SITIO','Sitio')])
    campana        = ForeignKey(Campana)
    mes            = IntegerField(null=True)   # eje temporal (calendario)
    # --- cómo se obtuvo (las dimensiones clave de conciliación) ---
    metodo         = CharField(choices=[('ESTIMADA','Estimada'),('DECLARADA','Declarada'),
                                        ('MEDIDA_TERRENO','Medida en terreno'),('TEORICA','Teórica')])
    ajuste         = CharField(choices=[('TEORICA','Teórica'),('MANEJABLE','Manejable')], default='TEORICA')
    escenario      = CharField(choices=[('MIN','Mínimo'),('CEN','Central'),('MAX','Máximo')], default='CEN')
    fuente_datos   = ForeignKey('catalogo.FuenteDatos')  # ← linaje: de qué base salió
    version_doc    = CharField()               # resumen_ejecutivo | capitulo_5.4.3  (¡clave!)
    # --- valor ---
    cantidad       = DecimalField()
    unidad         = CharField(default='TON')
    destino        = CharField(choices=[('DF','Disposición Final'),('REC','Reciclaje'),('VAL','Valorización')], blank=True)
    # --- trazabilidad ---
    variables_produccion = ForeignKey(VariablesProduccion, null=True)
    factor_aplicado      = ForeignKey('catalogo.Factor', null=True)
    trazabilidad         = JSONField(default=dict)  # archivo, fila, supuesto, VP, FG
```

### 4.4 Derivados

```python
class Proyeccion(models.Model):
    rubro     = ForeignKey(Rubro)
    indice    = ForeignKey('catalogo.IndiceRegional')
    anio      = IntegerField()                 # 2024..2044
    escenario = CharField()
    valor_ton = DecimalField()

class ValorIndicador(models.Model):
    codigo_tdr = CharField()                   # 4.1, 4.3, 4.7, 4.9, 4.10, 4.12
    rubro      = ForeignKey(Rubro, null=True)
    campana    = ForeignKey(Campana)
    localidad  = ForeignKey('territorio.Localidad', null=True)
    valor      = DecimalField()
```

### 4.5 Catálogo de fuentes y linaje (gobernanza de datos)

Cada base de datos que se sube trae una **ficha de caracterización** (`ficha.yaml`, ver
`bbdd/_PLANTILLA_ficha.yaml`). La plataforma la materializa en `FuenteDatos`, y todos los hechos
(`VariablesProduccion`, `GeneracionResiduo`) referencian su fuente. Esto permite generar la
**recopilación de las bases efectivamente utilizadas en los modelos**.

**Opción B (normalizada):** una sola ficha por base + una tabla de **usos** (base → rubro → variable
→ ecuación). Así una base multi-rubro (ej. **Censo agropecuario** → agrícola + ganadero) se carga una
vez sin duplicar metadatos.

```python
class FuenteDatos(models.Model):
    # identidad
    codigo       = CharField(unique=True)      # INE-CENSO-AGRO-2021, SINADER-2024...
    titulo       = CharField()
    institucion  = CharField()                 # INE, CONAF, ODEPA, SERNAPESCA, SINADER, SIDREP, SNIFA, SEA, MOP...
    descripcion  = TextField()
    transversal  = BooleanField(default=False) # SINADER, SIDREP, LICITACIONES, SNIFA, SEA, CENSO INE poblacional
    # alcance (NO rubro aquí: el rubro vive en UsoFuente)
    rol          = CharField()                 # variables | residuos | declarado | terreno
    periodo      = CharField()
    cobertura    = CharField()                 # regional | comunal | sitio
    campos       = JSONField()                 # [{nombre, descripcion, unidad, tipo, rol_columna}]
    # calidad / gobernanza
    confiabilidad = CharField()                # alta | media | baja
    limitaciones  = TextField(blank=True)
    licencia      = CharField()
    confidencial  = BooleanField(default=False)
    # control
    responsable_carga = CharField()
    fecha_carga       = DateField()
    estado_uso        = CharField()            # USADA | PARCIAL | NO_USADA (declarado)
    archivo_origen    = CharField()

class UsoFuente(models.Model):
    """Cómo se usa una fuente: por rubro, qué variable, en qué ecuación. (Opción B)"""
    fuente   = ForeignKey(FuenteDatos, related_name='usos')
    rubro    = ForeignKey(Rubro, null=True)    # null = aplica a todos (transversal)
    variable = CharField(blank=True)           # columna/variable aportada
    ecuacion = CharField()                     # estimacion | calendario | proyeccion | ajuste | declaracion
    factor   = ForeignKey('catalogo.Factor', null=True)
    indice   = ForeignKey('catalogo.IndiceRegional', null=True)
    produce  = CharField(blank=True)
```

**Declarada vs efectivamente utilizada:** `estado_uso` es lo que dice la ficha. La verdad la da el
**linaje real**: una `FuenteDatos` está *efectivamente utilizada* si existe al menos un hecho
(`VariablesProduccion`/`GeneracionResiduo`) que la referencia y que terminó en una cifra oficial.

```python
# recopilación = bases que el linaje demuestra como usadas (no solo declaradas)
usadas = FuenteDatos.objects.filter(
    Q(variablesproduccion__isnull=False) | Q(generacionresiduo__isnull=False)
).distinct()
```

El reporte de recopilación cruza, por cada fuente y vía `UsoFuente`:
**base → rubro → variable → ecuación → cifra producida**, y marca las bases cargadas pero **no usadas**.

---

## 5. El motor híbrido (cascada de cálculo)

```
                   ┌── SE SUBE / INGESTA ──┐   ┌──────── SE DERIVA (calculo/) ────────┐

 *_variables ──▶ VariablesProduccion ──┐
                                        │ ×Factor (VP×FG)
 *_residuos  ──▶ GeneracionResiduo ─────┼──▶ GeneracionResiduo(ESTIMADA) ──┐
                  (MEDIDA/ESTIMADA)      │     × frac_manejable → (MANEJABLE)│
 *_declarado ──▶ GeneracionResiduo ─────┘                                   ├─▶ Brecha (estimado−declarado)
                  (DECLARADA)                                               │
 *_terreno   ──▶ GeneracionResiduo(MEDIDA_TERRENO)  ── validación cruzada ──┘
                                                                            │
              línea base (regla mixta por rubro) × IndiceRegional.serie ────┴──▶ Proyeccion 2024–2044
                                                                            └──▶ ValorIndicador (TDR)
```

**Reglas del híbrido:**
- **Almacenar:** cada cifra del informe se inserta como hecho con su `metodo`, `fuente` y `version_doc`. Nunca se descarta.
- **Recalcular:** si existe `VariablesProduccion` + `Factor`, el servicio `calculo/` genera el hecho `ESTIMADA` (y `MANEJABLE` si hay `frac_manejable`), enlazando `trazabilidad`.
- **Conciliar:** el servicio compara hechos que describen el mismo `(rubro, clasificacion, territorio, campana)` entre `version_doc`/`metodo` y **marca divergencia** sobre un umbral. (Esto alimenta la pestaña "Calidad de Datos / Brechas".)
- **Proyectar:** `línea base × IndiceRegional.serie`. La *regla de línea base* (qué mezcla: estimado vs declarado) es propia del rubro y se documenta como parámetro.

---

### 5.1 Organización del motor: perfiles por rubro + motor genérico

**Decisión:** las ecuaciones viven en el **backend Python** (app `calculo/`), no en JS.
El cálculo oficial es auditable y recalculable; JS solo se usaría para what-if interactivo (opcional).

La regla es separar **FORMA** (genérica, un solo motor) de **PARÁMETROS** (por rubro, configuración):

| Ecuación | FORMA (motor único) | PARÁMETROS (perfil por rubro) |
|---|---|---|
| Estimación | `Gen = VP × FG` | qué columna es VP, qué factor es FG |
| Calendario anual | `Gen_mes = Gen_anual × distribución[mes]` | los 12 % de distribución |
| Proyección 2044 | `Gen_año = línea_base × índice.serie[año]` | qué índice, regla de línea base |
| Ajustes | `valor × coeficiente` | manejabilidad (gana 5–15%), densidad vol→masa |

```
apps/calculo/
├── motor.py            # estimar(), mensualizar(), proyectar(), conciliar()  ← genérico, uno solo
├── perfiles/
│   ├── construccion.py # CONSTRUCCION = {estimacion, manejabilidad:None, calendario:None,
│   │                   #                 linea_base, proyeccion:{indice:'INACOR_proxy', horizonte:2044}}
│   ├── ganaderia.py    # GANADERIA = {..., manejabilidad:{min:0.05,max:0.15}, calendario:{...}}
│   ├── silvicultura.py · agricultura.py · pesca.py · acuicultura.py
│   └── indices.py      # funciones enchufables SOLO donde la matemática es única (INACOR-proxy, IAS-RSI)
```

**Agregar un rubro = crear un `perfiles/<rubro>.py` (datos) — cero ecuaciones nuevas.**
Solo si un rubro tiene matemática genuinamente propia (cómo se compone su índice) se añade una función enchufable en `indices.py`.

## 6. Ingesta genérica (mapeo declarativo)

Un **único** `ImportadorGenerico`. No sabe ni le importa qué rubro es: todo lo lee del `MapeoRubro`.

```python
def importar_generacion(rubro, campana, df, mapeo):
    for _, fila in df.iterrows():
        loc = resolver_localidad(fila[mapeo.col_localidad])
        for col_ton, clasif in mapeo.columnas_cantidad.items():
            tons = fila.get(col_ton, 0)
            for col_pct, destino in mapeo.columnas_destino.items():
                pct = fila.get(col_pct, 0)
                if tons and pct:
                    GeneracionResiduo.objects.create(
                        rubro=rubro, campana=campana, localidad=loc,
                        clasificacion=Clasif.get(clasif), destino=destino,
                        cantidad=tons * pct/100, metodo='MEDIDA',
                        trazabilidad={'archivo': df.attrs['archivo'], 'fila': _, 'col': col_ton})
```

Esto **expande correctamente los % de destino** (el importador actual descarta el 50% — ver §9) y sirve para `aserrín_ton`, `claseA_ton`, `vísceras_ton`… sin código específico.

---

## 7. Cómo se agrega un rubro nuevo (prueba de genericidad)

Agregar **Minería**:
1. Crear carpeta `bbdd/MINERIA/` con archivos `*_variables` / `*_residuos`.
2. Insertar 1 fila en `Rubro` (`MINERIA`).
3. Insertar filas en `MapeoRubro`, `Factor` y (si proyecta) `IndiceRegional`.
4. **Cero líneas de Python.** Se sube el Excel y la cascada corre.

---

## 8. Validación con los dos informes

| Dimensión | RCD | RSI | Soporte en el modelo |
|---|---|---|---|
| Estimación VP×FG | superficie/$ × factor | VP × FG | `Factor` + servicio `calculo/` |
| Escenarios | central / alta | mín / central / máx | `GeneracionResiduo.escenario` |
| Clasificación + LER | clases A–D | tipologías funcionales | `ClasificacionResiduo.ler_codigo` |
| Peligrosidad | inertes / peligrosos | NPEL / RESPEL / REP | `Peligrosidad` + clasificación |
| Territorial comunal | Coyhaique, Aysén… | Aysén, Cisnes, Cochrane… | `nivel_territorial=COMUNAL` |
| Declaración formal | SINADER/SIDREP/MOP | SINADER/SIDREP | `metodo=DECLARADA`, `fuente` |
| Brecha est./decl. | 18% MOP | 6,6% global (883.000 t) | servicio conciliación |
| Sensibilidad | factores/inversión | OAT por parámetro | `Factor.valor_min/max` |
| Índice de proyección | INACOR-proxy | PIB + IAS-RSI | `IndiceRegional` (enchufable) |
| Estacionalidad mensual | — | calendario por subrubro | `CalendarioGeneracion`, `mes` |
| Teórica vs manejable | potencial cualitativo | estiércol 5–15% manejable | `ajuste`, `frac_manejable_*` |
| Vol→masa | densidad aparente | aserrío m³ | `DensidadMaterial` |

### Inconsistencias que el modelo debe exhibir (no resolver a ciegas)

| Inconsistencia | Valores | Mecanismo |
|---|---|---|
| RSI regional: resumen vs cuerpo | 945.297 vs 1.217.500 t/año | `version_doc` + conciliación |
| RSI agrícola: resumen vs detalle | 6.003 vs 66.739 t/año (~11×) | `version_doc` + conciliación |
| RSI componentes 5.4.3 no suman | 1.065.000 + 177.335 ≠ 1.217.500 | conciliación (suma vs total) |
| RCD MOP estimado | 154.908 vs 156.908 t | conciliación |
| Horizonte de proyección | **2044** (confirmado) | parámetro de período |

---

## 9. Qué se elimina de lo actual (deuda de la arquitectura vieja)

| Borrar / refactorizar | Motivo |
|---|---|
| `apps/importacion/services/importador_base.py` | arquitectura vieja (1 importador por tipo) |
| `importador_rsi.py`, `importador_rcd.py`, `importador_rsad.py` | usan modelos inexistentes (`EmpresaRSI`, `ObraRCD`) y `Rubro.tipo` que no existe |
| `apps/importacion/models.py::RegistroImportacion` | duplica `RegistroImportacionRubro` |
| `if subrubro=='SILVIC'` en `importador_agropecuario.py` | reemplazado por `MapeoRubro` declarativo |
| lógica que descarta % de destino (`tons*0.5`) | reemplazada por expansión correcta (§6) |
| `config/settings` RCD→CALENDARIO, RSAD→SNIFA | rutas probablemente erróneas (RCD = CONSTRUCCION) |

---

## 10. Próximos pasos

1. **Crear esqueleto Django** (`manage.py`, `config/settings`, apps de §3.2) — hoy no existe.
2. **Modelos `core` + `territorio` + migraciones** (incluye `Campana`, que se referencia en todo y no está definido).
3. **Sembrar catálogo** (Rubros, Peligrosidad, TipoResiduo, ClasificacionResiduo+LER, Comunas).
4. **`ImportadorGenerico` + `MapeoRubro`** y cargar el mapeo de RCD y RSI.
5. **Servicio `calculo/`**: VP×FG, manejabilidad, conciliación, proyección.
6. Recién entonces: vistas/API → dashboard (Prioridad 1: INICIO + Análisis).

---

## 11. Módulo de encuestas (Google Forms)

Gestiona las encuestas que ya viven en **Google Forms**, importa sus respuestas, las **visualiza**
y las usa como una **fuente de datos más** (`fuente=ENCUESTA`) que alimenta `VariablesProduccion`.

> **Modelo detallado y reconciliado en [ENCUESTAS_MODELO.md](ENCUESTAS_MODELO.md)** — incorpora el
> material aportado (catálogo de preguntas, validaciones, circularidad, dedup), corregido y alineado
> al modelo genérico (una sola `GeneracionResiduo`, no el split RSI/RCD/RSAD).

```python
class Encuesta(models.Model):
    codigo         = CharField(unique=True)
    titulo         = CharField()
    rubro          = ForeignKey(Rubro, null=True)     # encuesta dirigida a un rubro
    google_form_id = CharField(blank=True)
    url            = URLField(blank=True)
    fuente_datos   = ForeignKey('catalogo.FuenteDatos', null=True)  # linaje

class PreguntaEncuesta(models.Model):
    encuesta         = ForeignKey(Encuesta, related_name='preguntas')
    codigo           = CharField()
    texto            = TextField()
    tipo             = CharField()   # texto | numero | opcion | multiple | escala
    variable_mapeada = CharField(blank=True)  # qué VP alimenta (ej. produccion_ton)
    unidad           = CharField(blank=True)

class RespuestaEncuesta(models.Model):
    encuesta = ForeignKey(Encuesta, related_name='respuestas')
    empresa  = CharField(blank=True)            # nombre/RUT del informante
    comuna   = ForeignKey('territorio.Comuna', null=True)
    rubro    = ForeignKey(Rubro, null=True)
    fecha    = DateTimeField()
    datos    = JSONField()                       # {codigo_pregunta: valor}
```

**Integración con Google Forms (2 vías):**
- **MVP:** importar la **planilla de respuestas vinculada** (Google Sheets / CSV export) como base de datos
  con `rol=encuesta`. Cada respuesta → `RespuestaEncuesta`; las preguntas numéricas mapeadas → `VariablesProduccion`.
- **Completo:** sincronizar vía **Google Forms API** (responses) para refresco automático.

**Visualización:** resultados por pregunta y cruces **comuna × rubro**; las respuestas mapeadas entran
al motor `VP × FG` con `fuente=ENCUESTA` y quedan en el linaje (recopilación de §4.5).

**Inventario real (Google Drive del proyecto).** Carpeta maestra: `1xhAacKtKMxrn9dzELWsXI9DLUuEhuus7`
(espeja la estructura `bbdd/` por rubro). Doc "links de encuestas por rubro":

| Rubro | Link (forms.gle) |
|---|---|
| Comercio | tptvqqxbPjXRZaPK7 |
| Turismo | u7eeoPR9yw4pMc2o8 |
| Construcción | KyAS8hrKBsz2rMPJ9 |
| Transporte | P8Q3QEALzw8dEwsJ9 |
| Minería | V73A72Ea7PBuBqu29 |
| Manufactura | uThBmt841wnmA6Xz8 |
| Pesca y Acuicultura | KwX6YdtsZdkjxyMq6 |
| Silvicultura | vquzSRL9trB3egKt7 |
| Agropecuario (agri+gana) | o6ynxWQ3gb2Cu8sS9 |

Extras en Drive no listados en el doc: formulario **energético** (rubro sin confirmar) y **gestores de residuos**.

> **Limitación técnica:** el conector de Drive **no lee las preguntas del Form** (tipo no soportado, sin API de Forms).
> La integración real se hace leyendo la **planilla de respuestas vinculada (Google Sheet)** de cada formulario.

---

## 12. Módulo de muestreo (protocolo CASEN)

Dado el **universo de empresas por comuna × rubro** (del **SII**), calcula **cuántas (n) encuestar** por
estrato, según el protocolo CASEN del informe. Define **a quién** dirigir el módulo §11.

> **Modelo detallado y reconciliado en [MUESTREO_MODELO.md](MUESTREO_MODELO.md)** — incluye la
> metodología oficial (e=0,07), el puente **CIIU↔rubro** (el SII clasifica por letra CIIU: "A" agrupa
> agro+silvic+pesca), el seguimiento de terreno y los datos semilla del informe.
> **Importante:** el muestreo opera a nivel **CIIU × comuna**; el rubro fino se deriva en la encuesta.

```python
class Estrato(models.Model):
    comuna     = ForeignKey('territorio.Comuna')
    rubro      = ForeignKey(Rubro)
    N_universo = IntegerField()                  # nº empresas del SII en el estrato

class PlanMuestreo(models.Model):
    nombre               = CharField()
    nivel_confianza      = DecimalField(default=0.95)   # z
    error                = DecimalField(default=0.07)   # e (parámetro del informe)
    p                    = DecimalField(default=0.5)     # proporción esperada (varianza máx)
    deff                 = DecimalField(default=1.0)     # efecto de diseño
    tasa_respuesta       = DecimalField(default=0.7)     # reposición por no-respuesta
    afijacion            = CharField(default='PROPORCIONAL')  # PROPORCIONAL | UNIFORME | NEYMAN

class TamanoMuestra(models.Model):                 # resultado por estrato
    plan                 = ForeignKey(PlanMuestreo, related_name='tamanos')
    estrato              = ForeignKey(Estrato)
    n_calculado          = IntegerField()
    n_ajustado           = IntegerField()          # tras deff y no-respuesta
```

**Cálculo base** (aleatorio simple + corrección de población finita, por estrato):

```
n0   = z² · p·(1-p) / e²
n    = n0 / (1 + n0/N)                  # corrección población finita (N = N_universo)
n_aj = ceil( n · deff / tasa_respuesta) # efecto de diseño + reposición por no-respuesta
```

La **afijación** reparte la muestra total entre estratos: proporcional al N, uniforme, o Neyman
(proporcional a `N·S`). Salida principal: **tabla comuna × rubro → n** (a quién encuestar).
Opcional: **selección aleatoria** de las n empresas concretas desde el listado SII.

**Flujo completo:** `SII (universo) → Muestreo (n por estrato) → Encuestas (recolecta) → VariablesProduccion (ENCUESTA) → motor VP×FG`.

> **Parámetros CASEN confirmados** (informe): Z=1,96 (95%), **e=0,07**, S²=p(1-p) con p=0,5,
> distribución **proporcional** + regla de **cobertura mínima**, ajuste por no-respuesta (ej. 0,70).
> Detalle, seguimiento de terreno y datos semilla en [MUESTREO_MODELO.md](MUESTREO_MODELO.md).

---

## 13. Visualización: Flourish (estándar único)

**Decisión:** TODAS las gráficas del dashboard se hacen con **Flourish** (flourish.studio). No se usan
otras librerías de charts. El backend solo produce **datos**; Flourish produce **gráficas**.

**Patrón de integración:**
```
apps/calculo/  →  apps/api/ (expone datasets JSON/CSV por visualización)  →  Flourish  →  embed en dashboard
```

- **Embed:** cada visualización publicada en Flourish se incrusta en el dashboard vía su código embed
  (iframe / `<script>`), por `visualisation_id`.
- **Datos dinámicos:** el `api/` expone, por cada gráfico, el dataset ya calculado (generación, proyección,
  indicadores, resultados de encuesta). Flourish bindea esos datos remotos y se actualiza al recalcular.
- **Catálogo de visualizaciones:** conviene un pequeño modelo que mapee
  `(sección del dashboard, métrica) → visualisation_id de Flourish + endpoint de datos`,
  para versionar qué gráfico Flourish corresponde a qué cifra.

```python
class VisualizacionFlourish(models.Model):
    seccion          = CharField()      # inicio | generacion | proyecciones | encuestas...
    titulo           = CharField()
    visualisation_id = CharField()      # id de la viz publicada en Flourish
    endpoint_datos   = CharField()      # ruta del api/ que entrega el dataset
    tipo             = CharField()      # barras | lineas | mapa | treemap | red...
```

> **API key:** provista, guardada en `.env` como `FLOURISH_API_KEY` (no versionada; ver `.env.example`).
> ⚠️ **Pendiente:** confirmar el método de integración — *embed de vizs publicadas* (simple) vs
> *push de datos vía API* (dinámico) — y el plan Flourish asociado.

---

**Estado:** diseño consolidado y validado con 2 rubros reales (RCD, RSI).
**Decisiones cerradas:** motor genérico `VP×FG`; modelo híbrido almacenar+recalcular; tabla de hechos con dimensión `version_doc` para conciliar inconsistencias.
**Decisiones cerradas (cont.):** horizonte de proyección = **2044**; primera carga recalcula todo desde los Excel, luego solo se actualiza con información nueva.
**Pendiente de confirmar:** cuál cifra RSI regional es oficial (945.297 vs 1.217.500).
