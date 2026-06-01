from django.urls import path
from . import views
from . import resultados_view

urlpatterns = [
    path("", views.resumen, name="resumen"),
    path("esquema/", resultados_view.esquema, name="esquema"),
    path("trazabilidad/", resultados_view.trazabilidad, name="trazabilidad"),
    path("flourish/", resultados_view.flourish_panel, name="flourish_panel"),
    path("resultados/", resultados_view.bloques, name="bloques"),
    path("resultados/<slug:slug>/", resultados_view.bloque, name="bloque"),
    path("actores/", views.actores, name="actores"),
    path("actor/<str:rut>/", views.ficha_actor, name="ficha_actor"),
    path("muestra/", views.seleccion_muestra, name="seleccion_muestra"),
    path("obras-publicas/", views.obras_publicas, name="obras_publicas"),
    path("edificacion/", views.edificacion, name="edificacion"),
    path("proyeccion/", views.proyeccion, name="proyeccion"),
    path("api/datos/<str:clave>/", views.datos_chart, name="datos_chart"),
]
