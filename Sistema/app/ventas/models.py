# app/ventas/models.py

from django.db import models
from decimal import Decimal
from app.inventario.models import Articulo
from app.gestion_clientes.models import Cliente
from django.db.models import Max
FORMA_PAGO_CHOICES = [
    ('CONTADO', 'Contado'),
    ('CREDITO', 'Crédito'),
]

class NotaVenta(models.Model):
    numero = models.CharField(max_length=10, unique=True, blank=True)
    fecha = models.DateField(auto_now_add=True)
    cliente = models.ForeignKey(Cliente, on_delete=models.PROTECT)
    observacion = models.TextField(blank=True, null=True)
    subtotal = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    iva = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    total = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    forma_pago = models.CharField(max_length=10, choices=FORMA_PAGO_CHOICES, default='CONTADO')

    def save(self, *args, **kwargs):
        if not self.numero:
            ultimo = NotaVenta.objects.order_by('-id').first()
            nuevo_numero = ultimo.id + 1 if ultimo else 1
            self.numero = str(nuevo_numero).zfill(4)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Nota {self.numero}"

class DetalleNota(models.Model):
    nota = models.ForeignKey(NotaVenta, related_name='detalles', on_delete=models.CASCADE)
    producto = models.ForeignKey(Articulo, on_delete=models.PROTECT)
    cantidad = models.PositiveIntegerField(default=1)
    precio_unitario = models.DecimalField(max_digits=10, decimal_places=2)
    subtotal = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))

    def save(self, *args, **kwargs):
        self.subtotal = self.cantidad * self.precio_unitario
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.producto.nombre} x {self.cantidad}"



class DeudaCliente(models.Model):
    cliente = models.ForeignKey(Cliente, on_delete=models.CASCADE, related_name="deudas")
    nota = models.OneToOneField(
        NotaVenta,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="deuda"
    )
    factura = models.OneToOneField(
        'Factura',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="deuda"
    )
    fecha = models.DateField(auto_now_add=True)
    total = models.DecimalField(max_digits=10, decimal_places=2)
    saldo = models.DecimalField(max_digits=10, decimal_places=2)  # Va disminuyendo con los abonos

    def __str__(self):
        return f"Deuda de {self.cliente} - {self.documento_resumen} - ${self.saldo}"

    @property
    def documento_tipo(self):
        if self.nota is not None:
            return "Nota de venta"
        if self.factura is not None:
            return "Factura"
        return "Documento"

    @property
    def documento_numero(self):
        if self.nota is not None:
            return self.nota.numero
        if self.factura is not None:
            return self.factura.numero
        return "—"

    @property
    def documento_resumen(self):
        return f"{self.documento_tipo} {self.documento_numero}"


class Abono(models.Model):
    deuda = models.ForeignKey(DeudaCliente, on_delete=models.CASCADE, related_name="abonos")
    fecha = models.DateField(auto_now_add=True)
    valor = models.DecimalField(max_digits=10, decimal_places=2)
    observacion = models.CharField(max_length=255, blank=True, null=True)

    def __str__(self):
        return f"Abono de ${self.valor:.2f} - {self.fecha}"

    def save(self, *args, **kwargs):
        # Al guardar un abono, resta automáticamente del saldo de la deuda
        self.deuda.saldo -= self.valor
        self.deuda.saldo = max(self.deuda.saldo, 0)  # evitar saldo negativo
        self.deuda.save()
        super().save(*args, **kwargs)

class Factura(models.Model):
    """
    Factura de ejemplo (no conectada al SRI, solo para la tesis).
    Formato número: 001-001-000000123
    """
    establecimiento = models.CharField(max_length=3, default='001')
    punto_emision = models.CharField(max_length=3, default='001')
    secuencial = models.PositiveIntegerField(default=0)  # contador interno
    numero = models.CharField(max_length=17, unique=True, blank=True)  # 001-001-000000123

    fecha = models.DateField(auto_now_add=True)
    cliente = models.ForeignKey(Cliente, on_delete=models.PROTECT)
    nota_venta = models.OneToOneField(
        NotaVenta,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='factura'
    )

    observacion = models.TextField(blank=True, null=True)
    forma_pago = models.CharField(max_length=10, choices=FORMA_PAGO_CHOICES, default='CONTADO')

    subtotal = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    iva = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    total = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))

    ESTADOS = [
        ('EMITIDA', 'Emitida'),
        ('ANULADA', 'Anulada'),
    ]
    estado = models.CharField(max_length=10, choices=ESTADOS, default='EMITIDA')

    def __str__(self):
        return f"Factura {self.numero}" if self.numero else f"Factura {self.pk}"

    def save(self, *args, **kwargs):
        """
        Genera el número de factura automáticamente usando el
        mayor secuencial existente + 1.
        """
        if not self.numero:
            # obtiene el mayor secuencial ya usado
            max_seq = Factura.objects.aggregate(max_seq=Max('secuencial'))['max_seq'] or 0
            self.secuencial = max_seq + 1
            self.numero = f"{self.establecimiento}-{self.punto_emision}-{self.secuencial:09d}"
        super().save(*args, **kwargs)

    def recalcular_totales(self, guardar=True):
        subtotal = sum(det.subtotal for det in self.detalles.all())
        iva = subtotal * Decimal('0.12')  # 12% (si quieres que en factura sea 12)
        total = subtotal + iva
        self.subtotal = subtotal
        self.iva = iva
        self.total = total
        if guardar:
            self.save(update_fields=['subtotal', 'iva', 'total'])

    @classmethod
    def crear_desde_nota(cls, nota: NotaVenta):
        """
        Crea una factura ejemplo copiando datos de una NotaVenta.
        """
        factura = cls.objects.create(
            cliente=nota.cliente,
            nota_venta=nota,
            observacion=nota.observacion,
            forma_pago=nota.forma_pago,
        )
        for det in nota.detalles.all():
            DetalleFactura.objects.create(
                factura=factura,
                producto=det.producto,
                cantidad=det.cantidad,
                precio_unitario=det.precio_unitario
            )
        factura.recalcular_totales()
        return factura

class DetalleFactura(models.Model):
    factura = models.ForeignKey(Factura, related_name='detalles', on_delete=models.CASCADE)
    producto = models.ForeignKey(Articulo, on_delete=models.PROTECT)
    cantidad = models.PositiveIntegerField(default=1)
    precio_unitario = models.DecimalField(max_digits=10, decimal_places=2)
    subtotal = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))

    def save(self, *args, **kwargs):
        self.subtotal = self.cantidad * self.precio_unitario
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.producto.nombre} x {self.cantidad}"