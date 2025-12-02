# app/usuarios/urls.py
from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    # Aquí definimos la ruta vacía para el login
    path('', auth_views.LoginView.as_view(template_name='usuarios/login.html'), name='home'),
    
    path('login/', auth_views.LoginView.as_view(template_name='usuarios/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('principal/', views.principal, name='principal'),
    path('crear_usuario/', views.crear_usuario, name='crear_usuario'),
]
