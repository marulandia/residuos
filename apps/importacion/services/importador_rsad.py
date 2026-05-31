"""
Importador específico para datos RSAD (Residuos Sólidos Asimilables a Domiciliarios).

Lee desde:
- /flourish_dashboard/bbdd/SNIFA/ (Datos SNIFA)
"""

import pandas as pd
from django.core.exceptions import ValidationError
from .importador_base import ImportadorBase


class ImportadorRSAD(ImportadorBase):
    """Importador de datos RSAD desde BBDD."""
    
    @property
    def rubro_key(self) -> str:
        return 'RSAD'
    
    @property
    def columnas_esperadas(self) -> list:
        """Columnas esperadas en Excel RSAD."""
        return [
            'nombre_empresa',
            'rut',
            'localidad',
            'toneladas_anuales',
            'tipo_residuo',
            'destino_residuo',
        ]
    
    def _validar_fila(self, row: pd.Series) -> None:
        """Validaciones específicas para RSAD."""
        # Validar RUT
        if pd.isna(row.get('rut')):
            raise ValidationError("RUT no puede estar vacío")
        
        # Validar toneladas positivo
        if row.get('toneladas_anuales', 0) <= 0:
            raise ValidationError("Toneladas debe ser > 0")
    
    def transformar_a_modelos(self, df: pd.DataFrame, campana: str = 'VERANO') -> list:
        """
        Transforma datos Excel a modelos EmpresaASAD y GeneracionRSAD.
        
        Args:
            df: DataFrame limpio
            campana: 'VERANO' o 'INVIERNO'
        
        Returns:
            Lista de objetos GeneracionRSAD creados
        """
        from apps.core.models import Campana, Rubro
        from apps.territorio.models import Localidad
        from apps.rsad.models import EmpresaASAD, GeneracionRSAD
        
        registros_creados = []
        errores = []
        
        # Obtener/crear campaña
        campana_obj, _ = Campana.objects.get_or_create(
            nombre=f"{campana} 2024",
            tipo=campana
        )
        
        # Obtener/crear rubro
        rubro_obj, _ = Rubro.objects.get_or_create(
            codigo='RSAD',
            tipo='RSAD'
        )
        
        for idx, row in df.iterrows():
            try:
                # Obtener localidad
                localidad = Localidad.objects.filter(
                    nombre__iexact=row['localidad']
                ).first()
                
                if not localidad:
                    raise ValidationError(f"Localidad no encontrada: {row['localidad']}")
                
                # Crear empresa RSAD
                empresa, created = EmpresaASAD.objects.get_or_create(
                    rut=row['rut'],
                    defaults={
                        'nombre': row['nombre_empresa'],
                        'localidad': localidad,
                    }
                )
                
                # Crear generación RSAD
                generacion, created = GeneracionRSAD.objects.get_or_create(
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
            print(f"⚠️  {len(errores)} errores durante transformación RSAD:")
            for error in errores:
                print(f"   Fila {error['fila']}: {error['error']}")
        
        return registros_creados
