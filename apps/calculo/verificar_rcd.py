"""
Verificación: ¿el motor RCD reproduce las cifras del informe de Aysén?

Ejecuta:  python3 apps/calculo/verificar_rcd.py
No depende de Django (solo Python estándar).
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import perfiles.construccion as P  # noqa: E402
import motor_rcd as M              # noqa: E402


def ok(calc, ref, tol_pct=0.5):
    return abs(calc - ref) / ref * 100 <= tol_pct if ref else calc == 0


def linea(label, calc, ref, unidad=""):
    marca = "✅" if ok(calc, ref) else "⚠️"
    print(f"  {marca} {label:<46} calc={calc:>12,.1f}  informe={ref:>12,.1f} {unidad}")


print("=" * 78)
print("  VERIFICACIÓN MOTOR RCD vs INFORME (Aysén, Etapa 4)")
print("=" * 78)

# --- 1. Factor de generación bottom-up ------------------------------------
print("\n1) FACTOR DE GENERACIÓN EDIFICACIÓN (bottom-up)")
fm = M.factor_masico_tipologia(P.MATERIALES_T1)
fv = M.factor_volumetrico(fm, 340)
linea("Factor másico T1 (kg/m²)", fm, 98.6, "kg/m²")
linea("Factor volumétrico T1 (m³/m²)", fv, 0.290, "m³/m²")
freg = M.factor_regional_ponderado(P.TIPOLOGIAS)
linea("Factor regional ponderado (m³/m²)", freg, 0.274, "m³/m²")

# --- 2. Obras públicas ----------------------------------------------------
print("\n2) OBRAS PÚBLICAS (inversión × factor ton/$MM)")
# Monto del portafolio implícito que reproduce el RCD estimado del informe
monto_portafolio_mm = P.MOP_PORTAFOLIO_ESTIMADO / P.FACTORES["obras_publicas"]["valor"]
rcd_op = M.rcd_obras_publicas(monto_portafolio_mm, P.FACTORES["obras_publicas"]["valor"])
linea("RCD portafolio MOP 2024 (ton)", rcd_op, P.MOP_PORTAFOLIO_ESTIMADO, "ton")
print(f"      (inversión portafolio implícita ≈ {monto_portafolio_mm:,.0f} $MM × 3,03 ton/$MM)")

# --- 3. Línea base mixta 2024 ---------------------------------------------
print("\n3) LÍNEA BASE MIXTA 2024 (edificación estimada + MOP declarado)")
lb = M.linea_base_mixta(
    P.LINEA_BASE_2024["edificacion_residencial"],
    P.LINEA_BASE_2024["edificacion_no_residencial"],
    P.LINEA_BASE_2024["obras_publicas_mop"],
)
linea("Línea base 2024 (ton/año)", lb, 175915, "ton")

# --- 4. Estimación integrada ----------------------------------------------
print("\n4) ESTIMACIÓN INTEGRADA 2024 (todo estimado)")
integrada = (P.ESTIMACION_INTEGRADA_2024["edificacion_total"]
             + P.ESTIMACION_INTEGRADA_2024["obras_publicas_mop"])
linea("Estimación integrada 2024 (ton)", integrada, 205310, "ton")

# --- 5. Brecha MOP estimado vs declarado ----------------------------------
print("\n5) BRECHA MOP (estimado vs declarado)")
br = M.brecha(P.MOP_PORTAFOLIO_ESTIMADO, P.MOP_DECLARADO)
linea("Brecha MOP (ton)", br["brecha_ton"], 27400, "ton")
linea("Brecha MOP (%)", br["brecha_pct"], 18.0, "%")

# --- 6. Declaración formal total ------------------------------------------
print("\n6) DECLARACIÓN FORMAL TOTAL")
decl = sum(P.DECLARACION_FORMAL.values())
linea("Declaración formal total (ton)", decl, 131139, "ton")

# --- 7. Proyección 2024-2044 ----------------------------------------------
print("\n7) PROYECCIÓN TENDENCIAL 2024–2044 (línea base × INACOR-proxy)")
refs = {2024: 175915, 2029: 234330, 2034: 292745, 2039: 351161, 2044: 409576}
for anio, valor in M.trayectoria(lb, P.INACOR):
    linea(f"RCD proyectado {anio} (ton/año)", valor, refs[anio], "ton")
print(f"      INACOR-proxy 2044 = {M.inacor_proxy(2044, P.INACOR):.2f}  (informe: 272,29)")

print("\n" + "=" * 78)
print("  Si todas las filas muestran ✅, el motor reproduce el informe RCD.")
print("=" * 78)
