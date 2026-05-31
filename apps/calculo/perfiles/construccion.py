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
