from django.db import models

# Create your models here.
from django.db import models

class Cliente(models.Model):
    nombre = models.CharField(max_length=200)
    apellido = models.CharField(max_length=200)
    telefono = models.CharField(max_length=50, blank=True)
    cedula = models.CharField(max_length=20, blank=True, null=True) 
    email = models.EmailField(blank=True)
    direccion = models.TextField(blank=True)
    fecha_registro = models.DateField(auto_now_add=True)

    def __str__(self):
        return f"{self.nombre} {self.apellido}"

class Mascota(models.Model):
    ESPECIES_CHOICES = [
        ('PERRO', 'Perro'),
        ('GATO', 'Gato'),
        ('AVE', 'Ave'),
        ('OTRO', 'Otro'),
    ]
    cliente = models.ForeignKey(Cliente, on_delete=models.CASCADE, related_name='mascotas')
    nombre = models.CharField(max_length=200)
    especie = models.CharField(max_length=50, choices=ESPECIES_CHOICES, default='OTRO')
    raza = models.CharField(max_length=100, blank=True)
    fecha_nacimiento = models.DateField(null=True, blank=True)
    observaciones = models.TextField(blank=True)

    def __str__(self):
        return f"{self.nombre} ({self.get_especie_display()})"



class Consulta(models.Model):
    ESTADO_OPCIONES = [
        ("ABIERTA", "Abierta"),
        ("CERRADA", "Cerrada"),
    ]

    mascota = models.ForeignKey("Mascota", on_delete=models.CASCADE, related_name="consultas")
    fecha = models.DateField(auto_now_add=True)
    motivo = models.CharField(max_length=200)
    descripcion = models.TextField(blank=True)  # evolución / detalle
    diagnostico = models.TextField(blank=True)
    tratamiento = models.TextField(blank=True)
    peso = models.DecimalField(max_digits=5, decimal_places=2, blank=True, null=True)
    temperatura = models.DecimalField(max_digits=4, decimal_places=1, blank=True, null=True)
    proxima_cita = models.DateField(blank=True, null=True)
    estado = models.CharField(max_length=10, choices=ESTADO_OPCIONES, default="ABIERTA")

    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-fecha", "-creado_en"]

    def __str__(self):
        return f"Consulta {self.fecha} - {self.mascota}"