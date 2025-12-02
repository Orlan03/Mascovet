# Sistema/urls.py
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('app.usuarios.urls')),
    path("inventario/", include(("app.inventario.urls", "inventario"), namespace="inventario")),
    path('gestion_clientes/', include('app.gestion_clientes.urls')),
    path('ventas/', include(('app.ventas.urls', 'ventas'), namespace='ventas')),
    path('citas/', include(('app.citas.urls', 'citas'), namespace='citas')),

    path('compras/', include('app.compras.urls')),
    

]
