"""
Perfil de cálculo RCD — Construcción (región de Aysén).

Parámetros del informe "Caracterización RCD, campaña verano, Aysén" (Etapa 4).
Son DATOS (no ecuaciones): el motor genérico (motor_rcd.py) los consume.
Toda cifra está referenciada a su sección/tabla del informe.
"""

# ---------------------------------------------------------------------------
# 1. FACTOR DE GENERACIÓN EDIFICACIÓN — enfoque bottom-up (Tabla 12 y 13)
# ---------------------------------------------------------------------------
# Por material: intensidad de insumo (kg/m²) y tasa de descarte (%) → fᵢ (kg/m²)
# Corresponde a la tipología T1 (liviana en madera), predominante en Aysén.
MATERIALES_T1 = [
    # (material,               intensidad_kg_m2, tasa_descarte)
    ("Hormigón/mortero",        200,  0.03),
    ("Madera",                   40,  0.15),
    ("Metal",                    10,  0.03),
    ("Cerámica/ladrillo",        22,  0.10),
    ("Yeso/volcanita",           15,  0.12),
    ("Fibrocemento/OSB",         10,  0.10),
    ("Vidrio/carpintería",        8,  0.08),
    ("PVC e instalaciones",       5,  0.05),
    ("Aislación",                 3,  0.10),
    ("Pinturas",                  2,  0.05),
    ("Suelo excavado",           80,  1.00),
]

# Tipologías constructivas (Tabla 13): factor volumétrico (m³/m²),
# densidad suelta (kg/m³) y peso censal en el parque habitacional de Aysén.
TIPOLOGIAS = [
    # (codigo, nombre,             f_masico_kg_m2, densidad_kg_m3, factor_m3_m2, peso_censal)
    ("T1", "Liviana madera",        98.6,  340,  0.290, 0.846),
    ("T2", "Albañilería",          177.8, 1240,  0.143, 0.059),
    ("T3", "Hormigón armado",      247.2, 1240,  0.199, 0.035),
    ("T4", "Tabique sin forro",     78.7,  340,  0.231, 0.049),
    ("T5", "Artesanal",             59.0,  320,  0.184, 0.011),
]

# ---------------------------------------------------------------------------
# 2. FACTORES DE GENERACIÓN (secciones 3.4.1.2 y 3.4.1.3)
# ---------------------------------------------------------------------------
FACTORES = {
    # edificación, en m³/m² de superficie autorizada
    "residencial":      {"valor": 0.274, "min": 0.206, "max": 0.343, "unidad": "m3/m2"},  # regional ponderado
    "no_residencial":   {"valor": 0.260, "min": 0.195, "max": 0.325, "unidad": "m3/m2"},  # ICEF y servicios
    "ampliaciones":     {"valor": 0.170, "min": 0.128, "max": 0.213, "unidad": "m3/m2"},
    "factor_nacional":  {"valor": 0.260, "unidad": "m3/m2"},   # escenario comparativo
    "factor_censo_T1":  {"valor": 0.290, "unidad": "m3/m2"},   # tipología dominante
    # obras públicas, en ton por millón de pesos invertido
    "obras_publicas":   {"valor": 3.03,  "min": 2.27, "max": 3.79, "unidad": "ton/$MM"},  # PUBLICADO en el informe (ver CALIBRACION_VIALIDAD)
}

# --- CALIBRACIÓN DEL FACTOR DE OBRAS PÚBLICAS (Tabla 14 del informe) ---
# Proyectos viales con monto adjudicado ($MM) y RCD declarado (ton).
# El factor = media ponderada por monto = Σ RCD / Σ monto. AUDITABLE.
# ✅ Reconciliado: con monto DEDUPLICADO por contrato (un contrato con varios flujos
#    de RCD cuenta su monto una sola vez) da 2,95 ≈ 3,03 publicado.
#    Sin dedup da 1,56 (duplica montos). Ver motor_rcd.factor_vialidad_calibrado(dedup_codigo=True).
CALIBRACION_VIALIDAD = [
    # (proyecto, codigo_licitacion, monto_mm, rcd_ton)
    ("X-608 Lago Atravesado (principal)",        "5048-13-O123", 21311.9, 49644.2),
    ("X-608 Lago Atravesado (complementario)",   "5048-13-O123", 21311.9, 28500.2),
    ("Caminos Varios Coyhaique X-618",           "5283-2-O123",   5998.5, 16200.3),
    ("Cons. Global Mixto C. Norte Mañihuales",   "5283-15-O122", 10983.8, 12068.9),
    ("Global Mixto C. Norte Cuenca Mañihuales",  "5283-15-O122", 10983.8,  4640.4),
    ("Cons. Red Vial X-667 El Salto-L. Castor",  "5283-8-O124",    697.7,  4500.3),
    ("Pavimento X-618 Coyhaique-El Claro",       "5283-2-O123",   5998.5,  3161.6),
    ("Camino Básico X-687 El Blanco-Cerro Galera","5283-20-O123",   482.9,  2916.3),
    ("Term. Cons. Red Vial 240/242/X-548",       "5283-7-O123",   1572.6,  1972.9),
    ("Camino Básico X-423 P. Los Corrales-El Gato","5283-23-O123",  522.7,  2151.7),
    ("Otros (X-608 menores + Cuenca Ibáñez)",    "5048-67-O123",  1082.4,   137.3),
]
FACTOR_VIALIDAD_PUBLICADO = 3.03   # informe (central); 3.67 mediana/alta; 2.27/3.79 sensibilidad ±25%

