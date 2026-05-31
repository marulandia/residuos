"""
Importador específico para datos RCD (Residuos Construcción y Demolición).

Lee desde:
- /flourish_dashboard/bbdd/CALENDARIO/ (Calendarios constructivos por comuna)
"""

import pandas as pd
from django.core.exceptions import ValidationError
from .importador_base import ImportadorBase


class ImportadorRCD(ImportadorBase):
    """Importador de datos RCD desde BBDD."""
    
    @property
    def rubro_key(self) -> str:
        return 'RCD'
    
    @property
    def columnas_esperadas(self) -> list:
        """Columnas esperadas en Excel RCD."""
        return [
            'nombre_obra',
            'tipo_obra',  # Residencial, Comercial, Infraestructura, etc.
            'localidad',
            'toneladas_anuales',
            'clase_rcd',  # Según NCh3562: Clase A, B, C, D
            'material_predominante',
        ]
    
    def _validar_fila(self, row: pd.Series) -> None:
        """Validaciones específicas para RCD."""
        # Validar tipo obra
        tipos_validos = ['RESIDENCIAL', 'COMERCIAL', 'INFRAESTRUCTURA', 'INDUSTRIAL']
        if row.get('tipo_obra', '').upper() not in tipos_validos:
            raise ValidationError(f"Tipo obra no válido: {row.get('tipo_obra')}")
        
        # Validar clase RCD según NCh3562
        clases_validas = ['A', 'B', 'C', 'D']
        if row.get('clase_rcd', '').upper() not in clases_validas:
            raise ValidationError(f"Clase RCD no válida: {row.get('clase_rcd')}")
        
        # Validar toneladas positivo
        if row.get('toneladas_anuales', 0) <= 0:
            raise ValidationError("Toneladas debe ser > 0")
    
    def transformar_a_modelos(self, df: pd.DataFrame, campana: str = 'VERANO') -> list:
        """
        Transforma datos Excel a modelos ObraRCD y GeneracionRCD.
        
        Args:
            df: DataFrame limpio
            campana: 'VERANO' o 'INVIERNO'
        
        Returns:
            Lista de objetos GeneracionRCD creados
        """
        from apps.core.models import Campana, Rubro
        from apps.territorio.models import Localidad
        from apps.rcd.models import ObraRCD, GeneracionRCD
        
        registros_creados = []
        errores = []
        
        # Obtener/crear campaña
        campana_obj, _ = Campana.objects.get_or_create(
            nombre=f"{campana} 2024",
            tipo=campana
        )
        
        # Obtener/crear rubro
        rubro_obj, _ = Rubro.objects.get_or_create(
            codigo='RCD',
            tipo='RCD'
        )
        
        for idx, row in df.iterrows():
            try:
                # Obtener localidad
                localidad = Localidad.objects.filter(
                    nombre__iexact=row['localidad']
                ).first()
                
                if not localidad:
                    raise ValidationError(f"Localidad no encontrada: {row['localidad']}")
                
                # Crear obra RCD
                obra, created = ObraRCD.objects.get_or_create(
                    nombre=row['nombre_obra'],
                    localidad=localidad,
                    defaults={
                        'tipo_obra': row['tipo_obra'].upper(),
                    }
                )
                
                # Crear generación RCD
                generacion, created = GeneracionRCD.objects.get_or_create(
                    obra=obra,
                    campana=campana_obj,
                    rubro=rubro_obj,
                    defaults={
                        'toneladas': row['toneladas_anuales'],
                        'clase_nch3562': row['clase_rcd'].upper(),
                        'material_predominante': row.get('material_predominante', ''),
                    }
                )
                
                registros_creados.append(generacion)
                
            except Exception as e:
                errores.append({
                    'fila': idx + 1,
                    'error': str(e),
                    'obra': row.get('nombre_obra', 'N/A')
                })
        
        if errores:
            print(f"⚠️  {len(errores)} errores durante transformación RCD:")
            for error in errores:
                print(f"   Fila {error['fila']}: {error['error']}")
        
        return registros_creados
