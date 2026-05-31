# 📊 ARQUITECTURA CORRECTA: RUBRO → PELIGROSIDAD → TIPO RESIDUO

## Jerarquía de Datos

```
┌─────────────────────────────────────────────────────────────┐
│                        RUBRO                                │
│         (Nivel Superior - Actividad Económica)              │
├─────────────────────────────────────────────────────────────┤
│  ├─ SILVICULTURA                                            │
│  ├─ AGRICULTURA                                             │
│  ├─ GANADERÍA                                               │
│  ├─ PESCA                                                   │
│  ├─ ACUICULTURA                                             │
│  ├─ FORESTAL                                                │
│  ├─ CONSTRUCCIÓN                                            │
│  ├─ TURISMO                                                 │
│  ├─ MINERÍA                                                 │
│  └─ [OTROS RUBROS]                                          │
└─────────────────────────────────────────────────────────────┘
                           ↓
       (Cada rubro genera dos tipos de residuos)
                           ↓
┌─────────────────────────────────────────────────────────────┐
│                    PELIGROSIDAD                             │
│              (Clasificación General)                        │
├─────────────────────────────────────────────────────────────┤
│  ├─ NO PELIGROSO                                            │
│  └─ PELIGROSO                                               │
└─────────────────────────────────────────────────────────────┘
                           ↓
       (Cada peligrosidad contiene tipos específicos)
                           ↓
┌─────────────────────────────────────────────────────────────┐
│                   TIPO DE RESIDUO                           │
│          (Clasificación Específica TDR)                     │
├─────────────────────────────────────────────────────────────┤
│  ├─ RSI  (Residuos Sólidos Industriales)                   │
│  ├─ RSAD (Residuos Asimilables a Domiciliarios)            │
│  ├─ RCD  (Residuos Construcción/Demolición)                │
│  ├─ RPM  (Residuos Peligrosos del Ministerio)              │
│  └─ [OTROS TIPOS]                                          │
└─────────────────────────────────────────────────────────────┘
                           ↓
                      (Generación)
                           ↓
┌─────────────────────────────────────────────────────────────┐
│              GENERACION RESIDUOS                            │
│          (Datos Medidos o Estimados)                       │
├─────────────────────────────────────────────────────────────┤
│  ├─ Toneladas anuales                                       │
│  ├─ Clasificación interna (PEL_TAC, NPR_ORG, etc.)         │
│  ├─ Destino (DF, REC, VAL, etc.)                            │
│  ├─ Escenario (MIN, CEN, MAX)                               │
│  ├─ Fuente dato (SINADER, ENCUESTA, ESTIMACION)             │
│  ├─ Localidad                                               │
│  ├─ Campaña (Verano/Invierno, Etapa 4/5/6)                  │
│  └─ Trazabilidad (JSON con auditoría)                       │
└─────────────────────────────────────────────────────────────┘
```

---

## Ejemplo: Trazabilidad Silvicultura

```
RUBRO: SILVICULTURA
  ├── PELIGROSIDAD: NO PELIGROSO
  │   └── TIPO RESIDUO: RSI
  │       └── GENERACION:
  │           ├─ 450 ton/año (Aserrín)
  │           ├─ 200 ton/año (Corteza)
  │           ├─ 150 ton/año (Astillas)
  │           └─ Destinos: 300 ton → Energía, 200 ton → Compostaje, 100 ton → DF
  │
  └── PELIGROSIDAD: PELIGROSO
      └── TIPO RESIDUO: RPM
          └── GENERACION:
              ├─ 5 ton/año (Aceites)
              ├─ 2 ton/año (Maderas tratadas)
              └─ Destinos: 4 ton → Incineración, 3 ton → DF

+ VARIABLES DE PRODUCCIÓN (de la actividad base):
  ├─ Superficie forestal: 100,000 ha
  ├─ Volumen extracción: 50,000 m³
  ├─ Producción aserrín: 450 ton (= 50,000 m³ × factor 9 ton/m³)
  └─ Población ocupada: 250 empleos
```

---

## Mapeo: Rubros → Carpetas BBDD

