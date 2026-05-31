"""
Base clase para importadores de datos desde BBDD por rubros.

Cada importador hereda de esta clase y define:
- ruta_bbdd: Dónde están los archivos Excel
- columnas_esperadas: Estructura del Excel
- modelo: Modelo Django asociado
"""

from pathlib import Path
from abc import ABC, abstractmethod
from datetime import datetime
import pandas as pd
from django.core.exceptions import ValidationError


class ImportadorBase(ABC):
    """Clase base para importadores de datos de rubros específicos."""
    
    def __init__(self, ruta_bbdd: str = None):
        """
        Inicializa el importador.
        
        Args:
            ruta_bbdd: Ruta a carpeta BBDD. Si es None, usa settings.RUTA_BBDD
        """
        if ruta_bbdd:
            self.ruta_bbdd = Path(ruta_bbdd)
        else:
            from django.conf import settings
            self.ruta_bbdd = settings.RUTA_BBDD.get(self.rubro_key)
        
        if not self.ruta_bbdd.exists():
            raise FileNotFoundError(f"Carpeta BBDD no existe: {self.ruta_bbdd}")
    
    @property
    @abstractmethod
    def rubro_key(self) -> str:
        """Clave del rubro (ej: 'RSI_AGROPECUARIO', 'RCD', 'RSAD')"""
        pass
    
    @property
    @abstractmethod
    def columnas_esperadas(self) -> list:
        """Lista de columnas que se espera encontrar en Excel"""
        pass
    
    def cargar_archivos_disponibles(self) -> list:
        """Retorna lista de archivos Excel en la carpeta BBDD."""
        return sorted(self.ruta_bbdd.glob("*.xlsx"), key=lambda x: x.stat().st_mtime, reverse=True)
    
    def validar_estructura(self, df: pd.DataFrame) -> bool:
        """Valida que el DataFrame tenga las columnas esperadas."""
        columnas_faltantes = set(self.columnas_esperadas) - set(df.columns)
        if columnas_faltantes:
            raise ValidationError(
                f"Columnas faltantes: {columnas_faltantes}. "
                f"Esperadas: {self.columnas_esperadas}"
            )
        return True
    
    def leer_excel(self, ruta_archivo: Path, hoja: int = 0) -> pd.DataFrame:
        """
        Lee archivo Excel y valida estructura.
        
        Args:
            ruta_archivo: Ruta al archivo
            hoja: Número de hoja (default 0 = primera)
        
        Returns:
            DataFrame validado
        """
        if not ruta_archivo.exists():
            raise FileNotFoundError(f"Archivo no encontrado: {ruta_archivo}")
        
        try:
            df = pd.read_excel(ruta_archivo, sheet_name=hoja)
        except Exception as e:
            raise ValueError(f"Error al leer Excel: {e}")
        
        # Limpiar espacios en nombres de columnas
        df.columns = df.columns.str.strip()
        
        # Validar estructura
        self.validar_estructura(df)
        
        return df
    
    def limpiar_datos(self, df: pd.DataFrame) -> pd.DataFrame:
        """Limpia y normaliza datos (elimina nulos, espacios, etc)."""
        # Eliminar filas completamente vacías
        df = df.dropna(how='all')
        
        # Limpiar espacios en strings
        for col in df.select_dtypes(include=['object']).columns:
            df[col] = df[col].str.strip() if df[col].dtype == 'object' else df[col]
        
        return df
    
    def detectar_errores(self, df: pd.DataFrame) -> list:
        """Detecta valores inválidos o inconsistentes."""
        errores = []
        for idx, row in df.iterrows():
            try:
                self._validar_fila(row)
            except ValidationError as e:
                errores.append({
                    'fila': idx + 1,
                    'error': str(e),
                    'valores': row.to_dict()
                })
        return errores
    
    def _validar_fila(self, row: pd.Series) -> None:
        """Valida una fila. Override en subclases para validaciones específicas."""
        pass
    
    @abstractmethod
    def transformar_a_modelos(self, df: pd.DataFrame, campana: str = 'VERANO') -> list:
        """
        Transforma filas de DataFrame a objetos Django.
        
        Args:
            df: DataFrame limpio
            campana: 'VERANO' o 'INVIERNO'
        
        Returns:
            Lista de objetos Django creados
        
        Nota: Debe implementarse en cada subclase
        """
        pass
    
    def importar(self, nombre_archivo: str = None, campana: str = 'VERANO', hoja: int = 0) -> dict:
        """
        Ejecuta flujo completo de importación.
        
        Args:
            nombre_archivo: Nombre específico o None (usa más reciente)
            campana: 'VERANO' o 'INVIERNO'
            hoja: Número de hoja del Excel
        
        Returns:
            Dict con resultado de importación
        """
        resultado = {
            'exito': False,
            'archivo': None,
            'campana': campana,
            'registros_creados': 0,
            'errores': [],
            'timestamp': datetime.now(),
            'detalles': None
        }
        
        try:
            # Seleccionar archivo
            if nombre_archivo:
                ruta = self.ruta_bbdd / nombre_archivo
            else:
                archivos = self.cargar_archivos_disponibles()
                if not archivos:
                    raise FileNotFoundError(f"No hay archivos Excel en {self.ruta_bbdd}")
                ruta = archivos[0]
            
            resultado['archivo'] = ruta.name
            
            # Leer y limpiar
            df = self.leer_excel(ruta, hoja)
            df = self.limpiar_datos(df)
            
            # Detectar errores
            errores = self.detectar_errores(df)
            if errores:
                resultado['errores'] = errores
                # Continuar pero registrar errores
            
            # Transformar e importar
            registros = self.transformar_a_modelos(df, campana)
            resultado['registros_creados'] = len(registros)
            resultado['exito'] = True
            
        except Exception as e:
            resultado['errores'] = [{'error': str(e)}]
            resultado['exito'] = False
        
        return resultado
