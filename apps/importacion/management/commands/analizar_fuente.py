"""
python manage.py analizar_fuente "<ruta_al_archivo>"

Proceso obligatorio para cada archivo nuevo:
  1. LECTURA   — perfila el archivo (hojas, encabezado, columnas, filas).
  2. ANÁLISIS  — lo clasifica contra el registro de fuentes (rol, ecuación).
  3. MODELO    — informa cómo alimenta/modifica el modelo y reglas de dedup.
Si el archivo no está en el registro, entrega su perfil para definir el mapeo.
"""
import os
from django.core.management.base import BaseCommand, CommandError

from apps.importacion.perfilador import perfilar_archivo
from apps.importacion import registro_fuentes as R


class Command(BaseCommand):
    help = "Lee, analiza y mapea un archivo de datos al modelo RCD."

    def add_arguments(self, parser):
        parser.add_argument("ruta", type=str)
        parser.add_argument("--header", default="auto", help="fila de encabezado (auto|0|1…)")

    def handle(self, *args, **o):
        ruta = o["ruta"]
        if not os.path.exists(ruta):
            raise CommandError(f"No existe: {ruta}")
        w = self.stdout.write
        nombre = os.path.basename(ruta)

        w("\n" + "=" * 76)
        w(f"  ANÁLISIS DE FUENTE: {nombre}")
        w("=" * 76)

        # 1) LECTURA
        perfil = perfilar_archivo(ruta, header=o["header"])
        if perfil.get("error"):
            raise CommandError(f"No se pudo leer: {perfil['error']}")
        w(f"\n[1] LECTURA — tipo={perfil['tipo']} " + (f"hojas={perfil.get('n_hojas')}" if perfil["tipo"] == "excel" else f"enc={perfil.get('encoding')} delim='{perfil.get('delim')}'"))
        for h in perfil["hojas"][:6]:
            if h.get("error"):
                w(f"    hoja '{h['nombre']}': ERROR {h['error']}"); continue
            w(f"    hoja '{h['nombre']}': header fila {h['header_row']} · {h['nfilas_aprox']} filas × {h['ncols']} cols")
            w(f"       cols: {', '.join(h['columnas'][:20])}{' …' if len(h['columnas'])>20 else ''}")

        # 2) ANÁLISIS — match contra el registro
        matches = R.buscar_por_nombre(nombre)
        w("\n[2] ANÁLISIS — clasificación contra el registro de fuentes RCD")
        if not matches:
            w(self.style.WARNING("    ⚠️ Fuente NO registrada. Perfil mostrado arriba; define su mapeo en registro_fuentes.py."))
            return
        for cod in matches:
            f = R.FUENTES_RCD[cod]
            w(self.style.SUCCESS(f"    ✓ {cod} — {f['titulo']}"))
            # 3) MODELO
            w(f"        rol={f['rol']}  ecuación={f['ecuacion']}")
            w(f"        alimenta → {f['alimenta']}")
            if f.get("factor"):
                w(f"        factores: {', '.join(f['factor'])}")
            if f.get("filtro"):
                w(f"        filtro: {f['filtro']}")
            if f.get("dedup"):
                w(self.style.HTTP_INFO(f"        ⚠️ dedup/cruce: {f['dedup']}"))
            if f.get("notas"):
                w(f"        nota: {f['notas']}")
        w("")
