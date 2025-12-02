# app/citas/views.py

from django.shortcuts import render, redirect, get_object_or_404
from .forms import CitaForm
from app.gestion_clientes.models import Mascota
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404
from .models import Cita
@login_required
def lista_citas(request):
    citas = Cita.objects.order_by('fecha','hora')
    return render(request, 'citas/lista_citas.html', {'citas': citas})

@login_required
def nueva_cita(request):
    if request.method == 'POST':
        form = CitaForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('citas:lista_citas')
    else:
        form = CitaForm()
    return render(request, 'citas/nueva_cita.html', {'form': form})

@login_required
def ajax_mascotas(request):
    cliente_id = request.GET.get('cliente_id')
    mascotas = Mascota.objects.filter(cliente_id=cliente_id).values('id','nombre')
    return JsonResponse(list(mascotas), safe=False)


@login_required
@require_POST
def ajax_actualizar_estado_cita(request):
    """
    Cambia el estado de una cita vía AJAX.
    """
    cita_id = request.POST.get("id")
    nuevo_estado = request.POST.get("estado")

    if not cita_id or not nuevo_estado:
        return JsonResponse({"ok": False, "error": "Datos incompletos"}, status=400)

    # ✅ Validamos con los estados que usamos en la app
    estados_validos = {"PENDIENTE", "REALIZADA", "CANCELADA"}
    if nuevo_estado not in estados_validos:
        return JsonResponse({"ok": False, "error": "Estado inválido"}, status=400)

    cita = get_object_or_404(Cita, pk=cita_id)
    cita.estado = nuevo_estado
    cita.save()

    return JsonResponse({
        "ok": True,
        "id": cita.id,
        "nuevo_estado": cita.estado,
        "estado_display": cita.get_estado_display(),
    })