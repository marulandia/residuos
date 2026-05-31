"""
Management command: python manage.py importar_bbdd_rsad
Importa datos RSAD desde /flourish_dashboard/bbdd/SNIFA
"""

from django.core.management.base import BaseCommand, CommandError
from apps.importacion.services.importador_rsad import ImportadorRSAD
from apps.importacion.models import RegistroImportacion


class Command(BaseCommand):
    help = "Importa datos RSAD desde carpeta BBDD SNIFA"
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--campana',
            type=str,
            default='VERANO',
            choices=['VERANO', 'INVIERNO'],
            help='Campaña'
        )
        parser.add_argument(
            '--archivo',
            type=str,
            default=None,
            help='Archivo específico'
        )
        parser.add_argument(
            '--registrar',
            action='store_true',
            help='Registrar en BD'
        )
    
    def handle(self, *args, **options):
        campana = options['campana']
        archivo = options['archivo']
        registrar = options['registrar']
        
        self.stdout.write(self.style.HTTP_INFO(f"\n🔄 Importando RSAD..."))
        self.stdout.write(f"   Campaña: {campana}\n")
        
        try:
            importador = ImportadorRSAD()
            resultado = importador.importar(
                nombre_archivo=archivo,
                campana=campana
            )
            
            if resultado['exito']:
                self.stdout.write(self.style.SUCCESS(f"✓ Importación completada"))
                self.stdout.write(f"  Registros: {resultado['registros_creados']}")
                
                if registrar and resultado['registros_creados'] > 0:
                    RegistroImportacion.objects.create(
                        rubro='RSAD',
                        campana=campana,
                        nombre_archivo=resultado['archivo'],
                        registros_importados=resultado['registros_creados'],
                        cantidad_errores=len(resultado['errores']),
                        estado='COMPLETADO' if not resultado['errores'] else 'COMPLETADO_CON_ERRORES',
                    )
            else:
                raise CommandError(resultado['errores'][0]['error'] if resultado['errores'] else "Error")
            
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"✗ Error: {str(e)}"))
            raise CommandError(str(e))
