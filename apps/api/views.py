"""Vistas del dashboard de actores RCD (datos reales desde la BD)."""
import csv
from urllib.parse import urlencode

from django.db.models import Count
from django.http import HttpResponse
from django.shortcuts import render, get_object_or_404, redirect

from apps.empresas.models import Empresa, ActorFuente, PriorizacionActor
from apps.territorio.models import Comuna
from apps.calculo.models import Escenario, ResultadoCalculo, Proyeccion


def _resultados(nombre):
    """Devuelve {modulo.clave: valor} del escenario indicado (o {})."""
    esc = Escenario.objects.filter(nombre=nombre).order_by("-fecha_creacion").first()
    if not esc:
        return {}, None
    d = {f"{r.modulo}.{r.clave}": float(r.valor) for r in esc.resultados.all()}
    return d, esc


def _bars(items):
    mx = max([v for _, v in items], default=1) or 1
    return [{"label": k, "valor": v, "pct": round(v / mx * 100)} for k, v in items]

UNIVERSO_SII = "1.220"
CRITERIOS = [
    ("Participación en contratos adjudicados", 25), ("Potencial RCD", 25),
    ("Monto / escala de obra", 15), ("Presencia MOP/MINVU", 10),
    ("Declaración SINADER/SIDREP", 10), ("Presencia territorial", 10),
    ("Contactabilidad", 5),
]


def _opciones():
    return {
        "comunas": list(Comuna.objects.filter(actores__isnull=False)
                        .values_list("nombre", flat=True).distinct().order_by("nombre")),
        "fuentes": list(ActorFuente.objects.values_list("fuente", flat=True).distinct().order_by("fuente")),
        "tipos": list(Empresa.objects.exclude(tipo_actor="")
                      .values_list("tipo_actor", flat=True).distinct().order_by("tipo_actor")),
        "prioridades": [c[0] for c in PriorizacionActor._meta.get_field("prioridad").choices],
    }


def _filtrar(request):
    qs = Empresa.objects.all()
    g = request.GET.get
    if g("comuna"):
        qs = qs.filter(comuna__nombre=g("comuna"))
    if g("fuente"):
        qs = qs.filter(fuentes__fuente=g("fuente"))
    if g("tipo"):
        qs = qs.filter(tipo_actor=g("tipo"))
    if g("prioridad"):
        qs = qs.filter(priorizacion__prioridad=g("prioridad"))
    return qs.distinct()


def _fila(e):
    pr = getattr(e, "priorizacion", None)
    return {
        "rut": e.rut, "razon": e.razon_social,
        "comuna": e.comuna.nombre if e.comuna else "—",
        "tipo": e.tipo_actor or "—",
        "fuentes": [f.fuente for f in e.fuentes.all()],
        "contacto": bool(e.contacto),
        "potencial": e.get_potencial_rcd_display() if e.potencial_rcd else "—",
        "prioridad": pr.prioridad if pr else "—",
        "puntaje": pr.puntaje_total if pr else 0,
        "en_muestra": e.en_muestra,
    }