# --- DOS densidades distintas (clave para unificar la metodología) ---
# (a) Densidad SUELTA usada SOLO para derivar el factor volumétrico bottom-up:
#     f_volumétrico = f_másico(kg/m²) / 340  →  0,290 m³/m² (T1).  Ver TIPOLOGIAS.
DENSIDAD_BOTTOMUP_KG_M3 = 340
# (b) Densidad APARENTE para convertir el RCD estimado (m³) → ton en la línea base
#     regional. El consolidado del informe usa ≈1,6 t/m³ (RCD compactado/mineral).
#     Verificado: superficie INE × 0,274 × 1,6 reproduce la edificación del informe.
DENSIDAD_RCD_TON_M3 = 1.6

# Ajuste regional aplicado a obras públicas MOP (sobrecostos logísticos)
AJUSTE_REGIONAL_ALFA = 0.5

# Anualización de contratos MOP (sección 3.4.1.3)
DURACION_CONTRATO_MAYOR_ANIOS = 2.5   # > $5.000 MM
DURACION_CONTRATO_MENOR_ANIOS = 1.5

# ---------------------------------------------------------------------------
# 3. LÍNEA BASE MIXTA 2024 (Tabla 29) — componentes oficiales del informe
# ---------------------------------------------------------------------------
# La línea base mezcla edificación ESTIMADA + obras públicas DECLARADAS.
LINEA_BASE_2024 = {
    "edificacion_residencial":     39429,    # ton (estimada)
    "edificacion_no_residencial":   8974,    # ton (estimada: ICEF 4480 + servicios 4494)
    "obras_publicas_mop":         127512,    # ton (MOP DECLARADO comparable)
    # total = 175.915 ton/año
}

# Estimación integrada 2024 (sección 4.3.1.4) — todo estimado
ESTIMACION_INTEGRADA_2024 = {
    "edificacion_total":           48402,    # ton (39.429 + 8.974)
    "obras_publicas_mop":         156908,    # ton (estimado en la integración)
    # total = 205.310 ton/año
}

# Obras públicas: portafolio estimado vs declarado (Tabla 25)
MOP_PORTAFOLIO_ESTIMADO = 154908   # ton
MOP_DECLARADO           = 127512   # ton  (ORD DGOP N°331, comparable)
# brecha = 27.400 ton (18%)

# Declaración formal total (sección 4.3.1.4)
DECLARACION_FORMAL = {
    "mop_dgop": 130779.5,   # ton
    "sinader":     344.6,   # ton (no peligrosos edificación)
    "sidrep":       15.37,  # ton (peligrosos)
    # total = 131.139 ton
}

# ---------------------------------------------------------------------------
# 4. PROYECCIÓN — INACOR-proxy (sección 4.4.3)
# ---------------------------------------------------------------------------
INACOR = {
    "anio_base_indice": 2019,        # base 2019 = 100
    "anio_base_proyeccion": 2024,
    "valor_2024": 116.95,            # nivel del índice en el año base de proyección
    "pendiente_anual": 7.767,        # puntos/año (regresión OLS 2019-2025)
    "horizonte": 2044,
    # pesos del índice compuesto (Tabla 16)
    "pesos": {"superficie_ine": 0.25, "ejecucion_mop": 0.50, "ocupados": 0.25},
}

