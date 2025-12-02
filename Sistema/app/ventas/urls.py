from django.urls import path
from . import views

app_name = 'ventas'

urlpatterns = [
    path('dashboard/', views.ventas_dashboard, name='ventas_dashboard'),
    path('nueva/',     views.nueva_nota, name='nueva_nota'),
    path('guardar/',   views.guardar_venta, name='guardar_venta'),
    path('detalle/<str:numero>/', views.detalle_nota_venta, name='detalle_nota'),

    path('buscar-clientes/',  views.buscar_clientes,  name='buscar_clientes'),
    path('buscar-productos/', views.buscar_productos, name='buscar_productos'),

    path('deudas/',  views.listar_deudas, name='listar_deudas'),
    path('abono/<int:deuda_id>/', views.registrar_abono, name='registrar_abono'),
    path('historial/<int:cliente_id>/', views.historial_ventas_cliente, name='historial_ventas_cliente'),
    path('buscar-clientes-historial/', views.buscar_clientes_historial, name='buscar_clientes_historial'),
    path('reportes/ventas/', views.reporte_ventas, name='reporte_ventas'),
    path('abonos/historial/', views.historial_abonos, name='historial_abonos'),
    path('facturas/nueva/', views.crear_factura, name='nueva_factura'),
    path('facturas/guardar/', views.guardar_factura, name='guardar_factura'),
    path('facturas/<int:pk>/', views.detalle_factura, name='detalle_factura'),
]
