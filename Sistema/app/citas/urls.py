from django.urls import path
from . import views

app_name = 'citas'

urlpatterns = [
    path('', views.lista_citas, name='lista_citas'),
    path('nueva/', views.nueva_cita, name='nueva_cita'),
    path('crear/', views.nueva_cita, name='crear_cita'),
    path('ajax/mascotas/', views.ajax_mascotas, name='ajax_mascotas'),
    path("ajax/actualizar-estado/", views.ajax_actualizar_estado_cita, name="ajax_actualizar_estado"),
]
