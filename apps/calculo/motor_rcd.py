"""
Motor de cálculo RCD (Construcción) — funciones puras, sin Django.

Replica la metodología del informe de caracterización RCD (Aysén, Etapa 4):
  1. Factor de generación edificación (bottom-up por tipología → regional ponderado)
  2. Estimación de RCD edificación  = superficie × factor × densidad
  3. Estimación de RCD obras públicas = inversión MOP × factor ton/$MM
  4. Línea base mixta 2024 (edificación estimada + MOP declarado)
  5. Brecha estimación vs declaración
  6. Proyección tendencial 2024–2044 (línea base × variación INACOR-proxy)

El mismo patrón (VP × FG → agregación → proyección) sirve para los demás rubros;
solo cambia el perfil de parámetros (ver perfiles/).
"""

from math import isclose


# ---------------------------------------------------------------------------
# 1. FACTOR DE GENERACIÓN (bottom-up)
# ---------------------------------------------------------------------------
def factor_masico_tipologia(materiales):
    """Σ (intensidad_kg_m2 × tasa_descarte) → factor másico fₘ en kg/m²."""
    return sum(intensidad * tasa for _nombre, intensidad, tasa in materiales)


def factor_volumetrico(factor_masico_kg_m2, densidad_kg_m3):
    """Convierte el factor másico (kg/m²) a volumétrico (m³/m²)."""
    return factor_masico_kg_m2 / densidad_kg_m3


def factor_regional_ponderado(tipologias):
    """Pondera el factor volumétrico de cada tipología por su peso censal → m³/m²."""
    return sum(factor_m3_m2 * peso for *_x, factor_m3_m2, peso in tipologias)


# ---------------------------------------------------------------------------
# 2. ESTIMACIÓN EDIFICACIÓN
# ---------------------------------------------------------------------------
def rcd_edificacion(superficie_m2, factor_m3_m2, densidad_ton_m3):
    """RCD (ton) = superficie (m²) × factor (m³/m²) × densidad (ton/m³)."""
    volumen_m3 = superficie_m2 * factor_m3_m2
    return volumen_m3 * densidad_ton_m3


# ---------------------------------------------------------------------------
# 3. ESTIMACIÓN OBRAS PÚBLICAS
# ---------------------------------------------------------------------------
def rcd_obras_publicas(inversion_mm, factor_ton_mm):
    """RCD (ton) = inversión anualizada ($MM) × factor (ton/$MM)."""
    return inversion_mm * factor_ton_mm


def anualizar_inversion(monto_total_mm, duracion_anios):
    return monto_total_mm / duracion_anios


# ---------------------------------------------------------------------------
# 4. LÍNEA BASE MIXTA
# ---------------------------------------------------------------------------
def linea_base_mixta(edif_residencial, edif_no_residencial, mop_declarado):
    """Línea base 2024 = edificación estimada + obras públicas DECLARADAS."""
    return edif_residencial + edif_no_residencial + mop_declarado


# ---------------------------------------------------------------------------
# 5. BRECHA ESTIMACIÓN vs DECLARACIÓN
# ---------------------------------------------------------------------------
def brecha(estimado, declarado):
    b = estimado - declarado
    return {
        "estimado": estimado,
        "declarado": declarado,
        "brecha_ton": b,
        "brecha_pct": (b / estimado * 100) if estimado else 0.0,
        "cobertura_pct": (declarado / estimado * 100) if estimado else 0.0,
    }


# ---------------------------------------------------------------------------
# 6. PROYECCIÓN INACOR-proxy
# ---------------------------------------------------------------------------
def inacor_proxy(anio, cfg):
    """Nivel del índice en un año (trayectoria lineal desde el año base)."""
    return cfg["valor_2024"] + cfg["pendiente_anual"] * (anio - cfg["anio_base_proyeccion"])


def proyectar(linea_base_ton, anio, cfg):
    """RCD_año = línea_base × (INACOR_año / INACOR_2024)."""
    base = inacor_proxy(cfg["anio_base_proyeccion"], cfg)
    return linea_base_ton * inacor_proxy(anio, cfg) / base


def trayectoria(linea_base_ton, cfg, paso=5):
    """Serie de proyección desde el año base hasta el horizonte."""
    a0 = cfg["anio_base_proyeccion"]
    return [(a, proyectar(linea_base_ton, a, cfg))
            for a in range(a0, cfg["horizonte"] + 1, paso)]


# ---------------------------------------------------------------------------
# 7. CALIBRACIÓN DEL FACTOR DE OBRAS PÚBLICAS (auditable)
# ---------------------------------------------------------------------------
def factor_vialidad_calibrado(proyectos, dedup_codigo=False):
    """Media ponderada por monto = Σ RCD / Σ monto (ton/$MM).

    proyectos: lista de (nombre, codigo_licitacion, monto_mm, rcd_ton).
    dedup_codigo=True cuenta cada código de licitación una sola vez en el monto
    (un mismo contrato puede aparecer con varios flujos de RCD).
    """
    if dedup_codigo:
        montos = {cod: m for _n, cod, m, _r in proyectos}
        suma_monto = sum(montos.values())
    else:
        suma_monto = sum(m for _n, _c, m, _r in proyectos)
    suma_rcd = sum(r for _n, _c, _m, r in proyectos)
    return (suma_rcd / suma_monto) if suma_monto else 0.0
