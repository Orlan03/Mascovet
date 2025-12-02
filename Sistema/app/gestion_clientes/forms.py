# app/gestion_clientes/forms.py

from django import forms
from .models import Cliente, Mascota, Consulta
from datetime import date
class ClienteForm(forms.ModelForm):
    class Meta:
        model = Cliente
        fields = ['nombre', 'apellido', 'cedula','telefono', 'email', 'direccion']
        labels = {
            'nombre': 'Nombre',
            'apellido': 'Apellido',
            'cedula': 'Cedula',
            'telefono': 'Teléfono',
            'email': 'Correo Electrónico',
            'direccion': 'Dirección',
        }
        widgets = {
            'nombre': forms.TextInput(attrs={'class': 'form-control'}),
            'apellido': forms.TextInput(attrs={'class': 'form-control'}),
            'telefono': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'direccion': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }

class MascotaForm(forms.ModelForm):
    class Meta:
        model = Mascota
        # Incluye 'cliente' para permitir que se seleccione el cliente desde el formulario
        fields = ['cliente', 'nombre', 'especie', 'raza', 'fecha_nacimiento', 'observaciones']
        labels = {
            'cliente': 'Cliente',
            'nombre': 'Nombre de la Mascota',
            'especie': 'Especie',
            'raza': 'Raza',
            'fecha_nacimiento': 'Fecha de Nacimiento',
            'observaciones': 'Observaciones',
        }
        widgets = {
            'cliente': forms.Select(attrs={'class': 'form-control'}),
            'nombre': forms.TextInput(attrs={'class': 'form-control'}),
            'especie': forms.Select(attrs={'class': 'form-control'}),
            'raza': forms.TextInput(attrs={'class': 'form-control'}),
            'fecha_nacimiento': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'observaciones': forms.Textarea(attrs={'class': 'form-control', 'rows':3}),
        }

class ConsultaForm(forms.ModelForm):
    fecha = forms.DateField(
        initial=date.today,
        widget=forms.DateInput(
            attrs={
                "type": "date",
                "class": "form-control",
            }
        ),
    )

    class Meta:
        model = Consulta

        exclude = ("mascota", "estado",)
        widgets = {
            "peso": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "step": "0.01",
                    "placeholder": "Ej: 4.5",
                }
            ),
            "temperatura": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "step": "0.1",
                    "placeholder": "Ej: 38.5",
                }
            ),
            "motivo": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Motivo principal de la consulta",
                }
            ),
            "diagnostico": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 3,
                    "placeholder": "Diagnóstico clínico…",
                }
            ),
            "tratamiento": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 3,
                    "placeholder": "Tratamiento indicado…",
                }
            ),
            "observaciones": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 3,
                    "placeholder": "Notas adicionales, indicaciones al dueño, etc.",
                }
            ),
        }