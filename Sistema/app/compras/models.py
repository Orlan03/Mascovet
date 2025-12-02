# app/compras/models.py
from decimal import Decimal
from django.db import models
from django.db.models import Sum

from app.inventario.models import Articulo


class Proveedor(models.Model):
    nombre    = models.CharField(max_length=200)
    direccion = models.CharField(max_length=300, blank=True)
    telefono  = models.CharField(max_length=20, blank=True)
    email     = models.EmailField(blank=True)
    creado    = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.nombre


class OrdenCompra(models.Model):
    # Estados
    PENDIENTE = 'PENDIENTE'
    RECIBIDA  = 'RECIBIDA'
    CANCELADA = 'CANCELADA'
    ESTADO_CHOICES = [
        (PENDIENTE, 'Pendiente'),
        (RECIBIDA,  'Recibida'),
        (CANCELADA, 'Cancelada'),
    ]

    # Formas de pago
    CONTADO = 'CONTADO'
    CREDITO = 'CREDITO'
    PAGO_CHOICES = [
        (CONTADO, 'Contado'),
        (CREDITO, 'Crédito'),
    ]

    proveedor     = models.ForeignKey(Proveedor, on_delete=models.CASCADE, related_name='ordenes')
    fecha         = models.DateField()
    estado        = models.CharField(max_length=10, choices=ESTADO_CHOICES, default=PENDIENTE)
    forma_pago    = models.CharField(max_length=8, choices=PAGO_CHOICES, default=CONTADO)
    abono_inicial = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total         = models.DecimalField(max_digits=12, decimal_places=2, default=0, editable=False)
    saldo         = models.DecimalField(max_digits=12, decimal_places=2, default=0, editable=False)

    def __str__(self):
        return f"OC-{self.id} / {self.proveedor.nombre}"

    def save(self, *args, **kwargs):
        """
        Guardamos primero para tener pk y luego recalculamos totales.
        """
        super().save(*args, **kwargs)   # primero guarda
        self.actualizar_totales()       # recalcula y actualiza total y saldo

    def actualizar_totales(self):
        """
        Recalcula self.total y self.saldo según los detalles (items) y abonos.
        """
        # 1) Total de la orden por detalle
        total = sum(
            (item.cantidad or 0) * (item.precio_unitario or Decimal('0'))
            for item in self.items.all()
        )

        # 2) Total abonado (inicial + posteriores)
        agg = self.abonos.aggregate(sum_abonos=Sum('monto'))
        abonado = (agg['sum_abonos'] or Decimal('0.00')) + (self.abono_inicial or Decimal('0.00'))

        # 3) Saldo: si contado = 0, si crédito = total - abonado
        if self.forma_pago == self.CONTADO:
            saldo = Decimal('0.00')
        else:
            saldo = max(Decimal('0.00'), total - abonado)

        # 4) Actualiza campos en BD sin volver a llamar save() recursivamente
        self.__class__.objects.filter(pk=self.pk).update(total=total, saldo=saldo)

    @property
    def total_abonado(self):

        agg = self.abonos.aggregate(sum_abonos=Sum('monto'))
        return (agg['sum_abonos'] or Decimal('0.00')) + (self.abono_inicial or Decimal('0.00'))

    def recalcular_saldo(self):

        total_abonos = self.abonos.aggregate(
            s=Sum("monto")
        )["s"] or Decimal("0")

        abono_ini = self.abono_inicial or Decimal("0")

        nuevo_saldo = self.total - (abono_ini + total_abonos)
        if nuevo_saldo < 0:
            nuevo_saldo = Decimal("0")

        self.saldo = nuevo_saldo
        self.save(update_fields=["saldo"])

class DetalleOrdenCompra(models.Model):
    orden           = models.ForeignKey(OrdenCompra, on_delete=models.CASCADE, related_name='items')
    articulo        = models.ForeignKey(Articulo, on_delete=models.PROTECT)
    cantidad        = models.PositiveIntegerField()
    precio_unitario = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.articulo.nombre} x {self.cantidad}"

    @property
    def subtotal(self):
        return (self.cantidad or 0) * (self.precio_unitario or Decimal('0'))

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)

        self.orden.actualizar_totales()


class AbonoCompra(models.Model):
    METODO_CHOICES = [
        ('EFECTIVO', 'Efectivo'),
        ('TRANSFER', 'Transferencia'),
        ('CHEQUE',   'Cheque'),
    ]

    orden       = models.ForeignKey(OrdenCompra, on_delete=models.CASCADE, related_name='abonos')
    fecha       = models.DateField(auto_now_add=True)
    monto       = models.DecimalField(max_digits=12, decimal_places=2)
    metodo      = models.CharField(max_length=10, choices=METODO_CHOICES)
    observacion = models.CharField(max_length=255, blank=True, null=True)

    def __str__(self):
        return f"Abono #{self.id} OC-{self.orden_id} por {self.monto}"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)

        self.orden.actualizar_totales()
