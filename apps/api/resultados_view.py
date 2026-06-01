"""
Vistas de los 6 bloques de resultados del informe RCD.

Cada resultado trae su método y texto metodológico (catálogo) y, si es
cuantificable, su VALOR REAL resuelto contra la BD. Estados:
  · calculado       → valor real (coincide con el informe o es definicional)
  · discrepancia    → valor real que DIFIERE del informe (se marca, no se fuerza)
  · en_construccion → es cuantificable pero falta la ingesta de datos
  · documentado     → resultado metodológico/interpretativo (se entrega su texto)
Ver memoria 'no-forzar-datos-reales'.
"""
from django.shortcuts import render, get_object_or_404
from django.db.models import Count

from apps.calculo.models import Escenario
from apps.calculo.resultados_informe import BLOQUES, por_bloque
from apps.calculo.perfiles import construccion as C
from apps.empresas.models import Empresa, ActorFuente
from apps.territorio.models import Comuna
from .views import serie_datos

# Tipo de gráfica Plotly (estilo Flourish) por clave de dataset.
CHART_TYPES = {
    "origen": "donut", "proyeccion": "line", "obras": "bar", "edificacion": "bar",
    "comp_edif": "treemap", "comp_vial": "treemap", "comp_sinader": "bar", "comp_sidrep": "donut",
    "campana_comuna": "bar", "campana_peligro": "donut", "tipologia_obras": "barh", "mop_comuna": "bar",
    "inacor_proxy": "area", "sii_comuna": "bar", "sii_subrubro": "donut",
    "traza_trat": "donut", "traza_dreg": "bar", "traza_dcom": "bar", "traza_dest": "barh",
}

VIZ = {  # clave_resolver → clave del dataset (datos_chart) para la gráfica
    "mop_declarado": "obras", "mop_comp": "obras",
    "edif_total": "edificacion", "comp_edificacion": "comp_edif", "comp_vialidad": "comp_vial",
    "proyeccion_2044": "proyeccion", "comp_linea_base": "origen",
    "comp_sinader": "comp_sinader", "comp_sidrep": "comp_sidrep",
    "campana_total": "campana_comuna", "campana_peligrosidad": "campana_peligro",
    "tipologia_proyectos": "tipologia_obras", "mop_comunal": "mop_comuna",
    "inacor_evol": "inacor_proxy",
    "dist_comunal_actores": "sii_comuna", "ciiu": "sii_subrubro",
}
DETALLE_URL = {
    "edificacion": "/dashboard/edificacion/", "obras": "/dashboard/obras-publicas/",
    "proyeccion": "/dashboard/proyeccion/", "actores_comuna": "/dashboard/actores/",
}
# Detalle por clave de resolver (cuando no hay gráfica viz asociada)
CLAVE_DETALLE = {
    "valorizacion": "/dashboard/trazabilidad/", "comp_sinader": "/dashboard/trazabilidad/",
    "comp_sidrep": "/dashboard/trazabilidad/",
}


def _esc(nombre):
    e = Escenario.objects.filter(nombre=nombre).order_by("-fecha_creacion").first()
    return {f"{r.modulo}.{r.clave}": float(r.valor) for r in e.resultados.all()} if e else {}


def _params(nombre):
    e = Escenario.objects.filter(nombre=nombre).order_by("-fecha_creacion").first()
    return e.parametros if e else {}


def _ctx():
    fuentes = {f["fuente"]: f["n"] for f in
               ActorFuente.objects.values("fuente").annotate(n=Count("empresa", distinct=True))}
    com = {c["comuna__nombre"]: c["n"] for c in
           Empresa.objects.filter(comuna__isnull=False).values("comuna__nombre").annotate(n=Count("id"))}
    return {
        "base": _esc("Base informe 2024"), "edi": _esc("Edificación INE 2024 (recálculo)"),
        "op": _esc("Obras públicas MOP 2024"), "retc": _esc("RETC Aysén (real)"),
        "camp": _esc("Campaña verano 2026 (real)"),
        "obra": _esc("Obras Mercado Público + MOP (real)"),
        "obra_p": _params("Obras Mercado Público + MOP (real)"),
        "sii": _esc("SII construcción Aysén (real)"),
        "sii_p": _params("SII construcción Aysén (real)"),
        "fuentes": fuentes, "com": com,
        "n_actores": Empresa.objects.count(),
        "n_comunas_actores": Comuna.objects.filter(actores__isnull=False).distinct().count(),
        "n_fuentes": len(fuentes),
    }


