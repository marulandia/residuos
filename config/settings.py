"""
Configuración Django — Dashboard de Residuos Aysén.
SQLite por defecto (desarrollo). PostgreSQL en producción (ver comentarios).
"""
from pathlib import Path
import os

BASE_DIR = Path(__file__).resolve().parent.parent

# --- Carga de .env (opcional) ---
try:
    from dotenv import load_dotenv
    load_dotenv(BASE_DIR / ".env")
except Exception:
    pass

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "dev-insecure-key-cambiar-en-produccion")
DEBUG = os.environ.get("DJANGO_DEBUG", "1") == "1"
ALLOWED_HOSTS = os.environ.get("DJANGO_ALLOWED_HOSTS", "*").split(",")

FLOURISH_API_KEY = os.environ.get("FLOURISH_API_KEY", "")
# Mapa clave_de_gráfico → visualisation_id publicado en Flourish.
# Vacío = se muestra el marcador con el endpoint de datos hasta crear la viz.
# Mapa clave_de_dataset → visualisation_id publicado en Flourish.
# Vacío = se muestran las barras nativas + el endpoint de datos (CSV/JSON) para crear la viz.
# Pega aquí el id de cada visualización creada en Flourish Studio (panel /dashboard/flourish/).
FLOURISH_VIZ = {
    "origen": "", "proyeccion": "", "obras": "", "edificacion": "", "actores_comuna": "",
    "comp_edif": "", "comp_vial": "", "comp_sinader": "", "comp_sidrep": "",
    "campana_comuna": "", "campana_peligro": "", "tipologia_obras": "", "mop_comuna": "",
    "inacor_proxy": "", "sii_comuna": "", "sii_subrubro": "",
    "traza_trat": "", "traza_dreg": "", "traza_dcom": "", "traza_dest": "",
}

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    # apps del proyecto
    "apps.core",
    "apps.territorio",
    "apps.catalogo",
    "apps.empresas",
    "apps.generacion",
    "apps.calculo",
    "apps.importacion",
    "apps.encuestas",
    "apps.muestreo",
    "apps.proyecciones",
    "apps.indicadores",
    "apps.api",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [BASE_DIR / "templates"],
    "APP_DIRS": True,
    "OPTIONS": {"context_processors": [
        "django.template.context_processors.request",
        "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages",
        "apps.api.context.flourish",
    ]},
}]

WSGI_APPLICATION = "config.wsgi.application"

# PostgreSQL en producción: definir DATABASE_URL o los campos POSTGRES_*
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

LANGUAGE_CODE = "es-cl"
TIME_ZONE = "America/Santiago"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
