"""
python manage.py importar_edificacion [--anio 2024] [--densidad 1.6]

RCD de edificación desde permisos INE, superficie NUEVA + AMPLIADA por destino,
con ICEF y Servicios SEPARADOS:
  A1 Residencial (viviendas)   obra nueva 0,274 · ampliación 0,135
  A2a ICEF                     obra nueva 0,260 · ampliación 0,144
  A2b Servicios                obra nueva 0,260 · ampliación 0,144
  → m³ → ton (× densidad 1,6).

Usa los factores REALES del catálogo (no se fuerza la coincidencia con el informe;
si difiere, el dashboard lo marca como discrepancia). Ver perfil §5.1.
"""
import glob
import warnings
from decimal import Decimal

warnings.simplefilter("ignore")
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.calculo.perfiles import construccion as P
from apps.core.models import Rubro, Peligrosidad, TipoResiduo, ClasificacionResiduo, Campana
from apps.calculo.models import Escenario, ResultadoCalculo
from apps.generacion.models import VariablesProduccion, GeneracionResiduo

BASE = "bbdd/CONSTRUCCION/permisos_edificacion_ine"
REF_INFORME = {"residencial": 39429, "icef": 4480, "servicios": 4494, "total": 48402}


def D(x):
    return Decimal(str(round(x, 2)))


def _leer_ine(patron, anio):
    import pandas as pd
    arch = glob.glob(f"{BASE}/{patron}")
    if not arch:
        raise CommandError(f"No se encontró {patron} en {BASE}")
    df = pd.read_excel(arch[0], sheet_name=0, header=2).dropna(how="all")
    c0 = df.columns[0]
    df[c0] = pd.to_numeric(df[c0], errors="coerce")
    d = df[df[c0] == anio]

    def col(nombre):
        for c in df.columns:
            if nombre.lower() in str(c).lower():
                return float(d[c].sum())
        return 0.0
    return {"viviendas": col("Superficie Viviendas"), "icef": col("Superficie ICEF"), "servicios": col("Superficie Servicios")}


class Command(BaseCommand):
    help = "Importa permisos INE y calcula RCD de edificación (ICEF y servicios separados)."

    def add_arguments(self, parser):
        parser.add_argument("--anio", type=int, default=2024)
        parser.add_argument("--densidad", type=float, default=P.DENSIDAD_RCD_TON_M3)

    @transaction.atomic
    def handle(self, *a, **o):
        w = self.stdout.write
        anio, dens = o["anio"], o["densidad"]
        nuevas = _leer_ine("*obras-nuevas*.xlsx", anio)
        ampl = _leer_ine("*ampliaciones*.xlsx", anio)
        # Factores de ampliación REALES desagregados (perfil §5.1), por destino.
        fa_res = float(P.FACTORES_AMPLIACION["residencial"]["valor"])     # 0,135
        fa_nor = float(P.FACTORES_AMPLIACION["no_residencial"]["valor"])  # 0,144

        # destino: (sup_nueva, sup_ampliada, factor_obra_nueva, factor_ampliacion)
        segmentos = {
            "residencial": (nuevas["viviendas"], ampl["viviendas"], float(P.FACTORES["residencial"]["valor"]),    fa_res),
            "icef":        (nuevas["icef"],      ampl["icef"],      float(P.FACTORES["no_residencial"]["valor"]), fa_nor),
            "servicios":   (nuevas["servicios"], ampl["servicios"], float(P.FACTORES["no_residencial"]["valor"]), fa_nor),
        }
        sup = {k: sn + sa for k, (sn, sa, _f, _fa) in segmentos.items()}
        vol = {k: sn * f + sa * fa for k, (sn, sa, f, fa) in segmentos.items()}
        ton = {k: vol[k] * dens for k in vol}
        total = sum(ton.values())

        npel, _ = Peligrosidad.objects.get_or_create(codigo="NPEL", defaults={"nombre": "No Peligroso"})
        rcd, _ = TipoResiduo.objects.get_or_create(codigo="RCD", defaults={"nombre": "RCD", "peligrosidad": npel})
        clasif, _ = ClasificacionResiduo.objects.get_or_create(codigo="RCD_INERTE", defaults={"nombre": "RCD inerte", "tipo_residuo": rcd, "peligrosidad": npel})
        construc, _ = Rubro.objects.get_or_create(codigo="CONSTRUC", defaults={"nombre": "Construcción", "ciiu": "F"})
        campana, _ = Campana.objects.get_or_create(tipo="VERANO", anio=anio, defaults={"nombre": f"Verano {anio}"})

        Escenario.objects.filter(nombre=f"Edificación INE {anio} (recálculo)", rubro=construc).delete()
        esc = Escenario.objects.create(
            nombre=f"Edificación INE {anio} (recálculo)", rubro=construc, campana=campana,
            descripcion="Recálculo INE — ICEF y servicios separados; superficie nueva + ampliada.",
            usuario="importador",
            parametros={"densidad_ton_m3": dens, "superficie_m2": sup,
                        "factores": {"residencial": segmentos["residencial"][2], "no_residencial": segmentos["icef"][2],
                                     "ampliacion_residencial": fa_res, "ampliacion_no_residencial": fa_nor}})
        vp = VariablesProduccion.objects.create(rubro=construc, campana=campana, datos={"superficie_m2": sup})

        for seg in ton:
            GeneracionResiduo.objects.create(
                rubro=construc, tipo_residuo=rcd, peligrosidad=npel, clasificacion=clasif,
                campana=campana, nivel_territorial="REGIONAL", metodo="ESTIMADA",
                cantidad=D(ton[seg]), unidad="TON", escenario=esc, variables_produccion=vp,
                version_doc="recalculo_INE",
                trazabilidad={"segmento": seg, "superficie_m2": round(sup[seg], 0), "volumen_m3": round(vol[seg], 1), "densidad_ton_m3": dens})
        for clave in ("residencial", "icef", "servicios"):
            ResultadoCalculo.objects.create(escenario=esc, modulo="edificacion", clave=clave, valor=D(ton[clave]))
        # no_residencial = icef + servicios (agregado de conveniencia)
        ResultadoCalculo.objects.create(escenario=esc, modulo="edificacion", clave="no_residencial", valor=D(ton["icef"] + ton["servicios"]))
        ResultadoCalculo.objects.create(escenario=esc, modulo="edificacion", clave="total", valor=D(total))

        w(self.style.SUCCESS(f"\n✓ Edificación {anio} (ICEF/servicios separados · densidad {dens} t/m³)"))
        w(f"\n  {'Segmento':<14}{'Superf. m²':>12}{'Vol. m³':>11}{'Ton (calc)':>12}{'Informe':>10}")
        for seg in ("residencial", "icef", "servicios"):
            w(f"  {seg:<14}{sup[seg]:>12,.0f}{vol[seg]:>11,.0f}{ton[seg]:>12,.0f}{REF_INFORME[seg]:>10,.0f}")
        w(f"  {'TOTAL':<14}{'':>12}{'':>11}{total:>12,.0f}{REF_INFORME['total']:>10,.0f}")
