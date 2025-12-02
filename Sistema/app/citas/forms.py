# app/citas/forms.py

from django import forms
from .models import Cita
from app.gestion_clientes.models import Cliente

class CitaForm(forms.ModelForm):
    class Meta:
        model = Cita
        fields = ['cliente', 'mascota', 'fecha', 'hora', 'motivo']
        widgets = {
            'fecha': forms.DateInput(attrs={'type': 'date'}),
            'hora': forms.TimeInput(attrs={'type': 'time'}),
        }
