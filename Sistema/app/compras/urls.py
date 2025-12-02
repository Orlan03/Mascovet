# compras/urls.py
from django.urls import path
from .views import (
    compras_dashboard,
    ProveedorListView, ProveedorCreateView, ProveedorUpdateView,
    OrdenCompraListView, ordencompra_create, ordencompra_update,
    ordencompra_detail,
    OrdenCompraExportCSV, OrdenCompraExportExcel,
    buscar_proveedores, buscar_articulos,
    registrar_abono_compra,
    AbonoCompraListView,
    ordenes_por_proveedor_api,
)

app_name = 'compras'

urlpatterns = [
    path('dashboard/', compras_dashboard, name='dashboard'),

    # Proveedores
    path('proveedores/',                 ProveedorListView.as_view(), name='proveedor_list'),
    path('proveedores/nuevo/',           ProveedorCreateView.as_view(), name='proveedor_create'),
    path('proveedores/<int:pk>/editar/', ProveedorUpdateView.as_view(), name='proveedor_update'),

    # Órdenes de Compra
    path('ordenes/',                     OrdenCompraListView.as_view(), name='ordencompra_list'),
    path('ordenes/nueva/',               ordencompra_create,            name='ordencompra_create'),
    path('ordenes/<int:pk>/editar/',     ordencompra_update,            name='ordencompra_update'),
    path('ordenes/<int:pk>/',            ordencompra_detail,            name='ordencompra_detail'),


    path('ordenes/<int:orden_id>/abonar/', registrar_abono_compra, name='registrar_abono_compra'),


    path('abonos/', AbonoCompraListView.as_view(), name='abono_list'),

    # Búsquedas y exports
    path('proveedores/buscar/', buscar_proveedores, name='buscar_proveedores'),
    path('articulos/buscar/',   buscar_articulos,   name='buscar_articulos'),
    path('ordenes/exportar/csv/',   OrdenCompraExportCSV.as_view(),   name='ordencompra_export_csv'),
    path('ordenes/exportar/excel/', OrdenCompraExportExcel.as_view(), name='ordencompra_export_excel'),


    path('api/ordenes-por-proveedor/', ordenes_por_proveedor_api, name='ordenes_por_proveedor_api'),
]