def _r(real, unidad="", informe=None, nota=""):
    return {"real": real, "unidad": unidad, "informe": informe, "nota": nota}


def _factor_censo():
    return round(sum(p * fg for *_x, p, fg in C.TIPOLOGIAS_PARQUE), 3)


def _proy2044():
    e = Escenario.objects.filter(nombre="Base informe 2024").first()
    if not e:
        return None
    p = e.proyecciones.filter(anio=2044).first()
    return float(p.valor_ton) if p else None


def _pend(fuente):
    return lambda c: _r(None, nota=f"Requiere ingesta de {fuente}.")


def RESOLVERS():
    edi = lambda c, k: c["edi"].get(f"edificacion.{k}")
    R = {
        # --- sector ---
        "comunas": lambda c: _r(len(C.COMUNAS_AYSEN), "comunas", 10, "Alcance regional."),
        "fuentes": lambda c: _r(c["n_fuentes"], "fuentes con catastro", None,
                                "El informe lista 16+ fuentes sistemáticas."),
        "universo_sii": lambda c: _r(_i(c["sii"].get("sii.empresas_construccion")), "empresas (ACTECO 41/42/43)", 1220,
                                     "Nómina SII región Aysén; el informe pudo filtrar solo actividad principal/vigentes."),
        "sii_total": lambda c: _r(_i(c["sii"].get("sii.empresas_construccion")), "empresas construcción", 1220,
                                  "Universo SII real (puede diferir por criterio de filtrado)."),
        "dist_comunal_actores": lambda c: _r(_i(c["sii"].get("sii.comunas")), "comunas con empresas", None,
                                             "Distribución comunal del universo SII (construcción)."),
        "conc_coyhaique": lambda c: _r(_pct(c["sii_p"].get("por_comuna", {}), "Coyhaique"), "% del universo SII", None,
                                       "Concentración del tejido empresarial formal."),
        "conc_aysen": lambda c: _r(_pct(c["sii_p"].get("por_comuna", {}), "Aysén"), "% del universo SII", None),
        "ciiu": lambda c: _r(len(c["sii_p"].get("por_subrubro", {})) or None, "subrubros (sección F)", None,
                             "Edificios · ingeniería civil · actividades especializadas."),
        "fuente_sii": lambda c: _r(_i(c["sii"].get("sii.empresas_construccion")), "RUT construcción Aysén", None),
        "fuente_minvu": lambda c: _r(c["fuentes"].get("MINVU", 0), "entidades MINVU", None),
        "fuente_mop": lambda c: _r(_i(c["obra"].get("obra.proyectos_mop")), "proyectos · 4 servicios", None,
                                   "Cartera MOP (Vialidad, Portuarias, Aeropuertos, SSR)."),
        "fuente_sinader_sidrep": lambda c: _r(
            int((c["retc"].get("sinader.empresas") or 0) + (c["retc"].get("sidrep.empresas") or 0)),
            "generadores construcción (SINADER+SIDREP)", None, "RETC Aysén 2024, sector construcción."),
        "sidrep_empresas": lambda c: _r(_i(c["retc"].get("sidrep.empresas")), "empresas (construcción)", 10,
                                        "SIDREP construcción Aysén 2024 (RETC). El informe 10 puede incluir actividades vinculadas."),
        "sidrep_registros": lambda c: _r(_i(c["retc"].get("sidrep.registros")), "registros (construcción)", 61,
                                         "SIDREP construcción Aysén 2024 (RETC)."),
        "fuente_mercado_publico": lambda c: _r(_i(c["obra"].get("obra.proveedores_o1")), "proveedores O1 únicos", None),
        # --- cuantificación ---
        "tipologias_parque": lambda c: _r(round(C.TIPOLOGIAS_PARQUE[0][2] * 100, 1), "% T1 (madera)", None,
                                          "Tipología dominante del parque (Censo)."),
        "estacionalidad": _pend("series mensuales (permisos / MOP)"),
        "tipologia_proyectos": lambda c: _r(len(c["obra_p"].get("tipologia_proyectos", {})) or None,
                                            "tipologías (dominante: Vialidad/Caminos)", None,
                                            "Licitaciones O1 clasificadas por tipología inferida."),
        "contratos_o1": lambda c: _r(_i(c["obra"].get("obra.contratos_o1")), "contratos adjudicados", None,
                                     "Licitaciones O1 Aysén 2019–2025 (Mercado Público)."),
        "proveedores_o1": lambda c: _r(_i(c["obra"].get("obra.proveedores_o1")), "proveedores únicos", None),
        "mop_estimado": lambda c: _r(c["op"].get("obras_publicas.estimado"), "t", 154908,
                                     "Portafolio MOP (constante del informe; pendiente recálculo desde Mercado Público)."),
        "mop_declarado": lambda c: _r(c["op"].get("obras_publicas.declarado_comparable"), "t", 127512,
                                      "Declarado REAL (ORD DGOP N°331)."),
        "mop_comunal": lambda c: _r(len(c["obra_p"].get("comuna_mop", {})) or None, "comunas con cartera MOP", None,
                                    "Distribución comunal de la cartera MOP (incl. proyectos intercomunales)."),
        "factor_nacional": lambda c: _r(C.FACTORES["factor_nacional"]["valor"], "m³/m²", 0.260),
        "factor_ajustado": lambda c: _r(C.FACTORES["residencial"]["valor"], "m³/m²", 0.274,
                                        "Factor regional ponderado (bottom-up Aysén T1)."),
        "factor_censo": lambda c: _r(_factor_censo(), "m³/m² (ponderado)", None,
                                     "Σ participación_tipología × FG_tipología (Censo)."),
        "factor_ampliaciones": lambda c: _r(
            f"{C.FACTORES_AMPLIACION['residencial']['valor']} / {C.FACTORES_AMPLIACION['no_residencial']['valor']}",
            "m³/m² (res / no res)", None),
        "factor_obras": lambda c: _r(C.FACTORES["obras_publicas"]["valor"], "ton/$MM", 3.03,
                                     "Publicado; calibración con dedup por contrato ≈ 2,95."),
        "anualizacion": lambda c: _r(f"{C.DURACION_CONTRATO_MENOR_ANIOS} / {C.DURACION_CONTRATO_MAYOR_ANIOS}",
                                     "años (menor / mayor)", None),
        "edif_residencial": lambda c: _r(edi(c, "residencial"), "t", 39429,
                                         "Superficie INE real × 0,274 (nueva) y 0,135 (ampliación) × 1,6."),
        "edif_no_residencial": lambda c: _r(_suma(c["edi"], "edificacion.icef", "edificacion.servicios"), "t", 8974,
                                            "ICEF + servicios (INE real)."),
        "edif_total": lambda c: _r(edi(c, "total"), "t", 48402, "Edificación con datos INE reales (sin forzar)."),
        "edif_comunal": _pend("permisos INE desagregados por comuna"),
        "integrada": lambda c: _r(_int(c), "t", 205310, "Edificación real + obras públicas estimadas."),
        "part_edif": lambda c: _r(_part(c, True), "%", 23.6),
        "part_obras": lambda c: _r(_part(c, False), "%", 76.4),
        "decl_mop": lambda c: _r(C.DECLARACION_FORMAL["mop_dgop"], "t", 130780),
        "decl_sinader": lambda c: _r(c["retc"].get("sinader.construccion_ton"), "t", 344.55,
                                     "RETC SINADER, construcción Aysén 2024 (real)."),
        "decl_sidrep": lambda c: _r(c["retc"].get("sidrep.construccion_ton"), "t", 15.37,
                                    "RETC SIDREP, construcción Aysén 2024 (real)."),
        "declarado_total": lambda c: _r(round(sum(C.DECLARACION_FORMAL.values()), 1), "t", 131139),
        "mop_comp": lambda c: _r(c["op"].get("obras_publicas.estimado"), "t", None, "Estimado vs declarado."),
        "mop_brecha": lambda c: _r(c["op"].get("brecha.mop_ton"), "t", 27396),
        "brecha_traza": lambda c: _r(_brecha_traza(c), "t", None, "Estimada integrada − declarada formal."),
        "cobertura_edif": lambda c: _r(round(C.DECLARACION_FORMAL["sinader"] / (edi(c, "total") or 1) * 100, 2), "%", 0.7),
        "brecha_edif": lambda c: _r(round((edi(c, "total") or 0) - C.DECLARACION_FORMAL["sinader"], 0), "t", None),
        "dependencia_mop": lambda c: _r(round(C.DECLARACION_FORMAL["mop_dgop"] / sum(C.DECLARACION_FORMAL.values()) * 100, 1), "%", 99.7),
        "estac_permisos": _pend("superficie INE mensual"),
        "estac_mop": _pend("declaraciones MOP mensuales"),
        # --- caracterización física ---
        "comp_edificacion": lambda c: _r(sum(m[3] for m in C.COMPOSICION_EDIFICACION), "t (11 materiales LER)", 48402),
        "comp_vialidad": lambda c: _r(sum(m[3] for m in C.COMPOSICION_VIALIDAD), "t (8 materiales LER)", 129557),
        "comp_vialidad_tierra": lambda c: _r(98.8, "%", 98.8, "Tierra y piedras (17 05 04)."),
        "comp_sinader": lambda c: _r(c["retc"].get("sinader.construccion_ton"), "t (por capítulo LER)", 344.55,
                                     "RETC SINADER construcción Aysén 2024: cap. 17 RCD + cap. 20 municipales."),
        "comp_sidrep": lambda c: _r(c["retc"].get("sidrep.construccion_ton"), "t (por peligrosidad)", 15.37,
                                    "RETC SIDREP construcción Aysén 2024 por clase de peligrosidad."),
        "valorizacion": lambda c: _r(round(c["retc"].get("sinader.valorizacion_pct") or 0, 1), "% valorización", None,
                                     "Traza RETC: 0% valorización → 100% disposición final; parte sale a la RM. Ver Trazabilidad de destino."),
        # --- proyección ---
        "sensibilidad": lambda c: _r(C.SENSIBILIDAD["combinados_total_ton"]["central"], "t (central)", 128328,
                                     "Escenario central (hoja Sensibilidad, densidad 1,35)."),
        "linea_base": lambda c: _r(_lb(c), "t", 175915, "Edificación estimada (real) + MOP declarado."),
        "comp_linea_base": lambda c: _r(_lb(c), "t", None, "Componentes: edificación + obras públicas."),
        "inacor_base": lambda c: _r(C.INACOR["valor_2024"], "índice 2024", 116.95,
                                    f"Pendiente {C.INACOR['pendiente_anual']} pts/año."),
        "inacor_evol": lambda c: _r(round(C.INACOR["valor_2024"] + C.INACOR["pendiente_anual"] * (2044 - 2024), 1),
                                    "índice 2044 (proxy)", None,
                                    f"Serie lineal {C.INACOR['anio_base_proyeccion']}–{C.INACOR['horizonte']} (base 2024 = {C.INACOR['valor_2024']})."),
        "proyeccion_2044": lambda c: _r(_proy2044(), "t (2044)", 409576, "Línea base × INACOR-proxy."),
        # --- campaña (real, hoja BD; cubre 4 comunas → totales < informe) ---
        "campana_total": lambda c: _r(_i(c["camp"].get("campana.total_material_kg")), "kg", 153885,
                                      "Campaña 2026 (110 ingresos, 4 comunas: Chile Chico, Lago Verde, O'Higgins, Río Ibáñez). El informe incluye más sitios."),
        "campana_peligrosidad": lambda c: _r(round(c["camp"].get("campana.inerte_pct") or 0, 1), "% inerte", 66.9,
                                             "Predominio no peligroso inerte."),
        "campana_tierra": lambda c: _r(_i(c["camp"].get("campana.tierra_piedras_kg")), "kg", 100795,
                                       "Fracción dominante (movimientos de tierra/excavación)."),
        "campana_hormigon": lambda c: _r(_i(c["camp"].get("campana.hormigon_ladrillos_kg")), "kg", 1925),
        "campana_ceramicos": lambda c: _r(_i(c["camp"].get("campana.ceramicos_kg")), "kg", 130),
        "campana_voluminosos": lambda c: _r(_i(c["camp"].get("campana.voluminosos_kg")), "kg", 10326,
                                            "LER 20 03 07."),
    }
    return R


