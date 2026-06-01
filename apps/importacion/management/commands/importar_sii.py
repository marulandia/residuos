"""
python manage.py importar_sii

Universo empresarial del sector construcción en la región de Aysén, desde la
nómina SII (datos abiertos):
  · PUB_NOM_DOMICILIO.txt  → RUT con región/comuna (filtra Región XI Aysén).
  · PUB_NOM_ACTECOS.txt    → RUT con actividad económica (ACTECO).

Construcción = ACTECO sección F (códigos 41/42/43). Cruza ambos por RUT.
Lectura por chunks (archivos ~880 MB). Datos reales (no-forzar-datos-reales):
el total puede diferir del informe (~1.220 empresas) y se marca.
"""
import warnings
from decimal import Decimal

warnings.simplefilter("ignore")
import pandas as pd
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.core.models import Rubro, Campana
from apps.calculo.models import Escenario, ResultadoCalculo

SII = "bbdd/_FUENTES_TRANSVERSALES/sii_empresas"
CHUNK = 500_000
COMUNA_FIX = {"COIHAIQUE": "Coyhaique", "AISEN": "Aysén", "AYSEN": "Aysén",
              "PUERTO AYSEN": "Aysén", "RIO IBANEZ": "Río Ibáñez",
              "CHILE CHICO": "Chile Chico", "LAGO VERDE": "Lago Verde",
              "OHIGGINS": "O'Higgins", "TORTEL": "Tortel", "GUAITECAS": "Guaitecas",
              "CISNES": "Cisnes", "COCHRANE": "Cochrane", "COYHAIQUE": "Coyhaique"}
SUBRUBRO = {"41": "Construcción de edificios", "42": "Obras de ingeniería civil",
            "43": "Actividades especializadas de construcción"}


def _fix_comuna(x):
    x = str(x).strip().upper().replace("Ã‘", "Ñ").replace("Ã\x91", "Ñ")
    x = x.replace("Í", "I").replace("Á", "A").replace("É", "E").replace("Ó", "O").replace("Ú", "U")
    return COMUNA_FIX.get(x, str(x).title())


class Command(BaseCommand):
    help = "Universo empresarial construcción (SII) región de Aysén."

    @transaction.atomic
    def handle(self, *a, **o):
        w = self.stdout.write
        w("  Leyendo domicilios SII (filtro Región Aysén)…")
        rut_comuna = {}
        for ch in pd.read_csv(f"{SII}/PUB_NOM_DOMICILIO.txt", sep="\t", encoding="latin-1",
                              dtype=str, on_bad_lines="skip", chunksize=CHUNK,
                              usecols=["RUT", "COMUNA", "REGION"]):
            ays = ch[ch["REGION"].astype(str).str.upper().str.contains("AYSEN", na=False)]
            for rut, com in zip(ays["RUT"], ays["COMUNA"]):
                rut_comuna.setdefault(str(rut), _fix_comuna(com))
        w(f"    RUT en Aysén: {len(rut_comuna):,}")

        w("  Leyendo actividades económicas SII (construcción 41/42/43)…")
        cod_col, desc_col = "CODIGO ACTIVIDAD", "DESC. ACTIVIDAD ECONOMICA"
        empresas = {}     # rut -> (cod, desc)  solo construcción Y en Aysén
        for ch in pd.read_csv(f"{SII}/PUB_NOM_ACTECOS.txt", sep="\t", encoding="latin-1",
                              dtype=str, on_bad_lines="skip", chunksize=CHUNK,
                              usecols=["RUT", cod_col, desc_col]):
            constr = ch[ch[cod_col].astype(str).str.match(r"^4[123]", na=False)]
            for rut, cod, desc in zip(constr["RUT"], constr[cod_col], constr[desc_col]):
                rut = str(rut)
                if rut in rut_comuna and rut not in empresas:
                    empresas[rut] = (str(cod), str(desc))
        total = len(empresas)
        w(f"    Empresas construcción en Aysén: {total:,}")

        # distribuciones
        por_comuna, por_sub, por_desc = {}, {}, {}
        for rut, (cod, desc) in empresas.items():
            com = rut_comuna[rut]
            por_comuna[com] = por_comuna.get(com, 0) + 1
            sub = SUBRUBRO.get(cod[:2], "Otra construcción")
            por_sub[sub] = por_sub.get(sub, 0) + 1
            d = desc.strip().title()[:50]
            por_desc[d] = por_desc.get(d, 0) + 1

        construc, _ = Rubro.objects.get_or_create(codigo="CONSTRUC", defaults={"nombre": "Construcción", "ciiu": "F"})
        campana, _ = Campana.objects.get_or_create(tipo="VERANO", anio=2024, defaults={"nombre": "Verano 2024"})
        Escenario.objects.filter(nombre="SII construcción Aysén (real)", rubro=construc).delete()
        esc = Escenario.objects.create(
            nombre="SII construcción Aysén (real)", rubro=construc, campana=campana,
            descripcion="Universo empresarial construcción (ACTECO 41/42/43) región Aysén, nómina SII.",
            usuario="importador",
            parametros={"por_comuna": dict(sorted(por_comuna.items(), key=lambda x: -x[1])),
                        "por_subrubro": dict(sorted(por_sub.items(), key=lambda x: -x[1])),
                        "por_actividad": dict(sorted(por_desc.items(), key=lambda x: -x[1])[:15])})
        ResultadoCalculo.objects.create(escenario=esc, modulo="sii", clave="empresas_construccion", valor=Decimal(total))
        ResultadoCalculo.objects.create(escenario=esc, modulo="sii", clave="comunas", valor=Decimal(len(por_comuna)))

        w(self.style.SUCCESS(f"\n✓ SII construcción Aysén ingestado: {total:,} empresas | informe ≈ 1.220"))
        w(f"  Por subrubro: {por_sub}")
        w(f"  Por comuna: {por_comuna}")