```
/flourish_dashboard/bbdd/

AGROPECUARIO/                    ← Contiene:
  ├─ silvicultura_2024_v.xlsx      - Variables producción (cultivos, superficie)
  ├─ silvicultura_2024_i.xlsx      - Generación residuos RSI (no peligrosos)
  ├─ silvicultura_riesgo_2024.xlsx - Residuos peligrosos (aceites, químicos)
  ├─ agricultura_2024_v.xlsx
  ├─ agricultura_2024_i.xlsx
  └─ ganaderia_2024_v.xlsx

PESCA/                           ← Contiene:
  ├─ pesca_2024_v.xlsx           - Variables producción (captura, producción)
  ├─ pesca_2024_i.xlsx           - Generación RSI (no peligrosos)
  ├─ acuicultura_2024_v.xlsx     - Variables producción (jaulas, agua)
  ├─ acuicultura_2024_i.xlsx     - Generación RSI
  └─ acuicultura_riesgo_2024.xlsx - Peligrosos

FORESTAL/                        ← Contiene:
  ├─ forestal_2024_v.xlsx
  ├─ forestal_2024_i.xlsx
  └─ forestal_riesgo_2024.xlsx

CONSTRUCCION/                    ← Contiene:
  ├─ construccion_2024_v.xlsx    - Variables producción (m², valor obras)
  ├─ construccion_2024_i.xlsx    - Generación RCD (Clase A, B, C, D)
  ├─ demolicion_2024_v.xlsx      - Variables demoliciones
  └─ demolicion_2024_i.xlsx      - Generación RCD demoliciones

TURISMO/                         ← Contiene:
  ├─ turismo_2024_v.xlsx         - Variables producción (hospedajes, visitantes)
  └─ turismo_2024_i.xlsx         - Generación RSAD

Y así para cada rubro...
```

---

## Modelos Django Reorganizados

### Jerarquía de Modelos

```python
# apps/core/models.py
class Rubro(models.Model):
    """Actividades económicas: Silvicultura, Agricultura, etc."""
    codigo = CharField(unique=True)  # 'SILVIC', 'AGRI', 'PESCA'
    nombre = CharField()  # 'Silvicultura', 'Agricultura'
    actividad_tdr = CharField()  # Código actividad TDR
    descripcion = TextField()
    
    # Relaciones
    variables_produccion = JSONField()  # Campos esperados: {superficie, produccion, etc}


class Peligrosidad(models.Model):
    """Clasificación de peligrosidad: Peligroso / No Peligroso"""
    codigo = CharField(choices=[('PEL', 'Peligroso'), ('NPEL', 'No Peligroso')])
    nombre = CharField()
    descripcion = TextField()


class TipoResiduo(models.Model):
    """Tipos de residuos: RSI, RSAD, RCD, RPM, etc."""
    codigo = CharField(unique=True)  # 'RSI', 'RSAD', 'RCD'
    nombre = CharField()
    peligrosidad = ForeignKey(Peligrosidad)
    descripcion = TextField()
    
    # Relaciones M2M: Qué rubros PUEDEN generar este tipo
    rubros = ManyToManyField(Rubro, through='RubroTipoResiduo')


class RubroTipoResiduo(models.Model):
    """Matriz: Qué combinaciones de Rubro+TipoResiduo son válidas"""
    rubro = ForeignKey(Rubro)
    tipo_residuo = ForeignKey(TipoResiduo)
    
    # Ejemplo: Silvicultura puede generar RSI (no peligrosos) y RPM (peligrosos)
    clasificaciones_esperadas = JSONField()  # ej: ['PEL_TAC', 'NPR_ORG', 'NPR_OTRO']


class VariablesProduccion(models.Model):
    """Variables de producción de cada rubro (base para cálculos posteriores)"""
    rubro = ForeignKey(Rubro)
    campana = ForeignKey(Campana)
    localidad = ForeignKey(Localidad)
    
    # Campos dinámicos por rubro (JSON)
    datos = JSONField()
    # Ejemplo Silvicultura: {
    #   "superficie_ha": 1000,
    #   "volumen_m3": 5000,
    #   "factor_residuo_ton_m3": 0.09,
    #   "empleos": 50
    # }
    # Ejemplo Construcción: {
    #   "m2_construidos": 50000,
    #   "valor_obras_pesos": 10000000000,
    #   "factor_rcd_kg_m2": 100
    # }


class GeneracionResiduo(models.Model):
    """La generación de residuos como tal"""
    campana = ForeignKey(Campana)
    rubro = ForeignKey(Rubro)
    peligrosidad = ForeignKey(Peligrosidad)
    tipo_residuo = ForeignKey(TipoResiduo)
    localidad = ForeignKey(Localidad)
    
    # Datos de generación
    cantidad = DecimalField()  # Toneladas
    unidad = CharField()  # TON, KG, etc.
    
    # Clasificación interna (específica por tipo de residuo)
    clasificacion = CharField()  # PEL_TAC, NPR_ORG, RCD_CLASE_A, etc.
    
    # Destino
    destino = CharField()  # DF, REC, VAL, OTRO
    
    # Escenario (para proyecciones)
    escenario = CharField(choices=[('MIN', 'Mínimo'), ('CEN', 'Central'), ('MAX', 'Máximo')])
    
    # Auditoría
    fuente_dato = CharField()  # SINADER, ENCUESTA, ESTIMACION
    trazabilidad = JSONField()  # Auditoría completa
    variables_produccion = ForeignKey(VariablesProduccion, null=True)  # Link a producción


class Indicador(models.Model):
    """Catálogo de indicadores TDR"""
    codigo = CharField()  # '4.3', '4.7', '4.9', etc.
    nombre = CharField()
    # Aplica a qué combinaciones rubro+peligrosidad+tipo_residuo
    rubros_aplicables = ManyToManyField(Rubro)
    tipo_residuo_aplicable = ForeignKey(TipoResiduo, null=True)


class ValorIndicador(models.Model):
    """Resultado de cálculo de indicadores"""
    indicador = ForeignKey(Indicador)
    campana = ForeignKey(Campana)
    rubro = ForeignKey(Rubro)
    localidad = ForeignKey(Localidad)
    valor = DecimalField()
    # ... más campos
```

