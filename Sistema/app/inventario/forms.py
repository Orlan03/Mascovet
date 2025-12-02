from django import forms
from .models import *
from django_select2.forms import Select2Widget
from django.forms import inlineformset_factory

# app/inventario/forms.py
from django import forms
from .models import Grupo

class GrupoForm(forms.ModelForm):
    class Meta:
        model = Grupo
        fields = ['nombre', 'descripcion']
        widgets = {

            'descripcion': forms.Textarea(attrs={'rows': 4}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Agrega la clase 'mv-input' a TODOS los widgets del formulario
        for f in self.fields.values():
            existing = f.widget.attrs.get('class', '')
            f.widget.attrs['class'] = (existing + ' mv-input').strip()

class ArticuloForm(forms.ModelForm):
    class Meta:
        model = Articulo  # O Producto, según cómo lo llames en tu modelo
        fields = ['codigo', 'nombre', 'descripcion', 'unidad', 'grupo', 'precio', 'precio_venta', 'tiene_iva', 'stock']
        labels = {
            'codigo': 'Código',
            'nombre': 'Nombre del Artículo',
            'descripcion': 'Descripción',
            'unidad': 'Unidad',
            'grupo': 'Grupo',
            'precio': 'Precio de Compra',
            'precio_venta': 'Precio Venta al Público',
            'tiene_iva': '¿Graba IVA?',
            'stock': 'Existencias',
        }
        
        
class MovimientoCabeceraForm(forms.ModelForm):
    class Meta:
        model = MovimientoCabecera
        fields = ['tipo', 'fecha', 'observaciones']
        labels = {
            'tipo': 'Tipo de Movimiento',
            'fecha': 'Fecha',
            'observaciones': 'Observación',
        }
        widgets = {
            'fecha': forms.DateInput(attrs={'type': 'date'}),
          
        }
class MovimientoDetalleForm(forms.ModelForm):
    class Meta:
        model = MovimientoDetalle
        fields = ['articulo', 'cantidad', 'precio']  # Eliminamos 'existencias'
        labels = {
            'articulo': 'Artículo',
            'cantidad': 'Cantidad',
            'precio': 'Precio',
        }
    def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            if self.instance.pk:
                # La instancia existe, se está editando
                articulo = self.instance.articulo
                if articulo:
                    # Podrías almacenar el nombre del artículo en un campo
                    # 'search_text' que se use en la plantilla
                    self.fields['search_text'] = forms.CharField(
                        initial=articulo.nombre,
                        required=False
                    )


MovimientoDetalleFormSet = inlineformset_factory(
    MovimientoCabecera,
    MovimientoDetalle,
    form=MovimientoDetalleForm,
    extra=1,      # Número de líneas vacías iniciales
    can_delete=True
)