def actores(request):
    qs = _filtrar(request).select_related("comuna", "priorizacion").prefetch_related("fuentes")

    if request.GET.get("export") == "csv":
        resp = HttpResponse(content_type="text/csv")
        resp["Content-Disposition"] = 'attachment; filename="actores_rcd.csv"'
        wr = csv.writer(resp)
        wr.writerow(["RUT", "Razón social", "Comuna", "Tipo", "Fuentes", "Contacto", "Potencial", "Prioridad", "Puntaje"])
        for e in qs:
            f = _fila(e)
            wr.writerow([f["rut"], f["razon"], f["comuna"], f["tipo"], " ".join(f["fuentes"]),
                         "Sí" if f["contacto"] else "No", f["potencial"], f["prioridad"], f["puntaje"]])
        return resp

    n_total = qs.count()
    n_contacto = qs.exclude(contacto="").count()
    comunas = Comuna.objects.filter(actores__in=qs).annotate(n=Count("actores")).order_by("-n").distinct()
    max_com = max([c.n for c in comunas], default=1)
    distribucion = [{"nombre": c.nombre, "n": c.n, "pct": round(c.n / max_com * 100)} for c in comunas]

    fuentes = (ActorFuente.objects.filter(empresa__in=qs).values("fuente")
               .annotate(n=Count("empresa", distinct=True)).order_by("-n"))
    max_f = max([f["n"] for f in fuentes], default=1)
    cobertura = [{"fuente": f["fuente"], "n": f["n"], "pct": round(f["n"] / max_f * 100)} for f in fuentes]

    ranking = qs.filter(priorizacion__isnull=False).order_by("-priorizacion__puntaje_total")[:6]
    filas = [_fila(e) for e in qs[:120]]
    n_alta = qs.filter(priorizacion__prioridad="ALTA").count()

    kpis = [
        {"label": "Empresas construcción SII", "value": UNIVERSO_SII, "icon": "🏢"},
        {"label": "Actores nominales", "value": n_total, "icon": "👥"},
        {"label": "Con contacto", "value": n_contacto, "icon": "📞"},
        {"label": "Comunas cubiertas", "value": len(distribucion), "icon": "📍"},
        {"label": "Prioridad alta", "value": n_alta, "icon": "⭐"},
    ]
    return render(request, "dashboard/actores.html", {
        "active": "actores", "kpis": kpis, "distribucion": distribucion, "cobertura": cobertura,
        "ranking": ranking, "filas": filas, "n_total": n_total,
        "opciones": _opciones(), "sel": request.GET, "qs_export": urlencode(request.GET),
    })


def ficha_actor(request, rut):
    e = get_object_or_404(Empresa.objects.select_related("comuna", "priorizacion"), rut=rut)
    contratos = list(e.contratos.select_related("comuna").all())
    declaraciones = list(e.declaraciones.all())
    indicadores = {
        "n_contratos": len(contratos),
        "monto_total": sum(float(c.monto_mm or 0) for c in contratos),
        "rcd_declarado": sum(float(d.cantidad) for d in declaraciones),
        "comunas": len({c.comuna_id for c in contratos if c.comuna_id} | ({e.comuna_id} if e.comuna_id else set())),
    }
    return render(request, "dashboard/ficha_actor.html", {
        "active": "actores", "e": e, "fuentes": e.fuentes.all(), "contratos": contratos,
        "declaraciones": declaraciones, "indicadores": indicadores,
        "priorizacion": getattr(e, "priorizacion", None),
    })


def seleccion_muestra(request):
    if request.method == "POST":
        e = get_object_or_404(Empresa, rut=request.POST.get("rut"))
        e.en_muestra = not e.en_muestra
        e.save(update_fields=["en_muestra"])
        q = request.POST.get("q", "")
        return redirect(f"{request.path}?{q}" if q else request.path)

    qs = _filtrar(request).select_related("priorizacion", "comuna").prefetch_related("fuentes")
    ranking = qs.filter(priorizacion__isnull=False).order_by("-priorizacion__puntaje_total")[:10]
    seleccionados = Empresa.objects.filter(en_muestra=True)
    balance = list(seleccionados.exclude(tipo_actor="").values("tipo_actor")
                   .annotate(n=Count("id")).order_by("-n"))
    estados = list(Empresa.objects.values("estado_contacto").annotate(n=Count("id")).order_by("-n"))
    filas = [_fila(e) for e in qs[:120]]

    kpis = [
        {"label": "Actores seleccionados", "value": seleccionados.count(), "icon": "👥"},
        {"label": "Alta prioridad", "value": qs.filter(priorizacion__prioridad="ALTA").count(), "icon": "⬆️"},
        {"label": "Media prioridad", "value": qs.filter(priorizacion__prioridad="MEDIA").count(), "icon": "➖"},
        {"label": "Con contacto", "value": qs.exclude(contacto="").count(), "icon": "📞"},
        {"label": "Total catastro", "value": Empresa.objects.count(), "icon": "🗂️"},
    ]
    return render(request, "dashboard/seleccion_muestra.html", {
        "active": "muestra", "kpis": kpis, "criterios": CRITERIOS, "ranking": ranking,
        "balance": balance, "estados": estados, "filas": filas,
        "opciones": _opciones(), "sel": request.GET, "q": urlencode(request.GET),
    })


