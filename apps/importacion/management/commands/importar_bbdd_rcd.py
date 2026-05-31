"""
Management command: python manage.py importar_bbdd_rcd
Importa datos RCD desde /flourish_dashboard/bbdd/CALENDARIO
"""

from django.core.management.base import BaseCommand, CommandError
from apps.importacion.services.importador_rcd import ImportadorRCD
from apps.importacion.models import RegistroImportacion


class Command(BaseCommand):
    help = "Importa datos RCD desde carpeta BBDD CALENDARIO"
    
    def add_arguments(self, parser):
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
            help='Nombre archivo específico'
        )
        parser.add_argument(
            '--registrar',
            action='store_true',
            help='Registrar importación en BD'
        )
    
    def handle(self, *args, **options):
        campana = options['campana']
        archivo = options['archivo']
        registrar = options['registrar']
        
        self.stdout.write(self.style.HTTP_INFO(f"\n🔄 Importando RCD..."))
        self.stdout.write(f"   Campaña: {campana}\n")
        
        try:
            # Crear importador
            importador = ImportadorRCD()
            
            # Obtener archivos disponibles
            archivos_disponibles = importador.cargar_archivos_disponibles()
            self.stdout.write(f"   Archivos disponibles: {len(archivos_disponibles)}")
            
            # Ejecutar importación
            resultado = importador.importar(
                nombre_archivo=archivo,
                campana=campana
            )
            
            # Mostrar resultados
            if resultado['exito']:
                self.stdout.write(self.style.SUCCESS(f"\n✓ Importación completada"))
                self.stdout.write(f"  Archivo: {resultado['archivo']}")
                self.stdout.write(f"  Registros creados: {resultado['registros_creados']}")
                
                if resultado['errores']:
                    self.stdout.write(self.style.WARNING(
                        f"\n⚠️  {len(resultado['errores'])} errores encontrados"
                    ))
                
                # Registrar en BD
                if registrar and resultado['registros_creados'] > 0:
                    registro = RegistroImportacion.objects.create(
                        rubro='RCD',
                        campana=campana,
                        nombre_archivo=resultado['archivo'],
                        registros_importados=resultado['registros_creados'],
                        cantidad_errores=len(resultado['errores']),
                        estado='COMPLETADO' if not resultado['errores'] else 'COMPLETADO_CON_ERRORES',
                    )
                    self.stdout.write(f"  Registro en BD: #{registro.id}")
            else:
                self.stdout.write(self.style.ERROR(f"\n✗ Importación fallida"))
                raise CommandError(resultado['errores'][0]['error'] if resultado['errores'] else "Error desconocido")
            
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"\n✗ Error: {str(e)}"))
            raise CommandError(str(e))
