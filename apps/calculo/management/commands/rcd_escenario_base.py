"""
python manage.py rcd_escenario_base

Siembra el catálogo mínimo, ejecuta el motor RCD y PERSISTE el escenario base 2024,
reproduciendo las cifras del informe. Idempotente (re-ejecutable).
"""
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction

from apps.calculo import motor_rcd as M
from apps.calculo.perfiles import construccion as P
from apps.core.models import Rubro, Peligrosidad, TipoResiduo, ClasificacionResiduo, Campana
from apps.territorio.models import Region, Comuna
from apps.catalogo.models import FuenteDatos, Factor, IndiceRegional
from apps.calculo.models import Escenario, ResultadoCalculo, Proyeccion
from apps.generacion.models import GeneracionResiduo


def D(x):
    return Decimal(str(round(x, 2)))


class Command(BaseCommand):
    help = "Siembra catálogo RCD, ejecuta el motor y persiste el escenario base 2024."

    @transaction.atomic
    def handle(self, *args, **opts):
        w = self.stdout.write

        # --- 1. Catálogo territorial ---
        region, _ = Region.objects.get_or_create(codigo="XI", defaults={"nombre": "Aysén"})
        for c in P.COMUNAS_AYSEN:
            Comuna.objects.get_or_create(nombre=c, region=region)

        # --- 2. Catálogo de residuos ---
        npel, _ = Peligrosidad.objects.get_or_create(codigo="NPEL", defaults={"nombre": "No Peligroso"})
        Peligrosidad.objects.get_or_create(codigo="PEL", defaults={"nombre": "Peligroso"})
        rcd, _ = TipoResiduo.objects.get_or_create(codigo="RCD", defaults={"nombre": "Residuos de Construcción y Demolición", "peligrosidad": npel})
        clasif, _ = ClasificacionResiduo.objects.get_or_create(
            codigo="RCD_INERTE", defaults={"nombre": "RCD inerte (tierra, piedras, hormigón)", "tipo_residuo": rcd, "peligrosidad": npel, "ler_codigo": "17 05 04"})

        # --- 3. Campaña y rubro ---
        campana, _ = Campana.objects.get_or_create(tipo="VERANO", anio=2024, defaults={"nombre": "Verano 2024", "etapa": 4})
        construc, _ = Rubro.objects.get_or_create(codigo="CONSTRUC", defaults={"nombre": "Construcción", "ciiu": "F", "actividad_tdr": "A9"})

        # --- 4. Fuentes de datos ---
        f_ine, _ = FuenteDatos.objects.get_or_create(codigo="INE-PERMISOS-2024", defaults={"titulo": "Permisos de edificación", "institucion": "INE", "rol": "variables", "periodo": "2024", "transversal": False})
        f_mop, _ = FuenteDatos.objects.get_or_create(codigo="MOP-DGOP-2024", defaults={"titulo": "Plan de gestión RCD MOP (ORD 331)", "institucion": "MOP-DGOP", "rol": "declarado", "periodo": "2024"})
        FuenteDatos.objects.get_or_create(codigo="SINADER-2024", defaults={"titulo": "SINADER", "institucion": "MMA", "rol": "declarado", "transversal": True})
        FuenteDatos.objects.get_or_create(codigo="SIDREP-2024", defaults={"titulo": "SIDREP", "institucion": "MINSAL", "rol": "declarado", "transversal": True})

        # --- 5. Factores versionados ---
        factores_ref = {
            "residencial": P.FACTORES["residencial"], "no_residencial": P.FACTORES["no_residencial"],
            "ampliaciones": P.FACTORES["ampliaciones"], "obras_publica": P.FACTORES["obras_publicas"],
        }
        for seg, fc in factores_ref.items():
            Factor.objects.update_or_create(
                rubro=construc, segmento=seg, metrica=fc["unidad"], vigencia_anio=2024, version="v1",
                defaults={"valor_central": D(fc["valor"]),
                          "valor_min": D(fc["min"]) if "min" in fc else None,
                          "valor_max": D(fc["max"]) if "max" in fc else None,
                          "fuente": "Informe RCD Aysén Etapa 4"})

        IndiceRegional.objects.update_or_create(
            codigo="INACOR_PROXY", defaults={"descripcion": "INACOR-proxy Aysén",
            "componentes": P.INACOR["pesos"], "parametros": {k: v for k, v in P.INACOR.items() if k != "pesos"}})

        # --- 6. Escenario base (recrear) ---
        Escenario.objects.filter(nombre="Base informe 2024", rubro=construc, campana=campana).delete()
        esc = Escenario.objects.create(
            nombre="Base informe 2024", rubro=construc, campana=campana,
            descripcion="Reproduce el informe de caracterización RCD (Etapa 4).",
            usuario="seed", parametros={"factores": {k: v["valor"] for k, v in P.FACTORES.items()},
                                        "densidad_ton_m3": P.DENSIDAD_RCD_TON_M3, "inacor": P.INACOR})

        # --- 7. Generación (motor + persistencia) ---
        lb = P.LINEA_BASE_2024
        hechos = [
            ("ESTIMADA",  "REC", lb["edificacion_residencial"],     f_ine, "edif. residencial"),
            ("ESTIMADA",  "REC", lb["edificacion_no_residencial"],  f_ine, "edif. no residencial"),
            ("ESTIMADA",  "DF",  P.ESTIMACION_INTEGRADA_2024["obras_publicas_mop"], f_mop, "obras públicas (estimado)"),
            ("DECLARADA", "DF",  P.MOP_DECLARADO,                    f_mop, "obras públicas (declarado MOP)"),
        ]
        for metodo, destino, cant, fuente, nota in hechos:
            GeneracionResiduo.objects.create(
                rubro=construc, tipo_residuo=rcd, peligrosidad=npel, clasificacion=clasif,
                campana=campana, nivel_territorial="REGIONAL", metodo=metodo, destino=destino,
                cantidad=D(cant), unidad="TON", fuente_datos=fuente, escenario=esc,
                version_doc="capitulo_4", trazabilidad={"nota": nota})

        # --- 8. Resultados consolidados ---
        linea_base = M.linea_base_mixta(lb["edificacion_residencial"], lb["edificacion_no_residencial"], lb["obras_publicas_mop"])
        integrada = P.ESTIMACION_INTEGRADA_2024["edificacion_total"] + P.ESTIMACION_INTEGRADA_2024["obras_publicas_mop"]
        br = M.brecha(P.MOP_PORTAFOLIO_ESTIMADO, P.MOP_DECLARADO)
        for modulo, clave, valor in [
            ("linea_base", "total", linea_base),
            ("estimacion", "integrada", integrada),
            ("edificacion", "total", P.ESTIMACION_INTEGRADA_2024["edificacion_total"]),
            ("obras_publicas", "estimado", P.MOP_PORTAFOLIO_ESTIMADO),
            ("obras_publicas", "declarado", P.MOP_DECLARADO),
            ("brecha", "mop_ton", br["brecha_ton"]),
        ]:
            ResultadoCalculo.objects.create(escenario=esc, modulo=modulo, clave=clave, valor=D(valor))

        # --- 9. Proyección 2024-2044 ---
        for anio, valor in M.trayectoria(linea_base, P.INACOR, paso=5):
            Proyeccion.objects.create(escenario=esc, anio=anio, valor_ton=D(valor),
                                      indice_valor=D(M.inacor_proxy(anio, P.INACOR)))

        # --- Resumen ---
        w(self.style.SUCCESS("\n✓ Escenario base 2024 persistido"))
        w(f"  Comunas: {Comuna.objects.count()} · Factores: {Factor.objects.filter(rubro=construc).count()}")
        w(f"  GeneracionResiduo: {esc.generacion.count()} hechos")
        w(f"  ResultadoCalculo: {esc.resultados.count()}  ·  Proyeccion: {esc.proyecciones.count()} años")
        w(self.style.HTTP_INFO("\n  Resultados clave:"))
        w(f"    Línea base 2024     = {linea_base:>12,.0f} ton  (informe 175.915)")
        w(f"    Estimación integrada= {integrada:>12,.0f} ton  (informe 205.310)")
        w(f"    Brecha MOP          = {br['brecha_ton']:>12,.0f} ton ({br['brecha_pct']:.1f}%)  (informe 27.400 / 18%)")
        p2044 = esc.proyecciones.get(anio=2044).valor_ton
        w(f"    Proyección 2044     = {p2044:>12,.0f} ton  (informe 409.576)")
