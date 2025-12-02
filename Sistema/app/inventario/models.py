from django.db import models
from decimal import Decimal

class Grupo(models.Model):
    nombre = models.CharField(max_length=100, unique=True)
    descripcion = models.TextField(null=True, blank=True)

    def __str__(self):
        return self.nombre


class Articulo(models.Model):
    UNIDADES = [
        ('CAJA', 'Caja'),
        ('BOTELLA', 'Botella'),
        ('LIBRA', 'Libra'),
        ('UNIDAD', 'Unidad'),

    ]
    
    codigo = models.CharField(max_length=50, unique=True)
    nombre = models.CharField(max_length=200)
    descripcion = models.CharField(max_length=200, verbose_name='Descripción')
    unidad = models.CharField(max_length=20, choices=UNIDADES, default='UNIDAD')
    grupo = models.ForeignKey(Grupo, on_delete=models.PROTECT, verbose_name='Grupo')
    precio = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    precio_venta = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name='Precio Venta al Público')
    tiene_iva = models.BooleanField(default=False, verbose_name='¿Graba IVA?')
    stock = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name='Existencias')
    activo = models.BooleanField(default=True)
    def __str__(self):
        return f"{self.codigo} - {self.nombre}"


class MovimientoCabecera(models.Model):
    TIPO_CHOICES = [
        ('INGRESOS', 'INGRESOS'),
        ('EGRESOS', 'EGRESOS'),
    ]
    tipo = models.CharField(max_length=10, choices=TIPO_CHOICES, default='INGRESOS')
    numero = models.CharField(max_length=20, blank=True)
    fecha = models.DateField()
    observaciones = models.TextField(blank=True, null=True)

    def save(self, *args, **kwargs):
        if not self.numero:
            from django.db.models import Max
            ultimo = MovimientoCabecera.objects.aggregate(Max('id'))['id__max'] or 0
            nuevo = ultimo + 1
            self.numero = str(nuevo).zfill(4)  # Ejemplo: 0001, 0002, etc.
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"Movimiento #{self.numero}"


class MovimientoDetalle(models.Model):
    cabecera = models.ForeignKey(MovimientoCabecera, on_delete=models.CASCADE, related_name='detalles')
    articulo = models.ForeignKey(Articulo, on_delete=models.PROTECT)
    cantidad = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    precio = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    subtotal = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    
    def save(self, *args, **kwargs):
        # Aquí solo calculamos el subtotal
        self.subtotal = self.cantidad * self.precio
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.articulo.codigo} x {self.cantidad}"

