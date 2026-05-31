"""
Management command: python manage.py sincronizar_todo
Sincroniza TODAS las BBDD de una vez (RSI, RCD, RSAD)
"""

from django.core.management.base import BaseCommand
from django.core.management import call_command


class Command(BaseCommand):
    help = "Sincroniza TODAS las BBDD: RSI (todos subrubros), RCD y RSAD"
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--campana',
            type=str,
            default='VERANO',
            choices=['VERANO', 'INVIERNO'],
            help='Campaña a importar'
        )
        parser.add_argument(
            '--registrar',
            action='store_true',
            help='Registrar importaciones en BD'
        )
    
    def handle(self, *args, **options):
        campana = options['campana']
        registrar = options['registrar']
        
        self.stdout.write(self.style.HTTP_SUCCESS("\n" + "="*50))
        self.stdout.write("  🔄 SINCRONIZANDO TODAS LAS BBDD")
        self.stdout.write("="*50)
        self.stdout.write(f"Campaña: {campana}\n")
        
        subrubros_rsi = ['SILVIC', 'AGRI', 'GANA', 'ACUI', 'PESCA']
        
        resultados = {
            'exitosos': [],
            'fallidos': []
        }
        
        # Importar RSI por subrubro
        self.stdout.write(self.style.HTTP_INFO("\n📋 RSI: Importando subrubros..."))
        for subrubro in subrubros_rsi:
            try:
                args = ['importar_bbdd_rsi', '--subrubro', subrubro, '--campana', campana]
                if registrar:
                    args.append('--registrar')
                call_command(*args)
                resultados['exitosos'].append(f"RSI {subrubro}")
            except Exception as e:
                self.stdout.write(self.style.WARNING(f"   ⚠️  RSI {subrubro}: {str(e)}"))
                resultados['fallidos'].append(f"RSI {subrubro}")
        
        # Importar RCD
        self.stdout.write(self.style.HTTP_INFO("\n📋 RCD: Importando..."))
        try:
            args = ['importar_bbdd_rcd', '--campana', campana]
            if registrar:
                args.append('--registrar')
            call_command(*args)
            resultados['exitosos'].append("RCD")
        except Exception as e:
            self.stdout.write(self.style.WARNING(f"   ⚠️  RCD: {str(e)}"))
            resultados['fallidos'].append("RCD")
        
        # Importar RSAD
        self.stdout.write(self.style.HTTP_INFO("\n📋 RSAD: Importando..."))
        try:
            args = ['importar_bbdd_rsad', '--campana', campana]
            if registrar:
                args.append('--registrar')
            call_command(*args)
            resultados['exitosos'].append("RSAD")
        except Exception as e:
            self.stdout.write(self.style.WARNING(f"   ⚠️  RSAD: {str(e)}"))
            resultados['fallidos'].append("RSAD")
        
        # Resumen
        self.stdout.write(self.style.HTTP_SUCCESS("\n" + "="*50))
        self.stdout.write("  📊 RESUMEN SINCRONIZACIÓN")
        self.stdout.write("="*50)
        self.stdout.write(self.style.SUCCESS(f"\n✓ Exitosos: {len(resultados['exitosos'])}"))
        for item in resultados['exitosos']:
            self.stdout.write(f"   - {item}")
        
        if resultados['fallidos']:
            self.stdout.write(self.style.ERROR(f"\n✗ Fallidos: {len(resultados['fallidos'])}"))
            for item in resultados['fallidos']:
                self.stdout.write(f"   - {item}")
        
        self.stdout.write("\n")
