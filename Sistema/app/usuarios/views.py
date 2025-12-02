# app/usuarios/views.py
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import user_passes_test, login_required
from django.db.models import Sum
from django.shortcuts import render, redirect
from django.utils import timezone

from .forms import CustomUserCreationForm

# importa tus modelos reales
from app.gestion_clientes.models import Cliente, Mascota
from app.ventas.models import NotaVenta, Factura, DetalleNota, DetalleFactura
from app.citas.models import Cita


def es_jefe(usuario):
    return usuario.is_superuser


@user_passes_test(es_jefe)
def crear_usuario(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Usuario creado exitosamente.')
            return redirect('principal')  # mantiene tu redirección
    else:
        form = CustomUserCreationForm()
    return render(request, 'usuarios/crear_usuario.html', {'form': form})


@login_required
def principal(request):
    """
    Dashboard principal de MascotVet.
    Calcula los indicadores para el template usuarios/principal.html
    """
    hoy = timezone.localdate()
    inicio_mes = hoy.replace(day=1)

    # --- Clientes y Mascotas ---
    total_clientes = Cliente.objects.count()
    total_mascotas = Mascota.objects.count()

    # --- Ventas del mes (sumando los subtotales de detalles de Nota + Factura) ---
    ventas_notas = (
        DetalleNota.objects
        .filter(nota__fecha__gte=inicio_mes, nota__fecha__lte=hoy)
        .aggregate(s=Sum("subtotal"))["s"] or Decimal("0.00")
    )

    ventas_facturas = (
        DetalleFactura.objects
        .filter(factura__fecha__gte=inicio_mes, factura__fecha__lte=hoy)
        .aggregate(s=Sum("subtotal"))["s"] or Decimal("0.00")
    )

    ventas_mes = ventas_notas + ventas_facturas

    # --- Citas de hoy ---
    citas_hoy = Cita.objects.filter(fecha=hoy).count()

    # De momento las tendencias en 0% (luego podemos calcular mes vs mes)
    context = {
        "total_clientes": total_clientes,
        "clientes_trend": 0,

        "total_mascotas": total_mascotas,
        "mascotas_trend": 0,

        "ventas_mes": ventas_mes,
        "ventas_trend": 0,

        "citas_hoy": citas_hoy,
        "citas_trend": 0,
    }

    return render(request, 'usuarios/principal.html', context)
