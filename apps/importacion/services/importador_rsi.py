"""
Importador específico para datos RSI (Residuos Industriales).

Lee desde:
- /flourish_dashboard/bbdd/AGROPECUARIO/ (RSI Silvoagropecuario)
- /flourish_dashboard/bbdd/PESCA Y ACUICULTURA/ (RSI Pesca-Acuicultura)
- /flourish_dashboard/bbdd/FORESTAL/ (RSI Forestal)
"""

import pandas as pd
from django.core.exceptions import ValidationError
from .importador_base import ImportadorBase


class ImportadorRSI(ImportadorBase):
    """Importador de datos RSI desde BBDD por subrubro."""
    
    @property
    def rubro_key(self) -> str:
        """Clave de configuración para rutas BBDD."""
        # Puede ser sobrescrito según subrubro
        return 'RSI_AGROPECUARIO'
    
    @property
    def columnas_esperadas(self) -> list:
        """Columnas mínimas esperadas en Excel RSI."""
        return [
            'nombre_empresa',
            'rut',
            'localidad',
            'toneladas_anuales',
            'tipo_residuo',
            'destino_residuo',
        ]
    
    def __init__(self, subrubro: str = 'SILVIC', ruta_bbdd: str = None):
        """
        Inicializa importador RSI.
        
        Args:
            subrubro: 'SILVIC', 'ACUI', 'PESCA', 'AGRI', 'GANA'
            ruta_bbdd: Ruta opcional
        """
        self.subrubro = subrubro
        self._set_ruta_por_subrubro()
        super().__init__(ruta_bbdd)
    
    def _set_ruta_por_subrubro(self):
        """Mapea subrubro a carpeta BBDD."""
        from django.conf import settings
        mapeo = settings.MAPEO_SUBRUBROS.get(self.subrubro, 'RSI_AGROPECUARIO')
        self._rubro_key = mapeo
    
    @property
    def rubro_key(self) -> str:
        return self._rubro_key
    
    def _validar_fila(self, row: pd.Series) -> None:
        """Validaciones específicas para RSI."""
        # Validar RUT
        if pd.isna(row.get('rut')):
            raise ValidationError("RUT no puede estar vacío")
        
        # Validar toneladas positivo
        if row.get('toneladas_anuales', 0) <= 0:
            raise ValidationError("Toneladas debe ser > 0")
        
        # Validar localidad existe
        localidad = row.get('localidad')
        if pd.isna(localidad):
            raise ValidationError("Localidad no puede estar vacía")
    
    def transformar_a_modelos(self, df: pd.DataFrame, campana: str = 'VERANO') -> list:
        """
        Transforma datos Excel a modelos EmpresaRSI y GeneracionRSI.
        
        Args:
            df: DataFrame limpio
            campana: 'VERANO' o 'INVIERNO'
        
        Returns:
            Lista de objetos GeneracionRSI creados
        """
        from apps.core.models import Campana, Rubro
        from apps.territorio.models import Localidad
        from apps.rsi.models import EmpresaRSI, GeneracionRSI
        
        registros_creados = []
        errores = []
        
        # Obtener/crear campaña
        campana_obj, _ = Campana.objects.get_or_create(
            nombre=f"{campana} 2024",
            tipo=campana
        )
        
        # Obtener/crear rubro
        rubro_obj, _ = Rubro.objects.get_or_create(
            codigo=self.subrubro,
            tipo='RSI'
        )
        
        for idx, row in df.iterrows():
            try:
                # Obtener o crear localidad
                localidad = Localidad.objects.filter(
                    nombre__iexact=row['localidad']
                ).first()
                
                if not localidad:
                    raise ValidationError(f"Localidad no encontrada: {row['localidad']}")
                
                # Crear empresa RSI
                empresa, created = EmpresaRSI.objects.get_or_create(
                    rut=row['rut'],
                    defaults={
                        'nombre': row['nombre_empresa'],
                        'localidad': localidad,
                        'subrubro': self.subrubro,
                    }
                )
                
                # Crear generación
                generacion, created = GeneracionRSI.objects.get_or_create(
                    empresa=empresa,
                    campana=campana_obj,
                    rubro=rubro_obj,
                    defaults={
                        'toneladas': row['toneladas_anuales'],
                        'tipo_residuo': row.get('tipo_residuo', ''),
                        'destino_residuo': row.get('destino_residuo', ''),
                    }
                )
                
                registros_creados.append(generacion)
                
            except Exception as e:
                errores.append({
                    'fila': idx + 1,
                    'error': str(e),
                    'empresa': row.get('nombre_empresa', 'N/A')
                })
        
        if errores:
            print(f"⚠️  {len(errores)} errores durante transformación:")
            for error in errores:
                print(f"   Fila {error['fila']}: {error['error']}")
        
        return registros_creados


class ImportadorRSIAgropecuario(ImportadorRSI):
    """Importador específico RSI Silvoagropecuario."""
    def __init__(self, ruta_bbdd: str = None):
        super().__init__(subrubro='SILVIC', ruta_bbdd=ruta_bbdd)


class ImportadorRSIPesca(ImportadorRSI):
    """Importador específico RSI Pesca-Acuicultura."""
    def __init__(self, ruta_bbdd: str = None):
        super().__init__(subrubro='ACUI', ruta_bbdd=ruta_bbdd)