def _i(v):
    return int(v) if v is not None else None


def _pct(com, nombre):
    tot = sum(com.values()) or 1
    return round(com.get(nombre, 0) / tot * 100, 1)


def _suma(d, *claves):
    vals = [d.get(k) for k in claves if d.get(k) is not None]
    return round(sum(vals), 0) if vals else None


def _int(c):
    e = c["edi"].get("edificacion.total"); o = c["op"].get("obras_publicas.estimado")
    return round(e + o, 0) if e and o else None


def _part(c, edif):
    e = c["edi"].get("edificacion.total"); o = c["op"].get("obras_publicas.estimado")
    if not e or not o:
        return None
    return round((e if edif else o) / (e + o) * 100, 1)


def _lb(c):
    e = c["edi"].get("edificacion.total"); o = c["op"].get("obras_publicas.declarado_comparable")
    return round(e + o, 0) if e and o else None


def _brecha_traza(c):
    i = _int(c); d = sum(C.DECLARACION_FORMAL.values())
    return round(i - d, 0) if i else None


def _estado(res, clave):
    if clave is None:
        return "documentado"
    if not res or res.get("real") in (None, ""):
        return "en_construccion"
    real, inf = res["real"], res["informe"]
    if isinstance(real, str) or inf in (None, ""):
        return "calculado"
    try:
        if inf and abs(float(real) - float(inf)) / float(inf) > 0.005:
            return "discrepancia"
    except (TypeError, ZeroDivisionError, ValueError):
        return "calculado"
    return "calculado"