# Comunas de la región (10) — para distribución territorial
COMUNAS_AYSEN = [
    "Coyhaique", "Aysén", "Cisnes", "Cochrane", "Chile Chico",
    "Río Ibáñez", "Tortel", "O'Higgins", "Guaitecas", "Lago Verde",
]

# ===========================================================================
# 5. CATÁLOGO CONSOLIDADO DE PARÁMETROS — "carpeta de datos informe preliminar"
#    Fuente: catalogo_parametros_calculo_RCD_Aysen.(md/xlsx), Tablas_RCD_Aysen_
#    Consolidado.xlsx, Tabla_Materiales_RCD_Aysen_2024.xlsx,
#    Sensibilidad_RCD_Aysen_2024.xlsx, timeline_proyectos_MOP_aysen.xlsx.
#    Son DATOS adicionales; NO alteran la cadena verificada (48.402 / 175.915 /
#    409.576). Documentan rangos, composición, sensibilidad y cartera futura.
# ===========================================================================

# --- 5.1 Factores de ampliación DESAGREGADOS (catálogo §2 y §6) -------------
# El informe consolidado separa ampliación residencial de no residencial.
# (El path Tabla_Materiales / línea base oficial usa el flat 0,17 → ver FACTORES;
#  estos son los del Consolidado "ADOPTADO", con su propia superficie.)
FACTORES_AMPLIACION = {
    "residencial":     {"valor": 0.135, "min": 0.058, "max": 0.198, "unidad": "m3/m2"},
    "no_residencial":  {"valor": 0.144, "min": 0.061, "max": 0.196, "unidad": "m3/m2"},  # ICEF + servicios
}

# --- 5.2 Tipologías del parque habitacional (Censo) y su FG (catálogo §4) ----
# participación en el parque + factor volumétrico aplicado por tipología.
TIPOLOGIAS_PARQUE = [
    # (codigo, nombre,                         participacion, fg_m3_m2)
    ("T1", "Tabique madera forrado (liviana)",      0.846, 0.274),
    ("T2", "Albañilería (ladrillo/bloque)",         0.098, 0.290),
    ("T3", "Hormigón armado / prefabricado",        0.031, 0.255),
    ("T4", "Adobe / tierra",                        0.012, 0.145),
    ("T5", "Metal / acero",                         0.007, 0.230),
    ("T6", "Otro material",                         0.004, 0.230),
    ("T7", "Mixto",                                 0.002, 0.260),
]

# --- 5.3 Superficie y resultado CONSOLIDADO 2024 (Tablas_RCD_Aysen / 4 y 5) --
# Difiere de la base INE/Tabla_Materiales por incluir 66.800 m² SERVIU (dic-2024)
# en vivienda nueva. RCD edificación consolidado = 49.388 t (escenario adoptado
# 49.781 t). La línea base oficial del informe (175.915) usa 48.402, no este.
CONSOLIDADO_2024 = {
    "superficie_m2": {
        "obras_nuevas": {"vivienda": 94530, "icef": 5014, "servicios": 9221, "otros": 367},  # incl. 66.800 SERVIU
        "ampliaciones": {"vivienda": 2845, "icef": 4070, "servicios": 1318, "otros": 80},
        "total": 117445,
    },
    "rcd_m3": 30868,           # Σ detallado 5_RCD_2024
    "rcd_ton_detallado": 49388,  # con densidad 1,6
    "rcd_ton_adoptado": 49781,   # escenario "Aysén BU central → ADOPTADO"
    "escenarios_ton": {          # 5_RCD_2024, sobre el m³ → ton 1,6
        "ds27_normativo":   53647,
        "bu_central":       49781,   # adoptado
        "bu_minimo_p10":    38712,
        "bu_maximo_p90":    69248,
    },
    "fg_otros": 0.26,
}

