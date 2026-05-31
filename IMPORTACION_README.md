# 🔄 Sistema de Importación de Datos - BBDD por Rubros

Este módulo permite importar datos automáticamente desde las carpetas de bases de datos organizadas por rubros, manteniéndolas como fuente de verdad.

## 📁 Estructura

```
/flourish_dashboard/bbdd/
  ├── AGROPECUARIO/           ← RSI Silvoagropecuario
  ├── PESCA Y ACUICULTURA/    ← RSI Pesca-Acuicultura
  ├── FORESTAL/               ← RSI Forestal
  ├── CALENDARIO/             ← RCD (Construcción/Demolición)
  └── SNIFA/                  ← RSAD (Asimilables)
```

Estas carpetas son **independientes y no se tocan**. El módulo de importación las **lee y transforma** en modelos Django.

---

## 🚀 Configuración Inicial

### 1. Agregar a `config/settings/base.py`

Copiar el contenido de `config_bbdd_template.py` al inicio de settings:

```python
# config/settings/base.py

from pathlib import Path

# ↓↓↓ COPIAR DESDE config_bbdd_template.py ↓↓↓
BBDD_ROOT = Path(__file__).resolve().parent.parent.parent / "flourish_dashboard" / "bbdd"

RUTA_BBDD = {
    'RSI_AGROPECUARIO': BBDD_ROOT / "AGROPECUARIO",
    'RSI_PESCA': BBDD_ROOT / "PESCA Y ACUICULTURA",
    'RSI_FORESTAL': BBDD_ROOT / "FORESTAL",
    'RCD': BBDD_ROOT / "CALENDARIO",
    'RSAD': BBDD_ROOT / "SNIFA",
    'PROYECCIONES': BBDD_ROOT / "PROYECCIONES",
}

MAPEO_SUBRUBROS = {
    'SILVIC': 'RSI_AGROPECUARIO',
    'AGRI': 'RSI_AGROPECUARIO',
    'GANA': 'RSI_AGROPECUARIO',
    'ACUI': 'RSI_PESCA',
    'PESCA': 'RSI_PESCA',
    'FORESTAL': 'RSI_FORESTAL',
    'RCD': 'RCD',
    'RSAD': 'RSAD',
}
# ↑↑↑ FIN COPIA ↑↑↑
```

### 2. Registrar app en INSTALLED_APPS

```python
# config/settings/base.py

INSTALLED_APPS = [
    # ...
    'apps.importacion',  # ← Agregar
]
```

### 3. Ejecutar migraciones

```bash
python manage.py makemigrations importacion
python manage.py migrate importacion
```

---

## 📋 Uso - Management Commands

### Opción A: Importar Individual por Rubro

#### RSI (Silvicultura, Agricultura, Ganadería)
```bash
python manage.py importar_bbdd_rsi --subrubro SILVIC --campana VERANO
python manage.py importar_bbdd_rsi --subrubro AGRI --campana VERANO
python manage.py importar_bbdd_rsi --subrubro GANA --campana VERANO
```

#### RSI Pesca-Acuicultura
```bash
python manage.py importar_bbdd_rsi --subrubro ACUI --campana VERANO
python manage.py importar_bbdd_rsi --subrubro PESCA --campana VERANO
```

#### RCD (Construcción/Demolición)
```bash
python manage.py importar_bbdd_rcd --campana VERANO
```

#### RSAD (Asimilables)
```bash
python manage.py importar_bbdd_rsad --campana VERANO
```

### Opción B: Importar TODO de una vez

```bash
python manage.py sincronizar_todo --campana VERANO
```

### Opciones Comunes

```bash
# Especificar archivo Excel (si no, usa el más reciente)
python manage.py importar_bbdd_rsi --subrubro SILVIC --archivo datos_2024_v2.xlsx

# Registrar importación en BD (para auditoría)
python manage.py importar_bbdd_rsi --subrubro SILVIC --registrar

# Combinar opciones
python manage.py importar_bbdd_rsi --subrubro ACUI --campana INVIERNO --registrar
```

---

## 📊 Ejemplo: Flujo Completo

```bash
# 1. Verificar que los Excel están en /flourish_dashboard/bbdd/
ls /Users/marumartinez/Downloads/Dashboard_Aysen/flourish_dashboard/bbdd/AGROPECUARIO/
# Debería mostrar: datos_2024_verano.xlsx, datos_2024_invierno.xlsx, etc.

# 2. Importar RSI Silvicultura (Verano 2024)
python manage.py importar_bbdd_rsi --subrubro SILVIC --campana VERANO --registrar

# Salida esperada:
# 🔄 Importando RSI (SILVIC)...
#    Campaña: VERANO
#    Archivos disponibles: 3
#       - datos_2024_verano.xlsx
#       - datos_2024_invierno.xlsx
#       - backup_verano_v1.xlsx
# 
# ✓ Importación completada
#   Archivo: datos_2024_verano.xlsx
#   Registros creados: 127
#   Registro en BD: #1

# 3. Verificar en Django admin
# http://localhost:8000/admin/importacion/registroimportacion/
```

---

## 🔍 Verificar Resultados

### En el shell de Django
```python
python manage.py shell

from apps.rsi.models import EmpresaRSI, GeneracionRSI
from apps.importacion.models import RegistroImportacion

# Ver registros de importación
registros = RegistroImportacion.objects.all()
for reg in registros:
    print(f"{reg.rubro} ({reg.campana}): {reg.registros_importados} registros")

# Ver empresas RSI importadas
empresas = EmpresaRSI.objects.filter(subrubro='SILVIC')
print(f"Empresas Silvicultura: {empresas.count()}")

# Ver generación por subrubro
generacion = GeneracionRSI.objects.values('empresa__subrubro').annotate(
    total_ton=Sum('toneladas')
)
for g in generacion:
    print(g)
```