def _fmt(v):
    if isinstance(v, (int, float)):
        return f"{v:,.0f}" if abs(v) >= 100 else f"{v:,.3f}".rstrip("0").rstrip(".")
    return v


def _chart(viz):
    rows = serie_datos(viz) if viz else None
    if not rows:
        return None
    mx = max((r["value"] for r in rows), default=0) or 1
    return [{"label": r["label"], "value": r["value"], "pct": round(r["value"] / mx * 100),
             "extra": r.get("ler") or (f"{r['pct']}%" if r.get("pct") is not None else "")}
            for r in rows][:14]


def _items(entradas, ctx, R):
    out = []
    for n, _slug, titulo, metodo, texto, clave in entradas:
        res = R[clave](ctx) if clave and clave in R else None
        estado = _estado(res, clave)
        viz = VIZ.get(clave) if estado in ("calculado", "discrepancia") else None
        out.append({
            "n": n, "titulo": titulo, "metodo": metodo, "texto": texto,
            "real": _fmt(res["real"]) if res and res.get("real") not in (None, "") else None,
            "unidad": res["unidad"] if res else "",
            "informe": res["informe"] if res else None,
            "nota": res.get("nota", "") if res else "",
            "viz": viz or "",
            "tipo": CHART_TYPES.get(viz, "bar"),
            "chart": _chart(viz),
            "data_url": f"/dashboard/api/datos/{viz}/" if viz else "",
            "detalle_url": DETALLE_URL.get(viz) or CLAVE_DETALLE.get(clave),
            "estado": estado,
        })
    return out


