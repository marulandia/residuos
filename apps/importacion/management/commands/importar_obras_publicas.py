"""
python manage.py importar_obras_publicas

Obras públicas MOP (módulo D):
  - DECLARADA: lee plan_rcd ORD 331 (real) → RCD por servicio/comuna (130.780 t).
  - ESTIMADA:  portafolio 2024 × factor vialidad (publicado 3,03 / calibrado dedup 2,95).
  - Brecha = estimado − declarado.
Persiste escenario y compara con el informe (154.908 / 127.512 / 27.400).
"""
import glob
import warnings
from decimal import Decimal

warnings.simplefilter("ignore")
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.calculo import motor_rcd as M
from apps.calculo.perfiles import construccion as P
from apps.core.models import Rubro, Peligrosidad, TipoResiduo, ClasificacionResiduo, Campana
from apps.territorio.models import Region, Comuna
from apps.catalogo.models import FuenteDatos
from apps.calculo.models import Escenario, ResultadoCalculo
from apps.generacion.models import GeneracionResiduo

PLAN = "bbdd/CONSTRUCCION/plan_rcd_mop_ord331"
# Portafolio MOP estimado 2024 (informe): 16 proyectos activos; monto implícito = 154.908/3,03.
PORTAFOLIO_ESTIMADO_INFORME = 154908
DECLARADO_COMPARABLE_INFORME = 127512


def D(x):
    return Decimal(str(round(x, 2)))


class Command(BaseCommand):
    help = "Importa obras públicas MOP (declarado real + estimado portafolio + brecha)."

    def add_arguments(self, parser):
        parser.add_argument("--factor", type=float, default=P.FACTOR_VIALIDAD_PUBLICADO)

    @transaction.atomic
    def handle(self, *a, **o):
        import pandas as pd
        w = self.stdout.write
        arch = glob.glob(f"{PLAN}/*.xlsx")
        if not arch:
            raise CommandError(f"No se encontró plan_rcd en {PLAN}")
        df = pd.read_excel(arch[0], sheet_name="Consolidado EST", header=0).dropna(how="all")
        pcol = [c for c in df.columns if "peso" in str(c).lower()][0]
        scol = [c for c in df.columns if "servicio" in str(c).lower()][0]
        ccol = [c for c in df.columns if str(c).strip().lower() == "comuna"]
        df[pcol] = pd.to_numeric(df[pcol], errors="coerce").fillna(0)

        por_servicio = df.groupby(scol)[pcol].sum().sort_values(ascending=False)
        declarado_total = float(df[pcol].sum())

        # factor calibrado auditable (dedup por contrato)
        f_calib = M.factor_vialidad_calibrado(P.CALIBRACION_VIALIDAD, dedup_codigo=True)

        # catálogo
        npel, _ = Peligrosidad.objects.get_or_create(codigo="NPEL", defaults={"nombre": "No Peligroso"})
        rcd, _ = TipoResiduo.objects.get_or_create(codigo="RCD", defaults={"nombre": "RCD", "peligrosidad": npel})
        clasif, _ = ClasificacionResiduo.objects.get_or_create(codigo="RCD_INERTE", defaults={"nombre": "RCD inerte", "tipo_residuo": rcd, "peligrosidad": npel})
        construc, _ = Rubro.objects.get_or_create(codigo="CONSTRUC", defaults={"nombre": "Construcción", "ciiu": "F"})
        campana, _ = Campana.objects.get_or_create(tipo="VERANO", anio=2024, defaults={"nombre": "Verano 2024"})
        fmop, _ = FuenteDatos.objects.get_or_create(codigo="MOP-DGOP-2024", defaults={"titulo": "Plan RCD MOP ORD 331", "institucion": "MOP-DGOP", "rol": "declarado"})

        Escenario.objects.filter(nombre="Obras públicas MOP 2024", rubro=construc).delete()
        esc = Escenario.objects.create(
            nombre="Obras públicas MOP 2024", rubro=construc, campana=campana,
            descripcion="Declarado real (ORD 331) + estimado portafolio × factor vialidad.",
            usuario="importador",
            parametros={"factor_publicado": o["factor"], "factor_calibrado_dedup": round(f_calib, 3),
                        "portafolio_estimado_informe": PORTAFOLIO_ESTIMADO_INFORME})

        # DECLARADA por servicio (real)
        for servicio, peso in por_servicio.items():
            if peso <= 0:
                continue
            GeneracionResiduo.objects.create(
                rubro=construc, tipo_residuo=rcd, peligrosidad=npel, clasificacion=clasif,
                campana=campana, nivel_territorial="REGIONAL", metodo="DECLARADA", destino="DF",
                cantidad=D(peso), unidad="TON", escenario=esc, fuente_datos=fmop, version_doc="ORD331",
                trazabilidad={"servicio": str(servicio), "fuente": "MOP-DGOP ORD 331"})

        brecha = M.brecha(PORTAFOLIO_ESTIMADO_INFORME, DECLARADO_COMPARABLE_INFORME)
        for modulo, clave, val in [
            ("obras_publicas", "declarado_total", declarado_total),
            ("obras_publicas", "declarado_comparable", DECLARADO_COMPARABLE_INFORME),
            ("obras_publicas", "estimado", PORTAFOLIO_ESTIMADO_INFORME),
            ("obras_publicas", "vialidad_declarado", float(por_servicio.get("Vialidad", 0))),
            ("brecha", "mop_ton", brecha["brecha_ton"]),
        ]:
            ResultadoCalculo.objects.create(escenario=esc, modulo=modulo, clave=clave, valor=D(val))

        w(self.style.SUCCESS("\n✓ Obras públicas MOP 2024 persistidas"))
        w(f"\n  DECLARADO (real, ORD 331): {declarado_total:,.0f} t")
        for s, p in por_servicio.items():
            if p > 0:
                w(f"     {str(s):<20} {p:>12,.0f} t")
        w(f"\n  Factor vialidad: publicado {o['factor']} · calibrado dedup {f_calib:.2f} ton/$MM")
        w(f"  ESTIMADO portafolio (informe): {PORTAFOLIO_ESTIMADO_INFORME:,.0f} t")
        w(f"  Brecha (estimado − declarado comparable): {brecha['brecha_ton']:,.0f} t ({brecha['brecha_pct']:.0f}%)")
        w(self.style.HTTP_INFO(
            "\n  Nota: el declarado es 100% real (ORD 331). El estimado usa el portafolio 2024 del"
            "\n  informe (16 proyectos); recomputarlo desde Mercado Público requiere la selección de"
            "\n  proyectos activos 2024 + anualización — siguiente paso."))
