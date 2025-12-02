# app/inventario/urls.py
from django.urls import path
from . import views

app_name = "inventario"

urlpatterns = [
    # Dashboard
    path("", views.inventario_dashboard, name="inventario_dashboard"),

    # Grupos
    path("grupos/", views.grupo_list, name="grupo_list"),
    path("grupos/crear/", views.grupo_create, name="grupo_create"),
    path("grupos/<int:pk>/editar/", views.grupo_update, name="grupo_update"),
    path("grupos/<int:pk>/eliminar/", views.grupo_delete, name="grupo_delete"),

    # Artículos
    path("articulos/", views.articulo_list, name="articulo_list"),
    path("articulos/crear/", views.articulo_create, name="articulo_create"),
    path("articulos/<int:pk>/editar/", views.articulo_update, name="articulo_update"),
    path("articulos/<int:pk>/eliminar/", views.articulo_delete, name="articulo_delete"),
    # Buscadores / catálogos
    path("articulos/live/", views.articulo_search, name="articulo_search"),
    path("articulos/catalogo/", views.articulo_catalogo_api, name="articulo_catalogo_api"),

    # Movimientos
    path("movimientos/", views.movimiento_historial, name="movimiento_historial"),
    path("movimientos/crear/", views.movimiento_create, name="movimiento_create"),
    path("movimientos/exito/", views.movimiento_success, name="movimiento_success"),
    path("movimientos/<int:pk>/", views.movimiento_detail, name="movimiento_detail"),
    path("movimientos/<int:pk>/editar/", views.movimiento_update, name="movimiento_update"),
    path("movimientos/<int:pk>/eliminar/", views.movimiento_delete, name="movimiento_delete"),

    # APIs
    path("api/movimientos/", views.movimiento_historial_api, name="movimiento_historial_api"),
]
