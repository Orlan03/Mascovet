# app/gestion_clientes/urls.py
from django.urls import path
from . import views

app_name = "gestion_clientes"

urlpatterns = [
    # Dashboard
    path("clientes-mascotas/", views.gestion_clientes_dashboard, name="dashboard"),

    # Clientes
    path("clientes/", views.cliente_list, name="cliente_list"),
    path("clientes/crear/", views.cliente_create, name="cliente_create"),
    path("clientes/<int:pk>/editar/", views.cliente_update, name="cliente_update"),
    path("clientes/<int:pk>/eliminar/", views.cliente_delete, name="cliente_delete"),

    # Mascotas (por cliente)
    path("clientes/<int:cliente_id>/mascotas/", views.mascota_list_by_cliente, name="mascota_list_by_cliente"),
    path("clientes/<int:cliente_id>/mascotas/crear/", views.mascota_create_for_cliente, name="mascota_create_for_cliente"),
    path("clientes/<int:cliente_id>/mascotas/<int:pk>/editar/", views.mascota_update_for_cliente, name="mascota_update_for_cliente"),
    path("clientes/<int:cliente_id>/mascotas/<int:pk>/eliminar/", views.mascota_delete_for_cliente, name="mascota_delete_for_cliente"),

    # Mascotas (global)
    path("mascotas/", views.mascota_list_global, name="mascota_list_global"),
    path("mascotas/crear/", views.mascota_create_global, name="mascota_create_global"),
    path("mascotas/<int:mascota_id>/historial/",views.historial_mascota,name="historial_mascota",),
    path("mascotas/<int:mascota_id>/consultas/nueva/",views.nueva_consulta,name="nueva_consulta",)
]
