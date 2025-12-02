# app/usuarios/forms.py
from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.utils.translation import gettext_lazy as _
from .models import Usuario

class CustomAuthenticationForm(AuthenticationForm):
    # Reemplaza el campo 'username' por 'cedula'
    username = forms.CharField(label=_("Cédula"), max_length=20)

class CustomUserCreationForm(UserCreationForm):
    class Meta:
        model = Usuario
        fields = ("cedula", "nombre")
        labels = {
            "cedula": "Cédula",
            "nombre": "Nombre",
        }
    
    error_messages = {
        'password_mismatch': _("Las contraseñas no coinciden. Inténtalo de nuevo."),
    }
