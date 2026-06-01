"""
python manage.py importar_retc [--anio 2024]

Ingesta RETC (SINADER no peligrosos + SIDREP peligrosos), región de Aysén.
- Filtra región Aysén ("Aysén del Gral. Carlos Ibañez del Campo").
- Normaliza comunas (Coihaique→Coyhaique, mojibake AysÃ©n→Aysén) y descarta
  filas fuera de las 10 comunas de Aysén.
- Parseo robusto de toneladas (xlsx numérico vs csv formato chileno).
- Aísla el sector CONSTRUCCIÓN (rubro/ciiu) para los resultados RCD.

Principio (memoria no-forzar-datos-reales): el total real puede diferir del
informe (SINADER 344,55 t · SIDREP 15,37 t); se guarda el valor real y el
dashboard marca la discrepancia. NO se ajusta para cuadrar.
"""
import glob
import warnings
from decimal import Decimal

warnings.simplefilter("ignore")
import pandas as pd
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.core.models import Rubro, Peligrosidad, TipoResiduo, ClasificacionResiduo, Campana
from apps.calculo.models import Escenario, ResultadoCalculo
from apps.generacion.models import GeneracionResiduo

BASE = "bbdd/_FUENTES_TRANSVERSALES/retc"
COMUNAS_AYSEN = {"Coyhaique", "Aysén", "Cisnes", "Cochrane", "Chile Chico",
                 "Río Ibáñez", "Tortel", "O'Higgins", "Guaitecas", "Lago Verde"}
COMUNA_FIX = {"Coihaique": "Coyhaique", "Puerto Aysén": "Aysén",
              "Rio Ibañez": "Río Ibáñez", "Rio Ibanez": "Río Ibáñez",
              "Ohiggins": "O'Higgins", "O''Higgins": "O'Higgins"}
INFORME = {"sinader": 344.55, "sidrep": 15.37}


def _demojibake(x):
    x = str(x)
    for a, b in [("Ã©", "é"), ("Ã±", "ñ"), ("Ã³", "ó"), ("Ã­", "í"), ("Ã¡", "á"),
                 ("Ãº", "ú"), ("Ã“", "Ó"), ("Ã‘", "Ñ")]:
        x = x.replace(a, b)
    return x.strip()


def _norm_comuna(x):
    x = _demojibake(x)
    return COMUNA_FIX.get(x, x)


def _es_aysen(serie):
    s = serie.astype(str).apply(_demojibake).str.lower()   # demojibake ANTES de minúsculas
    return s.str.contains("aysén|aisén|ibañez", na=False, regex=True)


def _col(df, *cands):
    for c in cands:
        for col in df.columns:
            if col.lower() == c.lower():
                return col
    return None


def _ton(s):
    directo = pd.to_numeric(s, errors="coerce")
    if directo.notna().mean() >= 0.8:               # xlsx / csv numérico
        return directo.fillna(0)
    cl = pd.to_numeric(s.astype(str).str.replace(".", "", regex=False)
                       .str.replace(",", ".", regex=False), errors="coerce")  # formato chileno
    return cl.fillna(0)


def _load(p):
    if p.endswith(".xlsx"):
        return pd.read_excel(p)
    # CSV CKAN: se leen en latin-1 (producen mojibake) y _demojibake corrige acentos.
    for sep in (",", ";"):
        try:
            df = pd.read_csv(p, sep=sep, encoding="latin-1", engine="python",
                             on_bad_lines="skip", low_memory=False)
            if df.shape[1] > 3:
                return df
        except Exception:
            continue
    return pd.read_csv(p, encoding="latin-1", engine="python", on_bad_lines="skip")