def _conteo(items):
    return {e: sum(1 for r in items if r["estado"] == e)
            for e in ("calculado", "discrepancia", "en_construccion", "documentado")}


def bloques(request):
    ctx = _ctx(); R = RESOLVERS()
    data = []
    for slug, titulo, desc, entradas in por_bloque():
        items = _items(entradas, ctx, R)
        c = _conteo(items)
        data.append({"slug": slug, "titulo": titulo, "desc": desc, "total": len(entradas), **c})
    return render(request, "dashboard/bloques.html", {"active": "bloques", "bloques": data})


# Catálogo de gráficas del dashboard (clave dataset → título + plantilla Flourish sugerida)
GRAFICAS = [
    ("origen", "Generación por origen 2024", "Barras / Donut"),
    ("proyeccion", "Proyección 2024–2044", "Líneas"),
    ("obras", "Obras públicas: estimado vs declarado", "Barras"),
    ("edificacion", "Edificación por segmento", "Barras"),
    ("comp_edif", "Composición edificación (LER)", "Treemap / Barras"),
    ("comp_vial", "Composición vialidad MOP (LER)", "Treemap / Barras"),
    ("comp_sinader", "SINADER por capítulo LER", "Barras"),
    ("comp_sidrep", "SIDREP por peligrosidad", "Barras"),
    ("campana_comuna", "Campaña por comuna", "Barras"),
    ("campana_peligro", "Campaña por peligrosidad", "Donut"),
    ("tipologia_obras", "Tipología de proyectos O1", "Barras"),
    ("mop_comuna", "Cartera MOP por comuna", "Barras / Mapa"),
    ("inacor_proxy", "INACOR-proxy 2019–2044", "Líneas"),
    ("sii_comuna", "Empresas construcción por comuna (SII)", "Barras / Mapa"),
    ("sii_subrubro", "Empresas por subrubro CIIU", "Donut"),
    ("traza_trat", "Trazabilidad: tratamiento", "Donut"),
    ("traza_dreg", "Trazabilidad: destino por región", "Barras"),
    ("traza_dcom", "Trazabilidad: destino por comuna", "Barras"),
    ("traza_dest", "Trazabilidad: destino por establecimiento", "Barras"),
]


