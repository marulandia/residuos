"""
python manage.py importar_campana

Campaña de verano 2026 (Tarea 2). Hoja 'BD': cada fila = un ingreso de vehículo
a un sitio de disposición, con kg por material. Las cabeceras traen, por columna
de material: fila1 = peligrosidad, fila2 = código LER, fila3 = nombre.

Datos reales (memoria no-forzar-datos-reales): se reportan los kg observados; si
difieren del informe (total ~153.885 kg) se marca, no se ajusta.
"""
import warnings
from decimal import Decimal

warnings.simplefilter("ignore")
import pandas as pd
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.core.models import Rubro, Campana
from apps.calculo.models import Escenario, ResultadoCalculo

ARCH = "bbdd/CONSTRUCCION/campana_verano/Tarea 2- Caracterización RCD y otros.xlsx"
META_COLS = 9  # columnas 0-8 = metadatos; 9+ = materiales


class Command(BaseCommand):
    help = "Ingesta campaña de verano 2026 (hoja BD) y calcula totales/composición."

    @transaction.atomic
    def handle(self, *a, **o):
        w = self.stdout.write
        try:
            bd = pd.read_excel(ARCH, sheet_name="BD", header=None)
        except Exception as e:
            raise CommandError(f"No se pudo leer {ARCH}: {e}")

        peligro = bd.iloc[1]
        ler = bd.iloc[2]
        nombres = bd.iloc[3]
        data = bd.iloc[4:].reset_index(drop=True)

        def idx(nombre):
            for j in range(META_COLS):
                if str(nombres[j]).strip().lower() == nombre.lower():
                    return j
            return None

        c_comuna = idx("Nombre de la comuna")
        c_sitio = idx("Nombre Sitio de Disposición")
        c_pesaje = idx("Pesaje de vehiculo (kg)")

        # columnas de material (9+) con nombre no vacío
        mats = []
        for j in range(META_COLS, bd.shape[1]):
            nom = str(nombres[j]).strip()
            if nom and nom.lower() != "nan":
                kg = pd.to_numeric(data[j], errors="coerce").fillna(0).sum()
                mats.append({"col": j, "nombre": nom, "ler": str(ler[j]).strip(),
                             "peligro": str(peligro[j]).strip(), "kg": float(kg)})

        total_mat = sum(m["kg"] for m in mats)
        pesaje = pd.to_numeric(data[c_pesaje], errors="coerce").fillna(0).sum() if c_pesaje is not None else 0
        n_ingresos = len(data.dropna(how="all"))

        # composición por peligrosidad
        por_pel = {}
        for m in mats:
            por_pel[m["peligro"]] = por_pel.get(m["peligro"], 0) + m["kg"]

        def busca(*claves_ler):
            return sum(m["kg"] for m in mats if any(m["ler"].replace(" ", "").startswith(k.replace(" ", "")) for k in claves_ler))

        def busca_nombre(*subs):
            return sum(m["kg"] for m in mats if any(s.lower() in m["nombre"].lower() for s in subs))

        tierra = busca("17 05 04") or busca_nombre("tierra", "piedras", "excava")
        hormigon_ladrillo = busca("17 01 01", "17 01 02", "17 01 07") or busca_nombre("hormigón", "ladrillo")
        ceramicos = busca("17 01 03") or busca_nombre("cerámic", "teja")
        voluminosos = busca("20 03 07") or busca_nombre("voluminos")

        # por comuna y por sitio (peso de vehículo)
        por_comuna, por_sitio = {}, {}
        if c_comuna is not None and c_pesaje is not None:
            tmp = data[[c_comuna, c_pesaje]].copy()
            tmp[c_pesaje] = pd.to_numeric(tmp[c_pesaje], errors="coerce").fillna(0)
            por_comuna = {str(k): float(v) for k, v in tmp.groupby(c_comuna)[c_pesaje].sum().items() if str(k) != "nan"}
        if c_sitio is not None and c_pesaje is not None:
            tmp = data[[c_sitio, c_pesaje]].copy()
            tmp[c_pesaje] = pd.to_numeric(tmp[c_pesaje], errors="coerce").fillna(0)
            por_sitio = {str(k): float(v) for k, v in tmp.groupby(c_sitio)[c_pesaje].sum().items() if str(k) != "nan"}

        construc, _ = Rubro.objects.get_or_create(codigo="CONSTRUC", defaults={"nombre": "Construcción", "ciiu": "F"})
        campana, _ = Campana.objects.get_or_create(tipo="VERANO", anio=2026, defaults={"nombre": "Verano 2026"})
        Escenario.objects.filter(nombre="Campaña verano 2026 (real)", rubro=construc).delete()
        esc = Escenario.objects.create(
            nombre="Campaña verano 2026 (real)", rubro=construc, campana=campana,
            descripcion="Campaña de verano 2026 (hoja BD): kg por material, peligrosidad, comuna y sitio.",
            usuario="importador",
            parametros={"por_peligrosidad_kg": {k: round(v, 1) for k, v in por_pel.items() if k and k != "nan"},
                        "por_comuna_kg": {k: round(v, 1) for k, v in por_comuna.items()},
                        "por_sitio_kg": {k: round(v, 1) for k, v in por_sitio.items()},
                        "materiales": [{"ler": m["ler"], "nombre": m["nombre"], "kg": round(m["kg"], 1)} for m in mats if m["kg"] > 0]})

        def R(clave, val):
            ResultadoCalculo.objects.create(escenario=esc, modulo="campana", clave=clave, valor=Decimal(str(round(val, 1))))
        R("total_material_kg", total_mat)
        R("total_pesaje_kg", pesaje)
        R("n_ingresos", n_ingresos)
        R("tierra_piedras_kg", tierra)
        R("hormigon_ladrillos_kg", hormigon_ladrillo)
        R("ceramicos_kg", ceramicos)
        R("voluminosos_kg", voluminosos)
        inerte = por_pel.get("NO PELIGROSO INERTE", 0)
        R("inerte_pct", (inerte / total_mat * 100) if total_mat else 0)

        w(self.style.SUCCESS("\n✓ Campaña verano 2026 ingestada"))
        w(f"  Ingresos (vehículos): {n_ingresos:,}")
        w(f"  Total por material:   {total_mat:,.0f} kg   | informe ≈ 153.885 kg")
        w(f"  Total pesaje vehíc.:  {pesaje:,.0f} kg")
        w(f"  Tierra y piedras:     {tierra:,.0f} kg")
        w(f"  Hormigón+ladrillos:   {hormigon_ladrillo:,.0f} kg")
        w(f"  Cerámicos:            {ceramicos:,.0f} kg")
        w(f"  Voluminosos:          {voluminosos:,.0f} kg")
        w(f"  Inerte:               {inerte:,.0f} kg ({(inerte/total_mat*100) if total_mat else 0:.1f}%)")
        w(f"  Comunas: {list(por_comuna)}")
