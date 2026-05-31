"""
Importador Agropecuario: Silvicultura, Agricultura, Ganadería
"""

import pandas as pd
from django.core.exceptions import ValidationError
from .importador_rubro_base import ImportadorRubroBase


class ImportadorAgropecuario(ImportadorRubroBase):
    """
    Importador para rubro AGROPECUARIO.
    
    Subrubros:
    - SILVIC (Silvicultura/Forestal)
    - AGRI (Agricultura)
    - GANA (Ganadería)
    """
    
    @property
    def rubro_bbdd_key(self) -> str:
        return 'AGROPECUARIO'
    
    @property
    def rubro_codigo(self) -> str:
        return 'AGROPEC'
    
    @property
    def subrubros(self) -> list:
        return ['SILVIC', 'AGRI', 'GANA']
    
    @property
    def esquema_produccion(self) -> dict:
        """Variables de producción esperadas por subrubro."""
        return {
            'SILVIC': {
                'columnas_base': ['localidad', 'superficie_ha', 'volumen_m3', 'empleos'],
                'tipos_residuos_genera': ['RSI', 'RPM'],
            },
            'AGRI': {
                'columnas_base': ['localidad', 'superficie_ha', 'produccion_ton', 'empleos'],
                'tipos_residuos_genera': ['RSI', 'RSAD'],
            },
            'GANA': {
                'columnas_base': ['localidad', 'numero_cabezas', 'produccion_carne_ton', 'empleos'],
                'tipos_residuos_genera': ['RSI', 'RSAD'],
            },
        }
    
    @property
    def esquema_generacion(self) -> dict:
        """Estructura de residuos generados."""
        return {
            'SILVIC': {
                'RSI_NO_PELIGROSO': {
                    'columnas': [
                        'localidad', 'aserrín_ton', 'corteza_ton', 'astillas_ton',
                        'destino_reciclaje_pct', 'destino_valorizacion_pct', 'destino_df_pct'
                    ],
                    'clasificaciones': ['NPR_ORG', 'NPR_MADERA'],
                },
                'RPM_PELIGROSO': {
                    'columnas': ['localidad', 'aceites_ton', 'maderas_tratadas_ton'],
                    'clasificaciones': ['PEL_QUIM', 'PEL_MADERA'],
                }
            },
            'AGRI': {
                'RSI_NO_PELIGROSO': {
                    'columnas': [
                        'localidad', 'residuos_cosecha_ton', 'estiercol_ton',
                        'destino_compostaje_pct', 'destino_alimentacion_pct', 'destino_df_pct'
                    ],
                    'clasificaciones': ['NPR_ORG', 'NPR_AGRI'],
                },
                'RSAD': {
                    'columnas': ['localidad', 'empaque_ton', 'residuos_mercado_ton'],
                    'clasificaciones': ['RSAD_AGR'],
                }
            },
            'GANA': {
                'RSI_NO_PELIGROSO': {
                    'columnas': ['localidad', 'estiercol_ton', 'huesos_ton'],
                    'clasificaciones': ['NPR_ORG', 'NPR_GANA'],
                },
                'RSAD': {
                    'columnas': ['localidad', 'sangre_ton', 'residuos_faena_ton'],
                    'clasificaciones': ['RSAD_GANA'],
                }
            }
        }
    
    def importar_variables_produccion(
        self,
        df: pd.DataFrame,
        subrubro: str,
        campana: str
    ) -> list:
        """Importa variables de producción agropecuaria."""
        from apps.core.models import Rubro, Campana, VariablesProduccion
        from apps.territorio.models import Localidad
        
        registros_creados = []
        errores = []
        
        # Obtener/crear objetos relacionados
        try:
            rubro = Rubro.objects.get(codigo=subrubro)
        except Rubro.DoesNotExist:
            raise ValidationError(f"Rubro no existe: {subrubro}")
        
        try:
            campana_obj = Campana.objects.get(tipo=campana)
        except Campana.DoesNotExist:
            raise ValidationError(f"Campaña no existe: {campana}")
        
        # Procesar cada fila
        for idx, row in df.iterrows():
            try:
                localidad_nombre = row.get('localidad')
                if pd.isna(localidad_nombre):
                    continue
                
                localidad = Localidad.objects.filter(
                    nombre__iexact=localidad_nombre
                ).first()
                
                if not localidad:
                    errores.append({
                        'fila': idx + 1,
                        'error': f"Localidad no encontrada: {localidad_nombre}"
                    })
                    continue
                
                # Extraer variables según subrubro
                if subrubro == 'SILVIC':
                    datos = {
                        'superficie_ha': float(row.get('superficie_ha', 0)),
                        'volumen_m3': float(row.get('volumen_m3', 0)),
                        'empleos': int(row.get('empleos', 0)),
                    }
                elif subrubro == 'AGRI':
                    datos = {
                        'superficie_ha': float(row.get('superficie_ha', 0)),
                        'produccion_ton': float(row.get('produccion_ton', 0)),
                        'empleos': int(row.get('empleos', 0)),
                    }
                elif subrubro == 'GANA':
                    datos = {
                        'numero_cabezas': int(row.get('numero_cabezas', 0)),
                        'produccion_carne_ton': float(row.get('produccion_carne_ton', 0)),
                        'empleos': int(row.get('empleos', 0)),
                    }
                else:
                    continue
                
                # Crear/actualizar VariablesProduccion
                var_prod, created = VariablesProduccion.objects.update_or_create(
                    rubro=rubro,
                    campana=campana_obj,
                    localidad=localidad,
                    defaults={
                        'datos': datos,
                        'fuente_dato': 'ENCUESTA',
                    }
                )
                
                registros_creados.append(var_prod)
                
            except Exception as e:
                errores.append({
                    'fila': idx + 1,
                    'error': str(e),
                    'localidad': row.get('localidad', 'N/A')
                })
        
        if errores:
            print(f"⚠️  {len(errores)} errores en importación de producción:")
            for err in errores[:5]:
                print(f"   Fila {err.get('fila', '?')}: {err['error']}")
        
        return registros_creados
    
    def importar_generacion_residuos(
        self,
        df: pd.DataFrame,
        subrubro: str,
        campana: str
    ) -> list:
        """Importa datos de generación de residuos."""
        from apps.core.models import (
            Rubro, Campana, Peligrosidad, TipoResiduo, GeneracionResiduo
        )
        from apps.territorio.models import Localidad
        
        registros_creados = []
        errores = []
        
        # Obtener objetos relacionados
        rubro = Rubro.objects.get(codigo=subrubro)
        campana_obj = Campana.objects.get(tipo=campana)
        
        # Procesar cada fila
        for idx, row in df.iterrows():
            try:
                localidad_nombre = row.get('localidad')
                if pd.isna(localidad_nombre):
                    continue
                
                localidad = Localidad.objects.filter(
                    nombre__iexact=localidad_nombre
                ).first()
                
                if not localidad:
                    errores.append({
                        'fila': idx + 1,
                        'error': f"Localidad no encontrada: {localidad_nombre}"
                    })
                    continue
                
                # Procesar residuos según subrubro
                if subrubro == 'SILVIC':
                    # RSI No Peligroso
                    for clasificacion, ton_col in [
                        ('NPR_ORG', 'aserrín_ton'),
                        ('NPR_MADERA', 'corteza_ton'),
                    ]:
                        tons = float(row.get(ton_col, 0))
                        if tons > 0:
                            # Energía
                            gen_energia = GeneracionResiduo.objects.create(
                                campana=campana_obj,
                                rubro=rubro,
                                peligrosidad=Peligrosidad.objects.get(codigo='NPEL'),
                                tipo_residuo=TipoResiduo.objects.get(codigo='RSI'),
                                localidad=localidad,
                                cantidad=tons * 0.5,  # 50%
                                clasificacion=clasificacion,
                                destino='VAL',
                                escenario='CEN',
                                fuente_dato='ESTIMACION',
                            )
                            registros_creados.append(gen_energia)
                
                elif subrubro == 'AGRI':
                    # RSI No Peligroso
                    tons_residuo = float(row.get('residuos_cosecha_ton', 0))
                    if tons_residuo > 0:
                        gen = GeneracionResiduo.objects.create(
                            campana=campana_obj,
                            rubro=rubro,
                            peligrosidad=Peligrosidad.objects.get(codigo='NPEL'),
                            tipo_residuo=TipoResiduo.objects.get(codigo='RSI'),
                            localidad=localidad,
                            cantidad=tons_residuo,
                            clasificacion='NPR_ORG',
                            destino='REC',
                            escenario='CEN',
                            fuente_dato='ESTIMACION',
                        )
                        registros_creados.append(gen)
                
                elif subrubro == 'GANA':
                    # RSI No Peligroso
                    tons_estiercol = float(row.get('estiercol_ton', 0))
                    if tons_estiercol > 0:
                        gen = GeneracionResiduo.objects.create(
                            campana=campana_obj,
                            rubro=rubro,
                            peligrosidad=Peligrosidad.objects.get(codigo='NPEL'),
                            tipo_residuo=TipoResiduo.objects.get(codigo='RSI'),
                            localidad=localidad,
                            cantidad=tons_estiercol,
                            clasificacion='NPR_ORG',
                            destino='REC',  # Compostaje
                            escenario='CEN',
                            fuente_dato='ESTIMACION',
                        )
                        registros_creados.append(gen)
                
            except Exception as e:
                errores.append({
                    'fila': idx + 1,
                    'error': str(e),
                    'localidad': row.get('localidad', 'N/A')
                })
        
        if errores:
            print(f"⚠️  {len(errores)} errores en importación de generación:")
            for err in errores[:5]:
                print(f"   Fila {err.get('fila', '?')}: {err['error']}")
        
        return registros_creados