### Usando API REST
```bash
# Ver generación RSI
curl http://localhost:8000/api/rsi/?subrubro=SILVIC&campana=VERANO

# Ver indicadores
curl http://localhost:8000/api/indicadores/rsi/?localidad=Coyhaique
```

---

## 🧪 Testeo - Archivos de Ejemplo

Para testear sin datos reales, crear archivos Excel de ejemplo:

```python
# tests/fixtures/crear_excel_ejemplo.py

import pandas as pd
from pathlib import Path

def crear_excel_rsi_ejemplo():
    """Crea Excel de ejemplo para RSI."""
    data = {
        'nombre_empresa': [
            'Aserradero Andino',
            'Forestales Patagonia',
            'Silvicultores del Sur'
        ],
        'rut': ['12345678-9', '98765432-1', '55555555-5'],
        'localidad': ['Coyhaique', 'Coyhaique', 'Villa Santa Lucía'],
        'toneladas_anuales': [450.5, 800.0, 320.0],
        'tipo_residuo': ['Aserrín', 'Corteza', 'Chips'],
        'destino_residuo': ['Energía', 'Compostaje', 'Papel'],
    }
    
    df = pd.DataFrame(data)
    excel_path = Path('/Users/marumartinez/Downloads/Dashboard_Aysen/flourish_dashboard/bbdd/AGROPECUARIO/test_rsi.xlsx')
    df.to_excel(excel_path, index=False)
    print(f"✓ Creado: {excel_path}")

crear_excel_rsi_ejemplo()
```

Luego ejecutar:
```bash
python tests/fixtures/crear_excel_ejemplo.py
python manage.py importar_bbdd_rsi --subrubro SILVIC --archivo test_rsi.xlsx --registrar
```

---

## ⚠️ Errores Comunes

### Error: "Carpeta BBDD no existe"
```
FileNotFoundError: Carpeta BBDD no existe: /path/to/bbdd/AGROPECUARIO
```
**Solución:** Verificar que `RUTA_BBDD` en settings.py apunta a la ruta correcta.

### Error: "Columnas faltantes"
```
ValidationError: Columnas faltantes: {'tipo_residuo'}
```
**Solución:** El Excel debe tener todas las columnas especificadas en `ESQUEMA_EXCEL[rubro]`.

### Error: "Localidad no encontrada"
```
ValidationError: Localidad no encontrada: Coyhaique
```
**Solución:** Ejecutar primero la importación de localidades:
```bash
python manage.py loaddata territorio/fixtures/localidades_aysen.json
```

---

## 🔧 Desarrollo: Agregar Nuevo Rubro

Para agregar un nuevo rubro (ej: TURISMO), seguir estos pasos:

### 1. Crear carpeta en BBDD
```bash
mkdir /flourish_dashboard/bbdd/TURISMO
# Poner archivos Excel en esta carpeta
```

### 2. Actualizar config
```python
# config/settings/base.py

RUTA_BBDD = {
    # ...
    'TURISMO': BBDD_ROOT / "TURISMO",  # ← AGREGAR
}

MAPEO_SUBRUBROS = {
    # ...
    'TURI': 'TURISMO',  # ← AGREGAR
}
```

### 3. Crear modelo en Django
```python
# apps/turismo/models.py

class EmpresaTurismo(models.Model):
    nombre = models.CharField(max_length=200)
    localidad = models.ForeignKey('territorio.Localidad', ...)
    # ... más campos

class GeneracionTurismo(models.Model):
    empresa = models.ForeignKey(EmpresaTurismo, ...)
    campana = models.ForeignKey('core.Campana', ...)
    toneladas = models.DecimalField(...)
```

### 4. Crear importador
```python
# apps/importacion/services/importador_turismo.py

from .importador_base import ImportadorBase

class ImportadorTurismo(ImportadorBase):
    @property
    def rubro_key(self):
        return 'TURISMO'
    
    @property
    def columnas_esperadas(self):
        return ['nombre_empresa', 'localidad', 'toneladas_anuales', ...]
    
    def transformar_a_modelos(self, df, campana='VERANO'):
        # Implementar transformación específica
        pass
```

### 5. Crear management command
```bash
# Copiar y adaptar importar_bbdd_rsi.py a importar_bbdd_turismo.py
```

### 6. Actualizar sincronizar_todo
```python
# Agregar turismo al loop de subrubros
```

---

## 📈 Monitoreo

### Admin Django
Ver en http://localhost:8000/admin/importacion/

- **RegistroImportacion:** Auditoría de cada importación
- **ErrorImportacion:** Errores específicos por fila

### Logs
```bash
tail -f logs/importacion.log
```

### Dashboard (Futuro)
```python
# apps/importacion/views.py

class EstadoImportacionView(APIView):
    """Muestra estado de importaciones recientes"""
    def get(self, request):
        registros = RegistroImportacion.objects.all()[:10]
        return Response({
            'total_registros': sum(r.registros_importados for r in registros),
            'total_errores': sum(r.cantidad_errores for r in registros),
            'importaciones_recientes': [...]
        })
```

---

## 🚀 Próximos Pasos

1. ✅ Importadores implementados (Fase 2)
2. ⏳ Análisis descriptivo sobre datos importados (Fase 3)
3. ⏳ Cálculo de indicadores TDR (Fase 4)
4. ⏳ Proyecciones 25 años (Fase 5)
5. ⏳ Dashboard interactivo (Fase 6)

---

**Última actualización:** Mayo 2026  
**Mantener sincronizado con:** `config_bbdd_template.py`, modelos RSI/RCD/RSAD