# ============================= VISTAS DE GENERACIÓN =============================
def _proyeccion_serie():
    esc = Escenario.objects.filter(nombre="Base informe 2024").first()
    if not esc:
        return []
    return [{"anio": p.anio, "ton": float(p.valor_ton)} for p in esc.proyecciones.order_by("anio")]


def resumen(request):
    d, _ = _resultados("Base informe 2024")
    integrada = d.get("estimacion.integrada", 0)
    edif = d.get("edificacion.total", 0)
    op_int = integrada - edif
    serie = _proyeccion_serie()
    proy2044 = next((p["ton"] for p in serie if p["anio"] == 2044), 0)
    kpis = [
        {"label": "Generación estimada 2024 (t)", "value": f"{integrada:,.0f}", "icon": "🏗️"},
        {"label": "Línea base 2024 (t/año)", "value": f"{d.get('linea_base.total',0):,.0f}", "icon": "📍"},
        {"label": "Obras públicas estim. (t)", "value": f"{d.get('obras_publicas.estimado',0):,.0f}", "icon": "🛣️"},
        {"label": "Proyección 2044 (t/año)", "value": f"{proy2044:,.0f}", "icon": "📈"},
    ]
    origen = _bars([("Edificación", edif), ("Obras públicas MOP", op_int)])
    return render(request, "dashboard/resumen.html", {
        "active": "resumen", "kpis": kpis, "origen": origen, "serie": serie,
        "total": integrada,
    })


def obras_publicas(request):
    d, esc = _resultados("Obras públicas MOP 2024")
    if not esc:
        d, esc = _resultados("Base informe 2024")
    est = d.get("obras_publicas.estimado", 0)
    decl = d.get("obras_publicas.declarado_comparable", d.get("obras_publicas.declarado", 0))
    decl_tot = d.get("obras_publicas.declarado_total", decl)
    brecha = d.get("brecha.mop_ton", est - decl)
    kpis = [
        {"label": "RCD estimado MOP (t)", "value": f"{est:,.0f}", "icon": "🛣️"},
        {"label": "RCD declarado MOP (t)", "value": f"{decl_tot:,.0f}", "icon": "📋"},
        {"label": "Brecha (t)", "value": f"{brecha:,.0f}", "icon": "⚖️"},
        {"label": "Brecha (%)", "value": f"{(brecha/est*100) if est else 0:.0f}%", "icon": "📊"},
    ]
    comp = _bars([("Estimado (portafolio×factor)", est), ("Declarado (ORD 331)", decl_tot)])
    # declarado por servicio (real, desde GeneracionResiduo)
    servicios = []
    if esc:
        gr = esc.generacion.filter(metodo="DECLARADA")
        items = [(g.trazabilidad.get("servicio", "—"), float(g.cantidad)) for g in gr]
        servicios = _bars(sorted(items, key=lambda x: -x[1]))
    return render(request, "dashboard/obras_publicas.html", {
        "active": "obras", "kpis": kpis, "comp": comp, "servicios": servicios,
        "nota": "Declarado 100% real (ORD 331); Vialidad ~99% (tierra y piedras). Factor 3,03 publicado (calibrado dedup 2,95).",
    })


def edificacion(request):
    d, _ = _resultados("Edificación INE 2024 (recálculo)")
    INF = {"residencial": 39429, "no_residencial": 8974, "total": 48402}
    rec = {k: d.get(f"edificacion.{k}", 0) for k in ("residencial", "no_residencial", "ampliaciones", "total")}
    filas = [
        {"seg": "Residencial", "rec": rec["residencial"], "inf": INF["residencial"]},
        {"seg": "No residencial", "rec": rec["no_residencial"], "inf": INF["no_residencial"]},
        {"seg": "Ampliaciones", "rec": rec["ampliaciones"], "inf": None},
        {"seg": "TOTAL", "rec": rec["total"], "inf": INF["total"]},
    ]
    kpis = [
        {"label": "Edificación recalculada (t)", "value": f"{rec['total']:,.0f}", "icon": "🏢"},
        {"label": "Edificación informe (t)", "value": f"{INF['total']:,.0f}", "icon": "📄"},
        {"label": "Residencial (t)", "value": f"{rec['residencial']:,.0f}", "icon": "🏠"},
        {"label": "No residencial (t)", "value": f"{rec['no_residencial']:,.0f}", "icon": "🏬"},
    ]
    return render(request, "dashboard/edificacion.html", {
        "active": "edificacion", "kpis": kpis, "filas": filas,
        "nota": "Superficie INE real × factor obra nueva (0,274/0,260) y ampliación (0,135/0,144) × densidad 1,6 t/m³. "
                "Datos reales, sin forzar: el total (48.135 t) difiere del informe (48.402 t) ~0,6%.",
    })


