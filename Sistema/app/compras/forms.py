# compras/forms.py
from decimal import Decimal

from django import forms
from django.core.exceptions import ValidationError

from .models import Proveedor, OrdenCompra, DetalleOrdenCompra, AbonoCompra


class ProveedorForm(forms.ModelForm):
    class Meta:
        model = Proveedor
        fields = ["nombre", "direccion", "telefono", "email"]


class OrdenCompraForm(forms.ModelForm):
    class Meta:
        model = OrdenCompra
        fields = ["proveedor", "fecha", "estado", "forma_pago", "abono_inicial"]
        widgets = {
            "fecha": forms.DateInput(attrs={"type": "date"}),
        }


class DetalleOCForm(forms.ModelForm):
    class Meta:
        model = DetalleOrdenCompra
        fields = ["articulo", "cantidad", "precio_unitario"]


DetalleOCFormSet = forms.inlineformset_factory(
    OrdenCompra,
    DetalleOrdenCompra,
    form=DetalleOCForm,
    extra=1,
    can_delete=True,
)


# ========= AQUÍ EL FORM QUE ME PEDISTE =========
class AbonoCompraForm(forms.ModelForm):
    class Meta:
        model = AbonoCompra
        fields = ["orden", "monto", "metodo", "observacion"]
        widgets = {
            "orden": forms.Select(attrs={"class": "form-select"}),
            "monto": forms.NumberInput(
                attrs={"class": "form-control", "step": "0.01", "min": "0.01"}
            ),
            "metodo": forms.Select(attrs={"class": "form-select"}),
            "observacion": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 2,
                    "placeholder": "Ej. pago en efectivo, transferencia, etc.",
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        """
        Puedes llamar al form así:
          - En el listado global: AbonoCompraForm()
          - En detalle de orden:  AbonoCompraForm(orden=orden)
        """
        orden_fija = kwargs.pop("orden", None)
        super().__init__(*args, **kwargs)

        # Filtrar solo órdenes a crédito con saldo > 0
        self.fields["orden"].queryset = OrdenCompra.objects.filter(
            forma_pago=OrdenCompra.CREDITO,
            saldo__gt=0,
        ).select_related("proveedor")

        self.fields["orden"].label = "Orden de compra"
        self.fields["monto"].label = "Monto a abonar"
        self.fields["metodo"].label = "Método de pago"
        self.fields["observacion"].label = "Observación"

        # Si viene una orden fija (detalle de la OC), la fijamos y ocultamos el select
        if orden_fija is not None:
            self.fields["orden"].initial = orden_fija
            self.fields["orden"].widget = forms.HiddenInput()

    def clean_monto(self):
        monto = self.cleaned_data.get("monto") or Decimal("0.00")
        if monto <= 0:
            raise ValidationError("El monto debe ser mayor a 0.")

        # Validar contra el saldo de la orden
        orden = self.cleaned_data.get("orden") or self.initial.get("orden")
        if orden and monto > orden.saldo:
            raise ValidationError(
                f"El monto no puede superar el saldo de la orden (${orden.saldo})."
            )
        return monto
