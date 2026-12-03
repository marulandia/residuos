# residuos

Dashboard Django de residuos de la Región de Aysén (mayo–junio 2026).

La arquitectura vigente está en `ARQUITECTURA_GENERICA.md`: genérica y guiada por datos (un rubro nuevo entra con una carpeta y filas de configuración, sin escribir código) y mixta (se guarda la cifra oficial del informe y se recalcula cuando hay datos crudos).

Documentos: `MODELO_RCD.md`, `PIPELINE_RCD.md`, `ACTORES_RCD.md`, `UNIFICACION_RCD.md`, `MUESTREO_MODELO.md`, `ENCUESTAS_MODELO.md` e `IMPORTACION_README.md`.

Código: `apps/`, `config/`, `templates/`, `static/`, `bbdd/`, `manage.py`.

```bash
pip install -r requirements.txt
cp .env.example .env
python manage.py runserver
```