def proyeccion(request):
    serie = _proyeccion_serie()
    bars = _bars([(str(p["anio"]), p["ton"]) for p in serie])
    kpis = [
        {"label": "Año base 2024 (t/año)", "value": f"{serie[0]['ton']:,.0f}" if serie else "—", "icon": "📍"},
        {"label": "Proyección 2044 (t/año)", "value": f"{serie[-1]['ton']:,.0f}" if serie else "—", "icon": "📈"},
        {"label": "Horizonte", "value": "2024–2044", "icon": "🗓️"},
        {"label": "Crecimiento", "value": f"+{(serie[-1]['ton']/serie[0]['ton']-1)*100:.0f}%" if serie else "—", "icon": "⬆️"},
    ]
    return render(request, "dashboard/proyeccion.html", {
        "active": "proyeccion", "kpis": kpis, "serie": serie, "bars": bars,
        "nota": "Tendencial = línea base × variación INACOR-proxy (permisos 0,25 · MOP 0,50 · ocupados 0,25).",
    })


# ============================= LANDING =============================
ICONOS_RUBRO = {
    "AGRI": "🌾", "GANA": "🐄", "SILVIC": "🌲", "PESCA": "🎣", "ACUI": "🐟",
    "TURISMO": "🏨", "COMERCIO": "🏪", "TRANSPORTE": "🚚", "CONSTRUC": "🏗️",
    "MINERIA": "⛏️", "MANUF": "🏭", "GESTORES": "♻️",
}
ORDEN_RUBROS = ["CONSTRUC", "AGRI", "GANA", "SILVIC", "PESCA", "ACUI",
                "MANUF", "MINERIA", "TURISMO", "COMERCIO", "TRANSPORTE", "GESTORES"]
NOMBRES_RUBRO = {
    "AGRI": "Agrícola", "GANA": "Ganadero", "SILVIC": "Silvícola / Forestal",
    "PESCA": "Pesca", "ACUI": "Acuicultura", "TURISMO": "Turismo", "COMERCIO": "Comercio",
    "TRANSPORTE": "Transporte", "CONSTRUC": "Construcción (RCD)", "MINERIA": "Minería",
    "MANUF": "Manufactura", "GESTORES": "Gestores de residuos",
}


def landing(request):
    rubros = []
    for cod in ORDEN_RUBROS:
        activo = cod == "CONSTRUC"
        rubros.append({
            "codigo": cod, "nombre": NOMBRES_RUBRO.get(cod, cod),
            "icon": ICONOS_RUBRO.get(cod, "📦"), "activo": activo,
            "url": "/dashboard/esquema/" if activo else "",
            "estado": "Disponible" if activo else "En preparación",
        })
    return render(request, "landing.html", {"rubros": rubros})


# ============================= DATOS PARA FLOURISH =============================
from django.http import JsonResponse  # noqa: E402