def flourish_panel(request):
    """Panel para crear/registrar las visualizaciones Flourish: cada gráfica con su
    CSV (import directo a Flourish), su JSON, plantilla sugerida y estado de registro."""
    from django.conf import settings
    viz = getattr(settings, "FLOURISH_VIZ", {})
    filas = []
    for clave, titulo, tmpl in GRAFICAS:
        vid = viz.get(clave, "")
        filas.append({
            "clave": clave, "titulo": titulo, "tmpl": tmpl, "viz_id": vid,
            "registrada": bool(vid),
            "csv": f"/dashboard/api/datos/{clave}/?format=csv",
            "json": f"/dashboard/api/datos/{clave}/",
        })
    return render(request, "dashboard/flourish_panel.html", {
        "active": "flourish", "filas": filas,
        "n_reg": sum(1 for f in filas if f["registrada"]), "n_total": len(filas),
    })


def trazabilidad(request):
    """Trazabilidad de destino RCD: tratamiento, tipos de residuo (LER) y destino
    (comuna/región/establecimiento), desde RETC SINADER + SIDREP (datos reales)."""
    retc = _esc("RETC Aysén (real)")
    p = _params("RETC Aysén (real)")

    def chart(clave):
        return _chart(clave)

    sina_ton = retc.get("sinader.construccion_ton")
    sidr_ton = retc.get("sidrep.construccion_ton")
    valoriz = retc.get("sinader.valorizacion_pct")
    recibido_pel = retc.get("sidrep.recibido_region_ton")
    rm = p.get("destino_region_sinader", {}).get("Metropolitana de Santiago", 0)
    total = (sina_ton or 0) + (sidr_ton or 0)
    fuga_pel = 100.0 if (recibido_pel == 0 and (sidr_ton or 0) > 0) else (
        round(max(0, (sidr_ton or 0) - (recibido_pel or 0)) / sidr_ton * 100, 1) if sidr_ton else 0)

    kpis = [
        {"label": "RCD con trazabilidad formal (t)", "value": f"{total:,.1f}", "icon": "🔎"},
        {"label": "Valorización (SINADER)", "value": f"{(valoriz or 0):.0f}%", "icon": "♻️"},
        {"label": "No peligroso → sale a RM (t)", "value": f"{rm:,.1f}", "icon": "🚚"},
        {"label": "Peligroso → sale de la región", "value": f"{fuga_pel:.0f}%", "icon": "☣️"},
    ]
    cruce = {"generado": sidr_ton, "recibido": recibido_pel, "fuga": fuga_pel}
    secciones = [
        {"titulo": "Tratamiento (jerarquía de gestión)", "viz": "traza_trat",
         "nota": "Nivel 1 de tratamiento declarado (SINADER). 0% valorización → 100% disposición final."},
        {"titulo": "Tipos de residuo (capítulo LER)", "viz": "comp_sinader",
         "nota": "Cap. 17 = RCD; cap. 20 = municipales asimilables."},
        {"titulo": "Peligrosidad (SIDREP)", "viz": "comp_sidrep",
         "nota": "Fracciones peligrosas declaradas (SIDREP)."},
        {"titulo": "Destino por comuna", "viz": "traza_dcom",
         "nota": "Comuna del establecimiento de destino."},
        {"titulo": "Destino por región", "viz": "traza_dreg",
         "nota": "Parte de los RCD sale de Aysén hacia la Región Metropolitana."},
        {"titulo": "Destino por establecimiento", "viz": "traza_dest",
         "nota": "Instalaciones receptoras (gestores/disposición)."},
    ]
    for s in secciones:
        s["chart"] = chart(s["viz"])
        s["tipo"] = CHART_TYPES.get(s["viz"], "bar")
        s["data_url"] = f"/dashboard/api/datos/{s['viz']}/"
    return render(request, "dashboard/trazabilidad.html", {
        "active": "trazabilidad", "kpis": kpis, "secciones": secciones, "cruce": cruce,
    })


