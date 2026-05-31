"""
Motor de priorización de actores RCD (fórmula §13 del spec de actores).

puntaje = 0.25·contratos + 0.25·potencial + 0.15·monto + 0.10·formalidad
        + 0.10·declaracion + 0.10·territorial + 0.05·contactabilidad
Cada sub-puntaje en 0–100; total en 0–100 → prioridad.
"""
PESOS = {
    "contratos": 0.25, "potencial": 0.25, "monto": 0.15, "formalidad": 0.10,
    "declaracion": 0.10, "territorial": 0.10, "contactabilidad": 0.05,
}
POTENCIAL_PUNTOS = {"MUY_ALTO": 100, "ALTO": 80, "MEDIO": 50, "BAJO": 20, "NINGUNO": 0, "": 0}
COMUNAS_PRIORITARIAS = {"Coyhaique", "Aysén"}   # mayor actividad/concentración


def _p_contratos(n):
    return min(100, n * 20)                       # 5+ contratos → 100


def _p_monto(monto_total_mm):
    return min(100, round(float(monto_total_mm or 0) / 200.0 * 100))   # 200 $MM → 100


def _p_formalidad(empresa):
    fuentes = {f.fuente for f in empresa.fuentes.all()}
    vig_mop = empresa.fuentes.filter(fuente="MOP", vigente=True).exists()
    if vig_mop:
        return 100
    if "MINVU" in fuentes:
        return 70
    if "MOP" in fuentes:
        return 50
    return 0


def _p_declaracion(empresa):
    fuentes = {f.fuente for f in empresa.fuentes.all()}
    tiene_sinader = "SINADER" in fuentes
    tiene_sidrep = "SIDREP" in fuentes
    if tiene_sinader and tiene_sidrep:
        return 100
    if tiene_sinader or tiene_sidrep:
        return 70
    return 0


def _p_territorial(empresa):
    comunas = {c.comuna.nombre for c in empresa.contratos.all() if c.comuna_id}
    if empresa.comuna_id:
        comunas.add(empresa.comuna.nombre)
    if comunas & COMUNAS_PRIORITARIAS:
        return 100
    return 60 if comunas else 0


def _p_contactabilidad(empresa):
    return 100 if empresa.contacto else 0


def clasificar(total):
    if total >= 80:
        return "ALTA", "encuestar"
    if total >= 60:
        return "MEDIA", "entrevistar"
    if total >= 40:
        return "BAJA", "monitorear"
    return "REFERENCIAL", "descartar"


def calcular(empresa):
    """Calcula y persiste la PriorizacionActor de una empresa. Devuelve el objeto."""
    from apps.empresas.models import PriorizacionActor

    contratos = list(empresa.contratos.all())
    n = len(contratos)
    monto_total = sum(float(c.monto_mm or 0) for c in contratos)

    sub = {
        "contratos": _p_contratos(n),
        "potencial": POTENCIAL_PUNTOS.get(empresa.potencial_rcd, 0),
        "monto": _p_monto(monto_total),
        "formalidad": _p_formalidad(empresa),
        "declaracion": _p_declaracion(empresa),
        "territorial": _p_territorial(empresa),
        "contactabilidad": _p_contactabilidad(empresa),
    }
    total = round(sum(sub[k] * PESOS[k] for k in PESOS))
    prioridad, recomendacion = clasificar(total)

    motivos = []
    if sub["contratos"] >= 80: motivos.append("contratos adjudicados")
    if sub["potencial"] >= 80: motivos.append("alto potencial RCD")
    if sub["declaracion"] >= 70: motivos.append("declara residuos")
    elif sub["potencial"] >= 80: motivos.append("sin declaración (brecha)")
    motivo = ", ".join(motivos)[:200]

    obj, _ = PriorizacionActor.objects.update_or_create(
        empresa=empresa,
        defaults={
            "puntaje_contratos": sub["contratos"], "puntaje_potencial": sub["potencial"],
            "puntaje_monto": sub["monto"], "puntaje_formalidad": sub["formalidad"],
            "puntaje_declaracion": sub["declaracion"], "puntaje_territorial": sub["territorial"],
            "puntaje_contactabilidad": sub["contactabilidad"], "puntaje_total": total,
            "prioridad": prioridad, "recomendacion": recomendacion, "motivo": motivo,
        })
    return obj