def serie_datos(clave):
    """Devuelve las filas de datos REALES de un dataset (o None si la clave es desconocida).
    Reutilizado por el endpoint JSON (Flourish) y por el render de gráficas del lado servidor."""
    if clave == "origen":
        d, _ = _resultados("Base informe 2024")
        edif = d.get("edificacion.total", 0)
        op = d.get("estimacion.integrada", 0) - edif
        return [{"label": "Edificación", "value": edif}, {"label": "Obras públicas MOP", "value": op}]
    if clave == "proyeccion":
        return [{"label": str(p["anio"]), "value": p["ton"]} for p in _proyeccion_serie()]
    if clave == "obras":
        d, _ = _resultados("Obras públicas MOP 2024")
        return [{"label": "Estimado", "value": d.get("obras_publicas.estimado", 0)},
                {"label": "Declarado", "value": d.get("obras_publicas.declarado_total", 0)}]
    if clave == "edificacion":
        d, _ = _resultados("Edificación INE 2024 (recálculo)")
        return [{"label": k.title(), "value": d.get(f"edificacion.{k}", 0)} for k in ("residencial", "icef", "servicios")]
    if clave == "actores_comuna":
        return [{"label": c.nombre, "value": c.actores.count()}
                for c in Comuna.objects.filter(actores__isnull=False).distinct()]
    if clave in ("comp_edif", "comp_vial"):
        from apps.calculo.perfiles import construccion as _C
        src = _C.COMPOSICION_EDIFICACION if clave == "comp_edif" else _C.COMPOSICION_VIALIDAD
        return [{"label": m[0], "ler": m[1], "value": m[3], "pct": m[2], "clase": m[4]} for m in src]
    if clave in ("comp_sinader", "comp_sidrep"):
        e = Escenario.objects.filter(nombre="RETC Aysén (real)").first()
        if not e:
            return []
        key = "composicion_sinader" if clave == "comp_sinader" else "composicion_sidrep"
        comp = e.parametros.get(key, {})
        rows = []
        for k, v in comp.items():
            label = k.split("|", 1)[1].strip()[:36] if "|" in k else k
            rows.append({"label": label, "value": v})
        return sorted(rows, key=lambda r: -r["value"])
    if clave in ("campana_peligro", "campana_comuna"):
        e = Escenario.objects.filter(nombre="Campaña verano 2026 (real)").first()
        if not e:
            return []
        key = "por_peligrosidad_kg" if clave == "campana_peligro" else "por_comuna_kg"
        d = e.parametros.get(key, {})
        return sorted([{"label": k, "value": v} for k, v in d.items()], key=lambda r: -r["value"])
    if clave in ("tipologia_obras", "mop_comuna"):
        e = Escenario.objects.filter(nombre="Obras Mercado Público + MOP (real)").first()
        if not e:
            return []
        key = "tipologia_proyectos" if clave == "tipologia_obras" else "comuna_mop"
        d = e.parametros.get(key, {})
        rows = sorted([{"label": str(k)[:38], "value": v} for k, v in d.items()], key=lambda r: -r["value"])
        return rows[:12]
    if clave == "inacor_proxy":
        from apps.calculo.perfiles import construccion as _C
        i = _C.INACOR
        return [{"label": str(y), "value": round(i["valor_2024"] + i["pendiente_anual"] * (y - i["anio_base_proyeccion"]), 1)}
                for y in range(2019, i["horizonte"] + 1)]
    if clave in ("sii_comuna", "sii_subrubro"):
        e = Escenario.objects.filter(nombre="SII construcción Aysén (real)").first()
        if not e:
            return []
        key = "por_comuna" if clave == "sii_comuna" else "por_subrubro"
        d = e.parametros.get(key, {})
        return sorted([{"label": str(k), "value": v} for k, v in d.items()], key=lambda r: -r["value"])
    TRAZA = {"traza_trat": "tratamiento_sinader", "traza_trat2": "tratamiento2_sinader",
             "traza_dcom": "destino_comuna_sinader", "traza_dreg": "destino_region_sinader",
             "traza_dest": "destino_estab_sinader"}
    if clave in TRAZA:
        e = Escenario.objects.filter(nombre="RETC Aysén (real)").first()
        if not e:
            return []
        d = e.parametros.get(TRAZA[clave], {})
        return sorted([{"label": str(k)[:42], "value": v} for k, v in d.items()], key=lambda r: -r["value"])
    return None


def datos_chart(request, clave):
    """Dataset de una gráfica. JSON por defecto; CSV con ?format=csv (import directo a Flourish)."""
    rows = serie_datos(clave)
    if rows is None:
        return JsonResponse({"error": "clave desconocida"}, status=404)
    if request.GET.get("format") == "csv":
        resp = HttpResponse(content_type="text/csv; charset=utf-8")
        resp["Content-Disposition"] = f'attachment; filename="{clave}.csv"'
        cols = list({k: None for r in rows for k in r}.keys())  # unión de claves, orden estable
        wr = csv.writer(resp)
        wr.writerow(cols)
        for r in rows:
            wr.writerow([r.get(c, "") for c in cols])
        return resp
    return JsonResponse({"clave": clave, "data": rows})