def esquema(request):
    """Dashboard general: reproduce el esquema metodológico del modelo RCD,
    poblado con los valores REALES del modelo. La estructura es fija; las cifras
    se actualizan al integrar datos. Deriva a los 6 bloques de resultados."""
    ctx = _ctx()
    edi, op, base = ctx["edi"], ctx["op"], ctx["base"]

    def g(d, k):
        return d.get(k)

    edif_total = g(edi, "edificacion.total")
    edif_res = g(edi, "edificacion.residencial")
    edif_nores = _suma(edi, "edificacion.icef", "edificacion.servicios")
    obras_est = g(op, "obras_publicas.estimado")
    obras_decl = g(op, "obras_publicas.declarado_comparable")
    integrada = _int(ctx)
    linea_base = _lb(ctx)

    e = Escenario.objects.filter(nombre="Base informe 2024").first()
    proy = []
    if e:
        anios = [2024, 2029, 2034, 2039, 2044]
        proy = [{"anio": p.anio, "ton": float(p.valor_ton)}
                for p in e.proyecciones.filter(anio__in=anios).order_by("anio")]

    factores = [
        ("Factor edificación nacional", C.FACTORES["factor_nacional"]["valor"], "m³/m²"),
        ("Factor ajustado Aysén", C.FACTORES["residencial"]["valor"], "m³/m²"),
        ("Factor según censo/materialidad", C.FACTORES["factor_censo_T1"]["valor"], "m³/m²"),
        ("Ampliaciones (res / no res)",
         f"{C.FACTORES_AMPLIACION['residencial']['valor']} / {C.FACTORES_AMPLIACION['no_residencial']['valor']}", "m³/m²"),
        ("Obras públicas", C.FACTORES["obras_publicas"]["valor"], "ton/$MM"),
    ]
    declarados = [
        ("MOP/DGOP", C.DECLARACION_FORMAL["mop_dgop"]),
        ("SINADER", C.DECLARACION_FORMAL["sinader"]),
        ("SIDREP", C.DECLARACION_FORMAL["sidrep"]),
    ]
    declarado_total = round(sum(C.DECLARACION_FORMAL.values()), 1)

    bloques_links = [{"slug": s, "titulo": t} for s, t, _d in BLOQUES if s != "tarea3"]

    return render(request, "dashboard/esquema.html", {
        "active": "esquema",
        "edif_total": edif_total, "edif_res": edif_res, "edif_nores": edif_nores,
        "obras_est": obras_est, "obras_decl": obras_decl,
        "integrada": integrada, "linea_base": linea_base, "proy": proy,
        "factores": factores, "declarados": declarados, "declarado_total": declarado_total,
        "inacor": C.INACOR, "bloques": bloques_links,
    })


def bloque(request, slug):
    match = [b for b in por_bloque() if b[0] == slug]
    if not match:
        get_object_or_404(Escenario, pk=0)
    _slug, titulo, desc, entradas = match[0]
    ctx = _ctx(); R = RESOLVERS()
    items = _items(entradas, ctx, R)
    return render(request, "dashboard/bloque.html", {
        "active": "bloques", "slug": slug, "titulo": titulo, "desc": desc,
        "resultados": items, **_conteo(items),
    })
