"""
Importador por Rubro - Estructura Correcta
Lee desde /bbdd/{RUBRO}/ y carga VariablesProduccion + GeneracionResiduo
"""

from pathlib import Path
from abc import ABC, abstractmethod
from datetime import datetime
import pandas as pd
from django.core.exceptions import ValidationError
from django.conf import settings


class ImportadorRubroBase(ABC):
    """
    Clase base para importadores organizados por RUBRO.
    
    Cada rubro importa:
    1. Variables de producción (superficie, volumen, empleos, etc.)
    2. Generación de residuos (por peligrosidad + tipo)
    """
    
    def __init__(self, ruta_bbdd: str = None):
        """
        Inicializa importador de rubro.
        
        Args:
            ruta_bbdd: Ruta a carpeta del rubro. Si es None, usa settings.RUTA_BBDD
        """
        if ruta_bbdd:
            self.ruta_bbdd = Path(ruta_bbdd)
        else:
            from django.conf import settings
            self.ruta_bbdd = settings.RUTA_BBDD.get(self.rubro_bbdd_key)
        
        if not self.ruta_bbdd.exists():
            raise FileNotFoundError(f"Carpeta BBDD no existe: {self.ruta_bbdd}")
    
    @property
    @abstractmethod
    def rubro_bbdd_key(self) -> str:
        """Clave de ruta en settings: 'AGROPECUARIO', 'PESCA', 'CONSTRUCCION', etc."""
        pass
    
    @property
    @abstractmethod
    def rubro_codigo(self) -> str:
        """Código del rubro: 'SILVIC', 'AGRI', 'CONSTRUC', etc."""
        pass
    
    @property
    @abstractmethod
    def subrubros(self) -> list:
        """Lista de subrubros en este rubro. Ej: ['SILVIC', 'AGRI', 'GANA']"""
        pass
    
    @property
    @abstractmethod
    def esquema_produccion(self) -> dict:
        """
        Esquema esperado de variables de producción.
        
        Ejemplo:
        {
            'SILVIC': {
                'columnas_base': ['localidad', 'superficie_ha', 'volumen_m3', 'empleos'],
                'tipo_residuos_genera': ['RSI', 'RPM'],
            },
            'AGRI': {
                'columnas_base': ['localidad', 'superficie_ha', 'produccion_ton', 'empleos'],
                'tipo_residuos_genera': ['RSI', 'RSAD'],
            }
        }
        """
        pass
    
    @property
    @abstractmethod
    def esquema_generacion(self) -> dict:
        """
        Esquema de generación de residuos.
        
        Ejemplo para Silvicultura:
        {
            'RSI_NO_PELIGROSO': {
                'columnas': [
                    'localidad', 'aserrín_ton', 'corteza_ton', 'astillas_ton',
                    'destino_reciclaje_pct', 'destino_valorizacion_pct', 'destino_df_pct'
                ],
                'clasificaciones': ['NPR_ORG', 'NPR_OTRO'],
            },
            'RPM_PELIGROSO': {
                'columnas': ['localidad', 'aceites_ton', 'maderas_tratadas_ton'],
                'clasificaciones': ['PEL_QUIM'],
            }
        }
        """
        pass
    
    def cargar_archivos_disponibles(self) -> dict:
        """Retorna dict de archivos Excel encontrados organizados por tipo."""
        archivos = {
            'produccion': [],
            'generacion': [],
        }
        
        for xlsx in self.ruta_bbdd.glob("*.xlsx"):
            nombre = xlsx.name.lower()
            if any(x in nombre for x in ['produccion', 'variables', '_v.xlsx', '_variables']):
                archivos['produccion'].append(xlsx)
            elif any(x in nombre for x in ['generacion', 'residuos', '_i.xlsx', '_residuos']):
                archivos['generacion'].append(xlsx)
        
        # Ordenar por fecha (más reciente primero)
        for lista in archivos.values():
            lista.sort(key=lambda x: x.stat().st_mtime, reverse=True)
        
        return archivos
    
    def leer_excel(self, ruta_archivo: Path, hoja: int = 0) -> pd.DataFrame:
        """Lee Excel y normaliza nombres de columnas."""
        if not ruta_archivo.exists():
            raise FileNotFoundError(f"Archivo no encontrado: {ruta_archivo}")
        
        try:
            df = pd.read_excel(ruta_archivo, sheet_name=hoja)
        except Exception as e:
            raise ValueError(f"Error al leer Excel: {e}")
        
        # Normalizar nombres de columnas
        df.columns = df.columns.str.strip().str.lower().str.replace(' ', '_')
        
        # Eliminar filas completamente vacías
        df = df.dropna(how='all')
        
        return df
    
    def limpiar_datos(self, df: pd.DataFrame) -> pd.DataFrame:
        """Limpia y normaliza datos."""
        # Limpiar espacios en strings
        for col in df.select_dtypes(include=['object']).columns:
            if df[col].dtype == 'object':
                df[col] = df[col].astype(str).str.strip()
        
        return df
    
    @abstractmethod
    def importar_variables_produccion(
        self, 
        df: pd.DataFrame, 
        subrubro: str,
        campana: str
    ) -> list:
        """
        Transforma datos de producción a VariablesProduccion.
        
        Args:
            df: DataFrame con datos de producción
            subrubro: Código del subrubro (SILVIC, AGRI, etc.)
            campana: VERANO o INVIERNO
        
        Returns:
            Lista de objetos VariablesProduccion creados
        """
        pass
    
    @abstractmethod
    def importar_generacion_residuos(
        self,
        df: pd.DataFrame,
        subrubro: str,
        campana: str
    ) -> list:
        """
        Transforma datos de generación a GeneracionResiduo.
        
        Args:
            df: DataFrame con datos de generación
            subrubro: Código del subrubro
            campana: VERANO o INVIERNO
        
        Returns:
            Lista de objetos GeneracionResiduo creados
        """
        pass
    
    def importar(
        self,
        subrubro: str = None,
        campana: str = 'VERANO',
        archivo_produccion: str = None,
        archivo_generacion: str = None
    ) -> dict:
        """
        Ejecuta importación completa de un subrubro.
        
        Args:
            subrubro: Código subrubro (si None, intenta importar todos)
            campana: VERANO o INVIERNO
            archivo_produccion: Nombre archivo específico
            archivo_generacion: Nombre archivo específico
        
        Returns:
            Dict con resultado de importación
        """
        resultado = {
            'exito': False,
            'rubro': self.rubro_bbdd_key,
            'subrubro': subrubro,
            'campana': campana,
            'variables_produccion_creadas': 0,
            'generacion_residuos_creadas': 0,
            'errores': [],
            'timestamp': datetime.now(),
        }
        
        try:
            archivos = self.cargar_archivos_disponibles()
            
            # Importar variables de producción
            if archivos['produccion']:
                ruta_prod = (
                    Path(self.ruta_bbdd) / archivo_produccion
                    if archivo_produccion
                    else archivos['produccion'][0]
                )
                
                df_produccion = self.leer_excel(ruta_prod)
                df_produccion = self.limpiar_datos(df_produccion)
                
                registros_prod = self.importar_variables_produccion(
                    df_produccion, subrubro, campana
                )
                resultado['variables_produccion_creadas'] = len(registros_prod)
            
            # Importar generación de residuos
            if archivos['generacion']:
                ruta_gen = (
                    Path(self.ruta_bbdd) / archivo_generacion
                    if archivo_generacion
                    else archivos['generacion'][0]
                )
                
                df_generacion = self.leer_excel(ruta_gen)
                df_generacion = self.limpiar_datos(df_generacion)
                
                registros_gen = self.importar_generacion_residuos(
                    df_generacion, subrubro, campana
                )
                resultado['generacion_residuos_creadas'] = len(registros_gen)
            
            resultado['exito'] = True
            
        except Exception as e:
            resultado['errores'] = [{'error': str(e)}]
            resultado['exito'] = False
        
        return resultado