---

## Importadores por Rubro

```python
# apps/importacion/services/importador_rubro.py

class ImportadorRubro(ABC):
    """Clase base para importadores por rubro."""
    
    @property
    @abstractmethod
    def rubro_key(self) -> str:
        """Clave del rubro: 'AGROPECUARIO', 'PESCA', 'CONSTRUCCION', etc."""
        pass
    
    def importar_variables_produccion(self, df: pd.DataFrame, campana: str):
        """Importa datos de producción del rubro."""
        # Lee columnas como superficie, volumen, producción, etc.
        # Crea VariablesProduccion
        pass
    
    def importar_generacion_residuos(self, df: pd.DataFrame, campana: str):
        """Importa datos de residuos generados."""
        # Lee datos de generación por peligrosidad + tipo
        # Crea GeneracionResiduo
        pass
    
    def importar(self, nombre_archivo=None, campana='VERANO'):
        """Importa tanto variables de producción como generación."""
        pass


# Importadores específicos:

class ImportadorAgropecuario(ImportadorRubro):
    """Silvicultura, Agricultura, Ganadería."""
    
    @property
    def rubro_key(self):
        return 'AGROPECUARIO'
    
    # Columnas esperadas en Excel:
    # - Subrubro (Silvicultura, Agricultura, Ganadería)
    # - Localidad
    # - Superficie_ha (producción)
    # - Volumen_m3 (producción)
    # - RSI_Aserrín_ton (generación, no peligroso)
    # - RSI_Corteza_ton (generación, no peligroso)
    # - RPM_Aceites_ton (generación, peligroso)
    # - Destino_reciclaje
    # - Destino_disposicion_final


class ImportadorPesca(ImportadorRubro):
    """Pesca, Acuicultura."""
    
    @property
    def rubro_key(self):
        return 'PESCA'
    
    # Columnas esperadas:
    # - Actividad (Pesca / Acuicultura)
    # - Localidad
    # - Captura_ton (si Pesca)
    # - Jaulas_cantidad (si Acuicultura)
    # - RSI_Escamas_ton
    # - RSI_Entrañas_ton
    # - RSAD_Empaque_ton


class ImportadorConstruccion(ImportadorRubro):
    """Construcción, Demolición."""
    
    @property
    def rubro_key(self):
        return 'CONSTRUCCION'
    
    # Columnas esperadas:
    # - Tipo_obra (Residencial, Comercial, Infraestructura)
    # - Localidad
    # - m2_construidos (producción)
    # - RCD_Clase_A_ton
    # - RCD_Clase_B_ton
    # - RCD_Clase_C_ton
    # - RCD_Clase_D_ton
    # - Destino_reciclaje
```

---

## Management Commands

```bash
# Importar solo un rubro
python manage.py importar_rubro agropecuario --campana VERANO

# Importar todos los rubros
python manage.py sincronizar_rubros --campana VERANO

# Importar con auditoría
python manage.py importar_rubro pesca --campana VERANO --registrar
```

---

## Ventajas de Esta Estructura

✅ **Jerarquía clara:** Rubro → Peligrosidad → TipoResiduo → Generación  
✅ **Variables de producción integradas:** Base para cálculos posteriores  
✅ **Flexible:** Nuevos rubros sin modificar esquema  
✅ **Trazable:** Auditoría desde fuente hasta cálculos  
✅ **Escalable:** Soporta indicadores TDR correctamente  
✅ **Datos organizados por actividad:** Carpetas BBDD más lógicas  

---

## Próximos Pasos

1. **Crear modelos Django** con estructura correcta
2. **Reestructurar importadores** por rubro
3. **Actualizar management commands**
4. **Recalcular indicadores** considerando peligrosidad + tipo
5. **Integrar variables de producción** en cálculos
