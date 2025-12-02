

from django.db import models
from app.gestion_clientes.models import Cliente, Mascota

ESTADO_CITA = [
    ('PENDIENTE', 'Pendiente'),
    ('ATENDIDA', 'Atendida'),
    ('CANCELADA', 'Cancelada'),
] 

class Cita(models.Model):
    cliente = models.ForeignKey(Cliente, on_delete=models.CASCADE, related_name='citas')
    mascota = models.ForeignKey(Mascota, on_delete=models.CASCADE, related_name='citas')
    fecha = models.DateField()
    hora = models.TimeField()
    motivo = models.CharField(max_length=255, blank=True)
    estado = models.CharField(max_length=10, choices=ESTADO_CITA, default='PENDIENTE')

    def __str__(self):
        return f"{self.fecha} {self.hora} – {self.cliente}"
