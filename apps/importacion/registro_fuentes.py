"""
Registro declarativo de fuentes RCD (resultado del estudio de bbdd/CONSTRUCCION).

Cada entrada describe: dónde está el archivo, cómo leerlo, qué filtro aplica,
qué rol cumple, a qué ecuación/modelo alimenta y cómo se evita el doble conteo.
El analizador (analizar_fuente) usa esto para clasificar archivos nuevos.

ROLES        : variables | declarado | medido | parametro | serie | cartera | validacion | contexto
ECUACIONES   : estimacion_edificacion | estimacion_obras_publicas | declaracion |
               factor_bottomup | proyeccion | demanda | (none)
"""

# Llave de cruce transversal de las fuentes MOP (evita doble conteo)
LLAVE_MOP = "codigo_bip"

FUENTES_RCD = {
    # ---------------- EDIFICACIÓN (VP = superficie m²) ----------------
    "INE_PERMISOS_NUEVAS": {
        "titulo": "Permisos edificación — obras nuevas (INE)",
        "carpeta": "permisos_edificacion_ine",
        "patron": "*obras-nuevas*.xlsx",
        "tipo": "multi_tabla", "header": "auto",   # fila-título INE, encabezado desplazado
        "filtro": {"region": "Aysén (preincluido)"},
        "rol": "variables", "ecuacion": "estimacion_edificacion",
        "columnas_clave": {"superficie_m2": "por destino: vivienda/ICEF/servicios", "anio": "año", "destino": "destino"},
        "alimenta": "VariablesProduccion.datos.superficie_m2 (residencial/no_residencial)",
        "factor": ["residencial 0.274", "no_residencial 0.260"],
        "dedup": None,
        "notas": "Insumo PRIMARIO de edificación. NO sumar con Anuario MINVU.",
    },
    "INE_PERMISOS_AMPLIACIONES": {
        "titulo": "Permisos edificación — ampliaciones (INE)",
        "carpeta": "permisos_edificacion_ine",
        "patron": "*ampliaciones*.xlsx",
        "tipo": "multi_tabla", "header": "auto",
        "filtro": {"region": "Aysén (preincluido)"},
        "rol": "variables", "ecuacion": "estimacion_edificacion",
        "columnas_clave": {"superficie_m2": "por destino", "anio": "año"},
        "alimenta": "VariablesProduccion.datos.superficie_ampliacion_m2",
        "factor": ["ampliaciones 0.17"],
        "dedup": None,
        "notas": "Factor menor (0.17 m³/m²). Se suma a obras nuevas dentro de edificación.",
    },
    "CENSO_MATERIALIDAD": {
        "titulo": "Censo 2024 — materialidad por manzana",
        "carpeta": "censo_materialidad",
        "patron": "*_manzana_entidad_CPV24.xlsx",
        "tipo": "tabular", "header": 0,
        "filtro": {"region": "XI (preincluido por archivo)"},
        "rol": "parametro", "ecuacion": "factor_bottomup",
        "columnas_clave": {"COMUNA": "comuna", "n_mat_paredes_*": "muros", "n_mat_techo_*": "techo", "n_mat_piso_*": "piso"},
        "alimenta": "Distribución de tipologías T1–T5 → pesos del factor regional (0.274)",
        "dedup": {"key": ["COMUNA"], "regla": "consolidar los 10 archivos (1 por comuna)"},
        "notas": "Vivienda promedio: tabique forrado 84.6% → T1 liviana madera predominante.",
    },
    "ANUARIO_MINVU": {
        "titulo": "Anuario MINVU 2024 (edificación aprobada)",
        "carpeta": ".", "patron": "Anuario MINVU*.xlsx",
        "tipo": "multi_tabla", "header": "auto",
        "filtro": {"region": "filtrar Aysén"},
        "rol": "validacion", "ecuacion": "(none)",
        "columnas_clave": {}, "alimenta": "Validación de superficie INE (NO se suma)",
        "dedup": None,
        "notas": "115 hojas (cuadros). Secundaria. Riesgo de doble conteo si se suma con INE.",
    },

    # ---------------- OBRAS PÚBLICAS (4 fuentes MOP, cruce por Cód BIP) ----------------
    "MOP_LICITACIONES": {
        "titulo": "Mercado Público — Licitaciones O1 adjudicadas",
        "carpeta": "Mercado Público", "patron": "Licitaciones_O1*.xlsx",
        "tipo": "tabular_multihoja", "header": 0,   # 1 hoja por año
        "filtro": {"region": "Aysén (preincluido)", "tipo": "O1 adjudicada"},
        "rol": "variables", "ecuacion": "estimacion_obras_publicas",
        "columnas_clave": {"monto_mm": "Monto estimado adjudicado", "comuna": "Comuna Unidad",
                           "tipologia": "Tipología (inferida)", "duracion": "Tiempo/UnidadTiempo duracion contrato",
                           "codigo": "Codigo"},
        "alimenta": "estimación OP = Σ(monto anualizado × 3.03 ton/$MM) + calibración del factor",
        "factor": ["obras_publicas 3.03 ton/$MM"],
        "dedup": {"key": ["codigo"], "cruce": LLAVE_MOP},
        "notas": "~435 contratos O1 (13 tipologías). Anualizar montos (2.5/1.5 años).",
    },
    "MOP_PLAN_RCD": {
        "titulo": "Plan de gestión RCD MOP (ORD DGOP 331)",
        "carpeta": "plan_rcd_mop_ord331", "patron": "ORD*331*.xlsx",
        "tipo": "tabular", "header": 0, "hoja": "Consolidado EST",
        "filtro": {"region": "Aysén (preincluido)"},
        "rol": "declarado", "ecuacion": "declaracion",
        "columnas_clave": {"anio": "Año", "comuna": "Comuna", "residuo": "Residuo", "ler": "Código*",
                           "peso_t": "Peso (t)", "vol_m3": "Vol, (m3)", "gestion": "Gestión", "tipologia": "Tipología de proyecto"},
        "alimenta": "GeneracionResiduo metodo=DECLARADA (130.779 t) + destino(Gestión) + calibra factor",
        "dedup": {"key": ["Denominación Proyecto", "Residuo", "Mes"], "cruce": LLAVE_MOP},
        "notas": "99.1% camino pavimentado (Vialidad). Cruza con licitaciones por proyecto/BIP.",
    },
    "MOP_PROYECTOS": {
        "titulo": "Cartera de proyectos MOP (BIP)",
        "carpeta": "Proyectos MOP", "patron": "Listado proyectos MOP.xlsx",   # .xls está corrupto (HTML)
        "tipo": "tabular", "header": 0,
        "filtro": {"region": "Aysén"},
        "rol": "cartera", "ecuacion": "estimacion_obras_publicas",
        "columnas_clave": {"codigo_bip": "Código_BIP", "etapa": "Etapa_Vigente", "comuna": "Comuna", "servicio": "Servicio"},
        "alimenta": "Portafolio activo 2024 (→ 154.908 t) + proyección de cartera futura",
        "dedup": {"key": ["Código_BIP"], "cruce": LLAVE_MOP},
        "notas": "El .xls hermano está corrupto (es HTML); usar el .xlsx.",
    },
    "MOP_EJECUCION": {
        "titulo": "Ejecución presupuestaria MOP por proyecto",
        "carpeta": "Ejecución presupuestaria MOP", "patron": "*resupuestaria*.xlsx",
        "tipo": "tabular", "header": "auto",   # 2018/2019/2000-2009 con header desplazado
        "filtro": {"region": "filtrar Aysén"},
        "rol": "serie", "ecuacion": "proyeccion",
        "columnas_clave": {"region": "Región", "codigo_bip": "Cód BIP", "monto_ejecutado": "Monto ejecutado (M$)", "anio": "año (del archivo)"},
        "alimenta": "Serie de inversión MOP → componente X2 del INACOR-proxy (peso 0.50)",
        "dedup": {"key": ["anio", "codigo_bip"], "cruce": LLAVE_MOP},
        "notas": "11 archivos 2000-2019. Deflactar a pesos 2018. National → filtrar Región Aysén.",
    },

    # ---------------- PROYECCIÓN / CONTEXTO ----------------
    "INACOR_OFICIAL": {
        "titulo": "INACOR oficial CChC (índice mensual)",
        "carpeta": "series_inacor", "patron": "*INACOR*.xlsx",
        "tipo": "multi_tabla", "header": "auto",   # hojas Niveles / Tasas
        "filtro": {}, "rol": "validacion", "ecuacion": "(none)",
        "columnas_clave": {}, "alimenta": "Contraste del INACOR-proxy propio (no es insumo directo)",
        "dedup": None, "notas": "El INACOR-proxy se construye internamente (permisos+MOP+ocupados).",
    },
    "DEFICIT_HABITACIONAL": {
        "titulo": "Déficit habitacional (Censos 2002/2017/2024)",
        "carpeta": "censo_materialidad", "patron": "DDDeficit*.xlsx",
        "tipo": "multi_tabla", "header": "auto",
        "filtro": {"region": "Aysén/comunas"}, "rol": "parametro", "ecuacion": "demanda",
        "columnas_clave": {}, "alimenta": "Demanda futura de vivienda → escenario de proyección",
        "dedup": None, "notas": "Componente de proyección por crecimiento del parque (Etapa 5).",
    },
    "INSTRUMENTOS_PLANIF": {
        "titulo": "Instrumentos de planificación territorial",
        "carpeta": ".", "patron": "instrumentos.csv",
        "tipo": "csv", "header": 0, "encoding": "utf-8-sig", "delim": ";",
        "filtro": {}, "rol": "contexto", "ecuacion": "(none)",
        "columnas_clave": {}, "alimenta": "Contexto territorial (no alimenta cálculo de generación)",
        "dedup": None, "notas": "PRC/PRI por comuna. Referencial.",
    },
}


def buscar_por_nombre(nombre_archivo):
    """Heurística: dado un nombre de archivo, propone la(s) fuente(s) que calza(n)."""
    import fnmatch
    nombre = nombre_archivo.lower()
    return [codigo for codigo, f in FUENTES_RCD.items()
            if fnmatch.fnmatch(nombre, f["patron"].lower())]
