"""
Management command: python manage.py importar_bbdd_rsi
Importa datos RSI desde /flourish_dashboard/bbdd/AGROPECUARIO, PESCA Y ACUICULTURA, FORESTAL
"""

from django.core.management.base import BaseCommand, CommandError
from django.utils.timezone import now
from apps.importacion.services.importador_rsi import ImportadorRSI
from apps.importacion.models import RegistroImportacion, ErrorImportacion


class Command(BaseCommand):
    help = "Importa datos RSI desde carpetas BBDD por subrubro"
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--subrubro',
            type=str,
            default='SILVIC',
            choices=['SILVIC', 'AGRI', 'GANA', 'ACUI', 'PESCA'],
            help='Subrubro RSI a importar'
        )
        parser.add_argument(
            '--campana',
            type=str,
            default='VERANO',
            choices=['VERANO', 'INVIERNO'],
            help='Campaña (VERANO o INVIERNO)'
        )
        parser.add_argument(
            '--archivo',
            type=str,
            default=None,
            help='Nombre archivo específico (si no, usa el más reciente)'
        )
        parser.add_argument(
            '--registrar',
            action='store_true',
            help='Registrar importación en BD'
        )
    
    def handle(self, *args, **options):
        subrubro = options['subrubro']
        campana = options['campana']
        archivo = options['archivo']
        registrar = options['registrar']
        
        self.stdout.write(self.style.HTTP_INFO(f"\n🔄 Importando RSI ({subrubro})..."))
        self.stdout.write(f"   Campaña: {campana}")
        if archivo:
            self.stdout.write(f"   Archivo: {archivo}\n")
        
        try:
            # Crear importador
            importador = ImportadorRSI(subrubro=subrubro)
            
            # Obtener archivos disponibles
            archivos_disponibles = importador.cargar_archivos_disponibles()
            self.stdout.write(f"   Archivos disponibles: {len(archivos_disponibles)}")
            for f in archivos_disponibles[:5]:  # Mostrar 5 primeros
                self.stdout.write(f"      - {f.name}")
            
            # Ejecutar importación
            resultado = importador.importar(
                nombre_archivo=archivo,
                campana=campana
            )
            
            # Mostrar resultados
            if resultado['exito']:
                self.stdout.write(self.style.SUCCESS(
                    f"\n✓ Importación completada"
                ))
                self.stdout.write(f"  Archivo: {resultado['archivo']}")
                self.stdout.write(f"  Registros creados: {resultado['registros_creados']}")
                
                if resultado['errores']:
                    self.stdout.write(self.style.WARNING(
                        f"\n⚠️  Se encontraron {len(resultado['errores'])} errores:"
                    ))
                    for error in resultado['errores'][:10]:  # Mostrar primeros 10
                        self.stdout.write(f"   Fila {error.get('fila', '?')}: {error['error']}")
                
                # Registrar en BD si se solicita
                if registrar and resultado['registros_creados'] > 0:
                    registro = RegistroImportacion.objects.create(
                        rubro='RSI',
                        subrubro=subrubro,
                        campana=campana,
                        nombre_archivo=resultado['archivo'],
                        registros_importados=resultado['registros_creados'],
                        cantidad_errores=len(resultado['errores']),
                        estado='COMPLETADO' if not resultado['errores'] else 'COMPLETADO_CON_ERRORES',
                    )
                    self.stdout.write(f"\n  Registro en BD: #{registro.id}")
                
            else:
                self.stdout.write(self.style.ERROR(
                    f"\n✗ Importación fallida"
                ))
                if resultado['errores']:
                    for error in resultado['errores']:
                        self.stdout.write(f"  Error: {error['error']}")
                raise CommandError("Importación falló")
            
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"\n✗ Error: {str(e)}"))
            raise CommandError(str(e))