def _leer_fuente(patron):
    """Concatena todos los años de una fuente, filtrada a Aysén y normalizada."""
    frames = []
    for p in sorted(glob.glob(patron)):
        df = _load(p)
        rc = _col(df, "region")
        if rc is None:
            continue
        d = df[_es_aysen(df[rc])].copy()
        if d.empty:
            continue
        cc = _col(df, "comuna")
        d["_comuna"] = d[cc].apply(_norm_comuna) if cc else ""
        d = d[d["_comuna"].isin(COMUNAS_AYSEN)]            # descarta fugas (p. ej. Puerto Varas)
        tc = _col(df, "cantidad_toneladas")
        d["_ton"] = _ton(d[tc]) if tc else 0
        d["_anio"] = pd.to_numeric(d[_col(df, "año", "anio")], errors="coerce") if _col(df, "año", "anio") else None
        rb = _col(df, "rubro")
        ci = _col(df, "ciiu4_id", "ciiu4")
        rub = d[rb].astype(str).str.lower() if rb else pd.Series("", index=d.index)
        cii = d[ci].astype(str) if ci else pd.Series("", index=d.index)
        d["_constr"] = rub.str.contains("constr", na=False) | cii.str.match(r"^4[123]", na=False)
        d["_rut"] = d[_col(df, "rut_razon_social", "rut")] if _col(df, "rut_razon_social", "rut") else ""
        d["_ler"] = d[_col(df, "LER_capitulo", "LER")].apply(_demojibake) if _col(df, "LER_capitulo", "LER") else ""
        d["_cont"] = d[_col(df, "peligrosidad", "contaminantes")].apply(_demojibake) if _col(df, "peligrosidad", "contaminantes") else ""
        # Trazabilidad de destino y tratamiento (presentes en SINADER)
        d["_trat"] = d[_col(df, "tratamiento_n1_name")].apply(_demojibake) if _col(df, "tratamiento_n1_name") else ""
        d["_trat2"] = d[_col(df, "tratamiento_n2_name")].apply(_demojibake) if _col(df, "tratamiento_n2_name") else ""
        d["_dcom"] = d[_col(df, "trazabilidad__comuna")].apply(_norm_comuna) if _col(df, "trazabilidad__comuna") else ""
        d["_dreg"] = d[_col(df, "trazabilidad__region")].apply(_demojibake) if _col(df, "trazabilidad__region") else ""
        d["_dest"] = d[_col(df, "trazabilidad__nombre_establecimiento")].apply(_demojibake) if _col(df, "trazabilidad__nombre_establecimiento") else ""
        frames.append(d[["_anio", "_comuna", "_ton", "_constr", "_rut", "_ler", "_cont",
                         "_trat", "_trat2", "_dcom", "_dreg", "_dest"]])
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