# --- 5.4 Composición de RCD por material (Tabla_Materiales_RCD_Aysen_2024) ---
# Habilita el módulo de composición. Ton = total_segmento × participación.
# Edificación total 48.402 t (base Tabla_Materiales).
COMPOSICION_EDIFICACION = [
    # (material,                        ler,                  pct,   ton,   clase)
    ("Madera",                          "17 02 01",           29.6, 14327, "no_inerte"),
    ("Hormigón y morteros",             "17 01 01/17 01 07",  20.1,  9729, "inerte"),
    ("Tierra y excavación",             "17 05 04",           16.4,  7938, "inerte"),
    ("Yeso / placas",                   "17 08 02",           11.3,  5469, "no_inerte"),
    ("Aislantes",                       "17 06 04",            5.4,  2614, "no_inerte"),
    ("Metales (acero/cobre)",           "17 04 05/17 04 01",   5.0,  2420, "no_inerte"),
    ("Plásticos",                       "17 02 03",            3.7,  1791, "no_inerte"),
    ("Otros (mixtos)",                  "17 09 04",            3.4,  1646, "no_inerte"),
    ("Mampostería / cerámicos",         "17 01 02/17 01 03",   2.0,   968, "inerte"),
    ("Vidrio",                          "17 02 02",            2.0,   968, "inerte"),
    ("Papel y cartón",                  "15 01 01",            1.0,   484, "no_inerte"),
]
# Obras viales MOP total 129.557 t (ORD DGOP N°331).
COMPOSICION_VIALIDAD = [
    ("Tierra y piedras",                       "17 05 04",            98.80, 127812, "inerte"),
    ("Mezclas hormigón/cerám. c/peligrosas",   "17 01 06",             0.47,    608, "inerte_peligroso"),
    ("Hormigón",                               "17 01 01",             0.33,    427, "inerte"),
    ("Residuos biodegradables (poda)",         "20 02 01",             0.27,    348, "no_inerte"),
    ("Madera (encofrados, señalética)",        "17 02 01",             0.06,     78, "no_inerte"),
    ("Metales",                                "17 04 05",             0.04,     52, "no_inerte"),
    ("Residuos peligrosos (aceites, filtros)", "13 07 01/15 02 02",    0.03,     39, "peligroso"),
    ("Otros / mixtos",                         "17 09 04",             0.03,    193, "no_inerte"),
]

# --- 5.5 Densidades NCh3562 (catálogo §3) — conversión m³↔ton por material ---
DENSIDADES_NCH3562_KG_M3 = {
    "hormigon": 2400, "mortero_cemento": 2000, "ladrillo": 1000, "ceramica": 1000,
    "madera_pino": 410, "tableros_madera": 850, "yeso_carton": 650, "fibrocemento": 920,
    "vidrio_plano": 2500, "acero": 7850, "fierro_construccion": 920, "pvc": 930,
    "arena_seca": 1700, "grava": 1550, "tierra_seca": 1500,
    "escombro_limpio": 1200, "escombro_mixto": 1000,  # NCh3562 D.2
    "poliestireno_expandido": 15, "lana_vidrio": 40,
}
ESPONJAMIENTO_MIN_PCT = 30  # NCh3562 D.1 — ajuste de volumen aparente

# --- 5.6 Cartera MOP futura (timeline_proyectos_MOP_aysen.xlsx) -------------
# Monto anual de contratos MOP × factor vialidad 3,03 → RCD bottom-up por año.
# Alternativa de proyección de obras públicas frente al índice INACOR.
MOP_TIMELINE_PROYECTOS = [
    # (anio, monto_mm, rcd_ton @3,03)
    (2026,  90220.31, 273368),
    (2027, 156282.11, 473535),
    (2028, 251696.88, 762642),
    (2029, 177109.02, 536640),
    (2030, 149838.94, 454012),
    (2031, 140758.42, 426498),
]

# --- 5.7 Análisis de sensibilidad (Sensibilidad_RCD_Aysen_2024.xlsx) --------
# OJO: esta hoja usa densidad 1,35 t/m³ y superficie 144.096 m² (≠ consolidado
# 1,6 / 117.445). Se conserva como ESCENARIO de sensibilidad, no como base.
SENSIBILIDAD = {
    "densidad_usada_t_m3": 1.35,
    "parametros": {
        # clave: (central, min, max, unidad)
        "P1_factor_vialidad":   (3.03,   2.30,   4.20,   "ton/$MM"),
        "P2_factor_edificacion":(0.274,  0.23,   0.32,   "m3/m2"),
        "P3_monto_portafolio":  (105881, 85000,  130000, "$MM"),
        "P4_superficie_edif":   (144096, 110000, 180000, "m2"),
    },
    # Análisis OAT: impacto (ton) de mover cada parámetro min↔max sobre base 154.908
    "oat_impacto_ton": {
        "P1_factor_vialidad":   80469,
        "P3_monto_portafolio":  54540,
        "P4_superficie_edif":   25893,
        "P2_factor_edificacion":17507,
    },
    # Escenarios combinados (RCD total ton)
    "combinados_total_ton": {
        "central":   128328,
        "todo_bajo":  78200,
        "todo_alto": 218400,
    },
}
