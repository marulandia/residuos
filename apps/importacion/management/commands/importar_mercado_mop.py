"""
python manage.py importar_mercado_mop

Catastro de obra pública desde fuentes ya cargadas:
  · Mercado Público — Licitaciones O1 Aysén 2019-2025 (un sheet por año).
    → contratos adjudicados, proveedores únicos, tipología de proyectos.
  · Cartera MOP — Listado proyectos MOP (36 proyectos).
    → servicios, distribución comunal, etapa.

Datos reales (memoria no-forzar-datos-reales).
"""
import warnings
from decimal import Decimal

warnings.simplefilter("ignore")
import pandas as pd
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.core.models import Rubro, Campana
from apps.calculo.models import Escenario, ResultadoCalculo

LIC = "bbdd/CONSTRUCCION/Mercado Público/Licitaciones_O1_Aysen_2019-2025.xlsx"
MOP = "bbdd/CONSTRUCCION/Proyectos MOP/Listado proyectos MOP.xlsx"
COMUNA_FIX = {"AYSÉN": "Aysén", "COYHAIQUE": "Coyhaique", "CISNES": "Cisnes",
              "COCHRANE": "Cochrane", "CHILE CHICO": "Chile Chico", "RÍO IBÁÑEZ": "Río Ibáñez",
              "TORTEL": "Tortel", "O'HIGGINS": "O'Higgins", "GUAITECAS": "Guaitecas",
              "LAGO VERDE": "Lago Verde", "INTERCOMUNAL": "Intercomunal/regional"}


class Command(BaseCommand):
    help = "Ingesta licitaciones O1 (Mercado Público) y cartera de proyectos MOP."

    @transaction.atomic
    def handle(self, *a, **o):
        w = self.stdout.write

        # --- Licitaciones O1 (todos los años) ---
        xls = pd.ExcelFile(LIC)
        frames = [pd.read_excel(LIC, sheet_name=s) for s in xls.sheet_names]
        lic = pd.concat(frames, ignore_index=True)
        lic.columns = [str(c).strip() for c in lic.columns]
        col_rut = next((c for c in lic.columns if "rut" in c.lower() and "prove" in c.lower()), None)
        col_adj = next((c for c in lic.columns if "adjudic" in c.lower() and "fecha" in c.lower()), None)
        col_tip = next((c for c in lic.columns if "tipolog" in c.lower()), None)
        col_monto = next((c for c in lic.columns if "monto" in c.lower() and "adjudic" in c.lower()), None)

        adjud = lic[lic[col_adj].notna()] if col_adj else lic
        n_contratos = len(adjud)
        n_prov = adjud[col_rut].nunique() if col_rut else 0
        tip = {}
        if col_tip:
            tip = {str(k): int(v) for k, v in adjud[col_tip].fillna("Sin clasificar").value_counts().items()}
        monto_adj = pd.to_numeric(adjud[col_monto], errors="coerce").sum() if col_monto else 0

        # --- Cartera MOP ---
        mop = pd.read_excel(MOP)
        mop.columns = [str(c).strip() for c in mop.columns]
        n_proy = len(mop)
        serv = {str(k): int(v) for k, v in mop["Servicio"].value_counts().items()} if "Servicio" in mop.columns else {}
        com = {}
        if "Comuna" in mop.columns:
            cc = mop["Comuna"].astype(str).str.strip().str.upper().map(lambda x: COMUNA_FIX.get(x, x.title()))
            com = {str(k): int(v) for k, v in cc.value_counts().items()}
        etapa = {str(k): int(v) for k, v in mop["Etapa_Vigente"].value_counts().items()} if "Etapa_Vigente" in mop.columns else {}

        construc, _ = Rubro.objects.get_or_create(codigo="CONSTRUC", defaults={"nombre": "Construcción", "ciiu": "F"})
        campana, _ = Campana.objects.get_or_create(tipo="VERANO", anio=2024, defaults={"nombre": "Verano 2024"})
        Escenario.objects.filter(nombre="Obras Mercado Público + MOP (real)", rubro=construc).delete()
        esc = Escenario.objects.create(
            nombre="Obras Mercado Público + MOP (real)", rubro=construc, campana=campana,
            descripcion="Licitaciones O1 (Mercado Público) y cartera de proyectos MOP — catastro real.",
            usuario="importador",
            parametros={"tipologia_proyectos": tip, "servicios_mop": serv,
                        "comuna_mop": com, "etapa_mop": etapa})

        def R(clave, val):
            ResultadoCalculo.objects.create(escenario=esc, modulo="obra", clave=clave, valor=Decimal(str(round(float(val), 2))))
        R("contratos_o1", n_contratos)
        R("proveedores_o1", n_prov)
        R("monto_adjudicado_mm", monto_adj / 1e6 if monto_adj > 1e6 else monto_adj)
        R("proyectos_mop", n_proy)
        R("servicios_mop", len(serv))

        w(self.style.SUCCESS("\n✓ Obra pública (Mercado Público + MOP) ingestada"))
        w(f"  Licitaciones O1 adjudicadas: {n_contratos}  | proveedores únicos: {n_prov}")
        w(f"  Tipología (top): {dict(list(tip.items())[:5])}")
        w(f"  Cartera MOP: {n_proy} proyectos · {len(serv)} servicios → {serv}")
        w(f"  Distribución comunal MOP: {com}")
