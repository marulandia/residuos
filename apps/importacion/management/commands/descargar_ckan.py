"""
python manage.py descargar_ckan --slug <dataset> --carpeta "<ruta destino>" [--incluir-historico]

Descarga todos los recursos (CSV/XLSX) de un dataset CKAN de datos abiertos
(por defecto RETC, datosretc.mma.gob.cl) a una carpeta local. Pensado para
poblar las subcarpetas de bbdd/ con las series anuales completas.

- Reintenta los 5xx transitorios del servidor (--retry-all-errors de curl).
- Omite archivos ya descargados y, salvo --incluir-historico, los consolidados
  "histórico" (suelen ser duplicados muy pesados de la serie por año).

Slugs RETC útiles:
  transferencias-fuera-de-sitio ......................... Destinatarios de residuos peligrosos
  destinatarios-de-residuos-industriales-no-peligrosos .. Destinatarios finales de residuos no peligrosos
  generacion-municipal-de-residuos-no-peligrosos ........ Generación municipal de residuos no peligrosos
  instalacion-de-recepcion-y-almacenamiento-... ......... Instalación de recepción y almacenamiento
  residuos .............................................. Generación industrial de residuos no peligrosos (SINADER)
  generacion-de-residuos-peligrosos ..................... Generación de residuos peligrosos (SIDREP)
"""
import json
import os
import subprocess
import urllib.request

from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Descarga los recursos de un dataset CKAN (RETC) a una carpeta local."

    def add_arguments(self, parser):
        parser.add_argument("--slug", required=True, help="Nombre del dataset CKAN (name/slug).")
        parser.add_argument("--carpeta", required=True, help="Carpeta destino.")
        parser.add_argument("--base", default="https://datosretc.mma.gob.cl", help="Base del portal CKAN.")
        parser.add_argument("--incluir-historico", action="store_true",
                            help="Descargar también los consolidados 'histórico'.")

    def handle(self, *a, **o):
        w = self.stdout.write
        api = f"{o['base']}/api/3/action/package_show?id={o['slug']}"
        try:
            with urllib.request.urlopen(api, timeout=30) as r:
                pkg = json.load(r)
        except Exception as e:
            raise CommandError(f"No se pudo consultar {api}: {e}")
        if not pkg.get("success"):
            raise CommandError(f"Dataset '{o['slug']}' no encontrado.")
        res = pkg["result"]
        recursos = res.get("resources", [])
        carpeta = o["carpeta"]
        os.makedirs(carpeta, exist_ok=True)
        w(f"Dataset: {res.get('title')}  ({len(recursos)} recursos) → {carpeta}")

        ok = skip = fail = 0
        for x in recursos:
            url = x.get("url", "")
            fname = url.rsplit("/", 1)[-1] or f"{x.get('id','recurso')}"
            if not url:
                continue
            if "historico" in fname.lower() and not o["incluir_historico"]:
                w(f"  · omito histórico: {fname}")
                continue
            out = os.path.join(carpeta, fname)
            if os.path.exists(out) and os.path.getsize(out) > 1000:
                skip += 1
                continue
            r = subprocess.run(
                ["curl", "-sL", "--max-time", "240", "--retry", "5", "--retry-delay", "6",
                 "--retry-all-errors", url, "-o", out, "-w", "%{http_code}"],
                capture_output=True, text=True)
            code = r.stdout.strip() if r.stdout else "?"
            if os.path.exists(out) and os.path.getsize(out) > 1000:
                ok += 1
                w(f"  ✓ {fname}  ({os.path.getsize(out)//1024} KB)")
            else:
                fail += 1
                w(self.style.WARNING(f"  ✗ {fname}  HTTP {code}"))
        w(self.style.SUCCESS(f"\n✓ {res.get('title')}: descargados {ok} | ya existían {skip} | fallidos {fail}"))
