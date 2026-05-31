# ============================================================================
# CONFIGURACIÓN DE RUTAS BBDD POR RUBROS
# ============================================================================
# 
# Este archivo contiene la configuración de rutas hacia las carpetas de
# bases de datos externas (/flourish_dashboard/bbdd/) que alimentan los
# módulos de importación.
#
# Agregar estas líneas a config/settings/base.py o config/settings/production.py
#

from pathlib import Path

# Ruta raíz a carpetas de BBDD externas
BBDD_ROOT = Path(__file__).resolve().parent.parent.parent / "flourish_dashboard" / "bbdd"

# Mapeo de rubros a carpetas BBDD
RUTA_BBDD = {
    'RSI_AGROPECUARIO': BBDD_ROOT / "AGROPECUARIO",
    'RSI_PESCA': BBDD_ROOT / "PESCA Y ACUICULTURA",
    'RSI_FORESTAL': BBDD_ROOT / "FORESTAL",
    'RCD': BBDD_ROOT / "CALENDARIO",
    'RSAD': BBDD_ROOT / "SNIFA",
    'PROYECCIONES': BBDD_ROOT / "PROYECCIONES",
    'RETC': BBDD_ROOT / "RETC AYSEN",
}

# Mapeo de subrubros RSI a carpeta BBDD
MAPEO_SUBRUBROS = {
    'SILVIC': 'RSI_AGROPECUARIO',        # Silvicultura
    'AGRI': 'RSI_AGROPECUARIO',          # Agricultura
    'GANA': 'RSI_AGROPECUARIO',          # Ganadería
    'ACUI': 'RSI_PESCA',                 # Acuicultura
    'PESCA': 'RSI_PESCA',                # Pesca extractiva
    'FORESTAL': 'RSI_FORESTAL',          # Forestal
    'RCD': 'RCD',
    'RSAD': 'RSAD',
}

# Columnas esperadas por rubro (para validación)
ESQUEMA_EXCEL = {
    'RSI': [
        'nombre_empresa',
        'rut',
        'localidad',
        'toneladas_anuales',
        'tipo_residuo',
        'destino_residuo',
    ],
    'RCD': [
        'nombre_obra',
        'tipo_obra',
        'localidad',
        'toneladas_anuales',
        'clase_rcd',
        'material_predominante',
    ],
    'RSAD': [
        'nombre_empresa',
        'rut',
        'localidad',
        'toneladas_anuales',
        'tipo_residuo',
        'destino_residuo',
    ],
}

# Validar que todas las carpetas existen
BBDD_FOLDERS_CHECK = {}
for rubro, ruta in RUTA_BBDD.items():
    if ruta.exists():
        BBDD_FOLDERS_CHECK[rubro] = "✓ OK"
    else:
        BBDD_FOLDERS_CHECK[rubro] = "⚠️ NO EXISTE"
