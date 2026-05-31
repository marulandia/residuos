"""
python manage.py importar_actores

Construye el catastro nominal de actores RCD (Empresa, dedup por RUT) desde las
fuentes nominales reales disponibles en bbdd/CONSTRUCCION/actores RCD/:
  - Contactos Empresas RCD (MINVU Nómina / PDT Aysén)
  - Nómina de entidades habilitadas MINVU (filtra Aysén)
Agrega ActorFuente por fuente y recalcula la priorización.
Los listados MOP (Obras Mayores/Menores/Consultores) son conteos agregados → no nominales.
"""
import glob
import warnings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import Count

warnings.simplefilter("ignore")
from apps.core.models import Rubro
from apps.territorio.models import Region, Comuna
from apps.catalogo.models import FuenteDatos
from apps.empresas.models import Empresa, ActorFuente
from apps.empresas import priorizacion

BASE = "bbdd/CONSTRUCCION/actores RCD"
COMUNA_ALIAS = {"Puerto Aysén": "Aysén", "Pto Aysén": "Aysén"}
FUENTE_ALIAS = {"MINVU Nómina": "MINVU", "PDT Aysén Construcción": "PDT"}


def _comuna(region, nombre):
    n = str(nombre).strip().title()
    n = COMUNA_ALIAS.get(n, n)
    if not n or n.lower() == "nan":
        return None
    c, _ = Comuna.objects.get_or_create(nombre=n, region=region)
    return c


def _rut_ok(rut):
    return rut and str(rut).strip().lower() != "nan"


class Command(BaseCommand):
    help = "Importa el catastro nominal de actores RCD (Contactos + entidades MINVU)."

    @transaction.atomic
    def handle(self, *a, **o):
        import pandas as pd
        w = self.stdout.write
        region, _ = Region.objects.get_or_create(codigo="XI", defaults={"nombre": "Aysén"})
        rubro, _ = Rubro.objects.get_or_create(codigo="CONSTRUC", defaults={"nombre": "Construcción", "ciiu": "F"})

        # ---------- 1) Contactos Empresas RCD ----------
        n_cont = 0
        arch = glob.glob(f"{BASE}/Contactos Empresas RCD*.xlsx")
        if arch:
            FuenteDatos.objects.get_or_create(codigo="CONTACTOS-RCD-AYSEN", defaults={"titulo": "Contactos Empresas RCD", "institucion": "Bioaqua", "rol": "actores"})
            df = pd.read_excel(arch[0], sheet_name=0, header=1).dropna(how="all")
            for _, r in df.iterrows():
                rut = str(r.get("RUT", "")).strip()
                razon = str(r.get("Nombre Empresa / Organización", "")).strip()
                if not _rut_ok(rut) or not razon or razon.lower() == "nan":
                    continue
                correo = str(r.get("Correo Electrónico", "")).strip()
                tel = str(r.get("Teléfono", "")).strip()
                contacto = correo if correo and correo.lower() != "nan" else (tel if tel.lower() != "nan" else "")
                fuente = FUENTE_ALIAS.get(str(r.get("Fuente", "")).strip(), str(r.get("Fuente", "")).strip() or "Contactos")
                emp, _ = Empresa.objects.update_or_create(rut=rut, defaults={
                    "razon_social": razon, "rubro": rubro, "comuna": _comuna(region, r.get("Comuna", "")),
                    "tipo_actor": "Empresa construcción", "contacto": contacto,
                    "fuente_principal": fuente, "estado_actor": "ACTIVO", "nivel_trazabilidad": "BAJO"})
                ActorFuente.objects.update_or_create(empresa=emp, fuente=fuente, defaults={"vigente": True, "evidencia": "NOMINAL"})
                n_cont += 1

        # ---------- 2) Entidades habilitadas MINVU (Aysén) ----------
        n_minvu = 0
        arch = glob.glob(f"{BASE}/Nomina_entidades*.xlsx")
        if arch:
            FuenteDatos.objects.get_or_create(codigo="MINVU-ENTIDADES", defaults={"titulo": "Entidades habilitadas MINVU", "institucion": "MINVU", "rol": "actores"})
            df = pd.read_excel(arch[0], sheet_name="Datos", header=0).dropna(how="all")
            df = df[df["Región"].astype(str).str.lower().str.contains("ays|ais", na=False)]
            for _, r in df.iterrows():
                rut = str(r.get("RUT", "")).strip()
                razon = str(r.get("Nombre/Razón Social", "")).strip()
                if not _rut_ok(rut) or not razon or razon.lower() == "nan":
                    continue
                correo = str(r.get("Correo electrónico", "")).strip()
                cat = str(r.get("Categoría", "")).strip()
                emp, _ = Empresa.objects.update_or_create(rut=rut, defaults={
                    "razon_social": razon, "rubro": rubro, "comuna": _comuna(region, r.get("Comuna", "")),
                    "tipo_actor": "Entidad MINVU", "subrubro": f"Categoría {cat}".strip(),
                    "contacto": correo if correo.lower() != "nan" else "",
                    "fuente_principal": "MINVU", "estado_actor": "VIGENTE", "nivel_trazabilidad": "MEDIO"})
                ActorFuente.objects.update_or_create(empresa=emp, fuente="MINVU", defaults={"vigente": True, "evidencia": "NOMINAL", "identificador_fuente": cat})
                n_minvu += 1

        # ---------- priorización ----------
        for emp in Empresa.objects.all():
            priorizacion.calcular(emp)

        # ---------- resumen ----------
        w(self.style.SUCCESS(f"\n✓ Catastro actualizado — Contactos: {n_cont} · Entidades MINVU: {n_minvu}"))
        w(f"  Total actores en catastro: {Empresa.objects.count()}")
        w("\n  Por fuente:")
        for f in ActorFuente.objects.values("fuente").annotate(n=Count("empresa", distinct=True)).order_by("-n"):
            w(f"    {f['fuente']:<16} {f['n']}")
        w("\n  Por tipo de actor:")
        for t in Empresa.objects.exclude(tipo_actor="").values("tipo_actor").annotate(n=Count("id")).order_by("-n"):
            w(f"    {t['tipo_actor']:<24} {t['n']}")
