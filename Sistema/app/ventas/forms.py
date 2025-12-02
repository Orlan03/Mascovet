# app/ventas/forms.py

from django import forms
from django.forms import inlineformset_factory
from .models import *


class NotaVentaForm(forms.ModelForm):
    cliente_nombre = forms.CharField(label='Buscar Cliente', widget=forms.TextInput(attrs={
        'class': 'form-control', 'id': 'cliente-autocomplete'
    }))

    class Meta:
        model = NotaVenta
        fields = ['cliente', 'observacion']
        widgets = {
            'cliente': forms.HiddenInput(),
            'observacion': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }

class DetalleNotaForm(forms.ModelForm):
    class Meta:
        model = DetalleNota
        fields = ['producto', 'cantidad', 'precio_unitario']
        widgets = {
            'producto': forms.Select(attrs={'class': 'form-control'}),
            'cantidad': forms.NumberInput(attrs={'class': 'form-control', 'min': '1'}),
            'precio_unitario': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
        }

DetalleNotaFormSet = inlineformset_factory(
    NotaVenta,
    DetalleNota,
    form=DetalleNotaForm,
    extra=1,
    can_delete=True
)

from django import forms
from .models import Abono

class AbonoForm(forms.ModelForm):
    class Meta:
        model = Abono
        fields = ['valor', 'observacion']
        widgets = {
            'observacion': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ej. pago en efectivo',
            }),
            'valor': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0.01',
            }),
        }


class FacturaForm(forms.ModelForm):
    class Meta:
        model = Factura
        fields = ['cliente', 'observacion', 'forma_pago']
        widgets = {
            'observacion': forms.Textarea(attrs={'rows': 2}),
        }

class DetalleFacturaForm(forms.ModelForm):
    class Meta:
        model = DetalleFactura
        fields = ['producto', 'cantidad', 'precio_unitario']

DetalleFacturaFormSet = inlineformset_factory(
    Factura,
    DetalleFactura,
    form=DetalleFacturaForm,
    extra=1,
    can_delete=True
)