class Command(BaseCommand):
    help = "Ingesta RETC (SINADER + SIDREP) región de Aysén, sector construcción."

    def add_arguments(self, parser):
        parser.add_argument("--anio", type=int, default=2024)

    @transaction.atomic
    def handle(self, *a, **o):
        w = self.stdout.write
        anio = o["anio"]
        sina = _leer_fuente(f"{BASE}/sinader/gi-sinader-*")
        sidr = _leer_fuente(f"{BASE}/sidrep/gen-sidrep-*")

        npel, _ = Peligrosidad.objects.get_or_create(codigo="NPEL", defaults={"nombre": "No Peligroso"})
        pel, _ = Peligrosidad.objects.get_or_create(codigo="PEL", defaults={"nombre": "Peligroso"})
        construc, _ = Rubro.objects.get_or_create(codigo="CONSTRUC", defaults={"nombre": "Construcción", "ciiu": "F"})
        campana, _ = Campana.objects.get_or_create(tipo="VERANO", anio=anio, defaults={"nombre": f"Verano {anio}"})

        Escenario.objects.filter(nombre="RETC Aysén (real)", rubro=construc).delete()
        esc = Escenario.objects.create(
            nombre="RETC Aysén (real)", rubro=construc, campana=campana,
            descripcion="SINADER + SIDREP RETC, región Aysén, sector construcción (datos reales).",
            usuario="importador", parametros={"fuente": "RETC", "anio_base": anio})

        def resumen(df, fuente, peligro):
            w(f"\n  {fuente} — región Aysén:")
            w(f"    {'año':>5}{'reg. total':>12}{'ton total':>14}{'reg. constr':>13}{'ton constr':>14}")
            comp = {}
            for y in sorted(x for x in df["_anio"].dropna().unique()):
                dy = df[df["_anio"] == y]; dc = dy[dy["_constr"]]
                w(f"    {int(y):>5}{len(dy):>12,}{dy['_ton'].sum():>14,.1f}{len(dc):>13,}{dc['_ton'].sum():>14,.1f}")
                if int(y) == anio:
                    ton_c = float(dc["_ton"].sum())
                    n_reg = int(len(dc)); n_rut = int(dc["_rut"].nunique())
                    ResultadoCalculo.objects.create(escenario=esc, modulo=fuente, clave="construccion_ton", valor=Decimal(str(round(ton_c, 2))))
                    ResultadoCalculo.objects.create(escenario=esc, modulo=fuente, clave="registros", valor=Decimal(n_reg))
                    ResultadoCalculo.objects.create(escenario=esc, modulo=fuente, clave="empresas", valor=Decimal(n_rut))
                    col = "_ler" if fuente == "sinader" else "_cont"
                    comp = (dc.groupby(col)["_ton"].sum().sort_values(ascending=False)).to_dict()
                    inf = INFORME[fuente]
                    flag = "≈" if abs(ton_c - inf) / inf <= 0.05 else "⚠ DIFIERE"
                    w(f"    → {anio} construcción: {ton_c:,.2f} t | informe {inf} t  {flag}  ({n_reg} reg, {n_rut} empresas)")

                    # --- Trazabilidad de destino y tratamiento ---
                    def topdict(colname):
                        s = dc.groupby(colname)["_ton"].sum().sort_values(ascending=False)
                        return {str(k): round(float(v), 2) for k, v in s.items() if str(k) and str(k) != "nan"}
                    trat = topdict("_trat")
                    esc.parametros[f"tratamiento_{fuente}"] = trat
                    esc.parametros[f"tratamiento2_{fuente}"] = topdict("_trat2")
                    esc.parametros[f"destino_comuna_{fuente}"] = topdict("_dcom")
                    esc.parametros[f"destino_region_{fuente}"] = topdict("_dreg")
                    esc.parametros[f"destino_estab_{fuente}"] = dict(list(topdict("_dest").items())[:10])
                    valoriz = sum(v for k, v in trat.items() if "valoriz" in k.lower() or "recicl" in k.lower())
                    ResultadoCalculo.objects.create(escenario=esc, modulo=fuente, clave="valorizacion_pct",
                                                    valor=Decimal(str(round(valoriz / ton_c * 100, 1))) if ton_c else Decimal(0))
                    w(f"      tratamiento: {trat}")
                    w(f"      destino región: {esc.parametros[f'destino_region_{fuente}']}")
            esc.parametros[f"composicion_{fuente}"] = {str(k): round(float(v), 2) for k, v in comp.items() if k}
            esc.save(update_fields=["parametros"])

        if not sina.empty:
            resumen(sina, "sinader", npel)
        if not sidr.empty:
            resumen(sidr, "sidrep", pel)

        # --- Cruce peligrosos: recepción EN la región (capacidad local de destino) ---
        dest_dir = f"{BASE}/Destinatarios de residuos peligrosos"
        recibido, recibido_pel = 0.0, {}
        for p in sorted(glob.glob(f"{dest_dir}/dest-sidrep-{anio}*")):
            dd = _load(p)
            rc = _col(dd, "region")
            if rc is None:
                continue
            a = dd[_es_aysen(dd[rc])]
            tc = _col(dd, "cantidad_toneladas")
            if tc is not None and len(a):
                a = a.assign(_t=_ton(a[tc]))
                recibido += float(a["_t"].sum())
                pc = _col(dd, "peligrosidad")
                if pc:
                    for k, v in a.groupby(pc)["_t"].sum().items():
                        recibido_pel[_demojibake(k)] = recibido_pel.get(_demojibake(k), 0) + float(v)
        ResultadoCalculo.objects.create(escenario=esc, modulo="sidrep", clave="recibido_region_ton",
                                        valor=Decimal(str(round(recibido, 2))))
        esc.parametros["recepcion_peligrosos_region"] = {k: round(v, 2) for k, v in recibido_pel.items()}
        esc.save(update_fields=["parametros"])
        w(f"\n  CRUCE PELIGROSOS: recibido EN región Aysén {anio} = {recibido:,.1f} t "
          f"→ {'100% sale de la región (sin gestor RESPEL local)' if recibido == 0 else 'capacidad local parcial'}")
        w(self.style.SUCCESS(f"\n✓ RETC Aysén ingestado (escenario '{esc.nombre}'). Año base {anio}."))
        w("  Nota: valores reales; las diferencias con el informe se marcan en el dashboard (no se fuerzan).")
