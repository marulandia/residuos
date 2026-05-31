"""
python manage.py actores_demo

Arma un catastro de actores de demostración (estructura de los mockups del módulo
"Actores RCD"), calcula la priorización y muestra KPIs + ranking. Idempotente.
Cuando lleguen las bases reales (SII/MOP/Mercado Público/SINADER), el importador
poblará estas mismas tablas.
"""
from datetime import date
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.core.models import Rubro
from apps.territorio.models import Region, Comuna
from apps.empresas.models import Empresa, ActorFuente, ActorContrato
from apps.empresas import priorizacion

UNIVERSO_AGREGADO_SII = 1220   # KPI del informe (estadística agregada, no nominal)

ACTORES = [
    # rut, razon, comuna, tipo, subrubro, potencial, contacto, fuentes[(f,vig)], contratos[(cod,tipo,monto,estado,pot)]
    ("76.123.456-7", "Constructora Patagonia SpA", "Coyhaique", "Contratista obras mayores",
     "Construcción de obras de ingeniería civil", "ALTO", "contacto@patagonia.cl",
     [("SII", True), ("Mercado Público", True), ("MOP", True), ("SINADER", True)],
     [("MOP-DV-2023-017", "Vialidad", 7620, "ejecucion", "ALTO"),
      ("MOP-DV-2022-041", "Puente", 4850, "ejecucion", "ALTO")]),
    ("77.234.567-8", "Consultora Andina Ltda.", "Aysén", "Consultor",
     "Obras de ingeniería", "MEDIO", "info@andina.cl",
     [("SII", True), ("MOP", True)],
     [("MOP-AIF-2023-009", "Asesoría", 2100, "terminado", "NINGUNO")]),
    ("61.987.654-K", "Serviu Región de Aysén", "Coyhaique", "Entidad MINVU",
     "Edificación pública", "ALTO", "serviu@minvu.cl",
     [("MINVU", True), ("Mercado Público", True)],
     [("MINVU-PP-2022-032", "Mejoramiento urbano", 2910, "terminado", "MEDIO")]),
    ("78.345.678-9", "Inversiones del Sur Ltda.", "Cochrane", "Contratista obras menores",
     "Terminaciones", "MEDIO", "",
     [("SII", True), ("Mercado Público", True)],
     [("MOP-CB-2023-088", "Camino básico", 520, "terminado", "ALTO")]),
    ("79.456.789-0", "Constructora Lago Verde EIRL", "Chile Chico", "Constructora",
     "Construcción de edificios", "ALTO", "",
     [("SINADER", True), ("Mercado Público", True)],
     [("MOP-EP-2024-012", "Edificación pública", 1800, "ejecucion", "MUY_ALTO")]),
]


class Command(BaseCommand):
    help = "Catastro de actores RCD de demostración + priorización."

    @transaction.atomic
    def handle(self, *a, **o):
        w = self.stdout.write
        region, _ = Region.objects.get_or_create(codigo="XI", defaults={"nombre": "Aysén"})
        rubro, _ = Rubro.objects.get_or_create(codigo="CONSTRUC", defaults={"nombre": "Construcción", "ciiu": "F"})

        ruts = [a[0] for a in ACTORES]
        Empresa.objects.filter(rut__in=ruts).delete()

        for rut, razon, comuna_n, tipo, sub, pot, contacto, fuentes, contratos in ACTORES:
            comuna, _ = Comuna.objects.get_or_create(nombre=comuna_n, region=region)
            emp = Empresa.objects.create(
                rut=rut, razon_social=razon, rubro=rubro, comuna=comuna, subrubro=sub,
                tipo_actor=tipo, potencial_rcd=pot, contacto=contacto,
                fuente_principal=fuentes[0][0],
                estado_actor="VIGENTE" if any(f == "MOP" and v for f, v in fuentes) else "ACTIVO",
                nivel_trazabilidad="ALTO" if len(fuentes) >= 3 else "MEDIO")
            for f, vig in fuentes:
                ActorFuente.objects.create(empresa=emp, fuente=f, vigente=vig,
                                           evidencia="CONTRATO" if f in ("MOP", "Mercado Público") else "NOMINAL")
            for cod, tobra, monto, estado, potc in contratos:
                ActorContrato.objects.create(empresa=emp, contrato_codigo=cod, tipo_obra=tobra,
                                             comuna=comuna, monto_mm=monto, estado=estado,
                                             potencial_rcd=potc, fecha_adjudicacion=date(2023, 1, 1))
            priorizacion.calcular(emp)

        # KPIs
        empresas = Empresa.objects.filter(rut__in=ruts)
        n = empresas.count()
        con_o1 = empresas.filter(fuentes__fuente="Mercado Público").distinct().count()
        mop_vig = empresas.filter(fuentes__fuente="MOP", fuentes__vigente=True).distinct().count()
        minvu = empresas.filter(fuentes__fuente="MINVU").distinct().count()
        sinader = empresas.filter(fuentes__fuente="SINADER").distinct().count()

        w(self.style.SUCCESS("\n✓ Catastro de actores (demo) creado"))
        w(self.style.HTTP_INFO("\n  KPIs (módulo Actores RCD):"))
        w(f"    Universo agregado SII: {UNIVERSO_AGREGADO_SII:,}   Actores nominales: {n}")
        w(f"    Proveedores O1: {con_o1}   MOP vigentes: {mop_vig}   MINVU: {minvu}   Declarantes SINADER: {sinader}")

        w(self.style.HTTP_INFO("\n  Ranking de actores priorizados:"))
        w(f"    {'#':<2} {'Actor':<32} {'Puntaje':>7} {'Prioridad':<11} Recom.")
        ranking = empresas.order_by("-priorizacion__puntaje_total")
        for i, e in enumerate(ranking, 1):
            p = e.priorizacion
            w(f"    {i:<2} {e.razon_social[:32]:<32} {p.puntaje_total:>7} {p.prioridad:<11} {p.recomendacion}")
