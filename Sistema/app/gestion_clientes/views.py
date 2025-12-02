# app/gestion_clientes/views.py
from datetime import date

from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from .models import *
from .forms import *


# -------------------------------
# DASHBOARD
# -------------------------------
@login_required
def gestion_clientes_dashboard(request):
    return render(
        request,
        "gestion_clientes/dashboard.html",
        {
            "total_clientes": Cliente.objects.count(),
            "total_mascotas": Mascota.objects.count(),
            "ultimo_movimiento": date.today(),  # Ajusta si llevas auditoría real
        },
    )


# -------------------------------
# CLIENTES
# -------------------------------
@login_required
def cliente_list(request):
    qs = Cliente.objects.all().order_by("nombre")

    q = (request.GET.get("q") or "").strip()
    if q:
        qs = qs.filter(
            Q(nombre__icontains=q)
            | Q(cedula__icontains=q)
            | Q(telefono__icontains=q)
            | Q(email__icontains=q)
        )

    paginator = Paginator(qs, 20)  # 20 por página
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(
        request,
        "gestion_clientes/cliente_list.html",
        {
            "clientes": page_obj.object_list,
            "page_obj": page_obj,
            "q": q,
        },
    )

@login_required
def cliente_create(request):
    # Para mostrar estadísticas en el panel lateral del formulario
    total_clientes = Cliente.objects.count()
    total_mascotas = Mascota.objects.count()

    if request.method == "POST":
        form = ClienteForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect("gestion_clientes:cliente_list")
    else:
        form = ClienteForm()

    return render(
        request,
        "gestion_clientes/cliente_form.html",
        {
            "form": form,
            "accion": "Crear",
            "total_clientes_dashboard": total_clientes,
            "total_mascotas_dashboard": total_mascotas,
        },
    )
@login_required
def cliente_update(request, pk):
    cliente = get_object_or_404(Cliente, pk=pk)

    total_clientes = Cliente.objects.count()
    total_mascotas = Mascota.objects.count()

    if request.method == "POST":
        form = ClienteForm(request.POST, instance=cliente)
        if form.is_valid():
            form.save()
            return redirect("gestion_clientes:cliente_list")
    else:
        form = ClienteForm(instance=cliente)

    return render(
        request,
        "gestion_clientes/cliente_form.html",
        {
            "form": form,
            "accion": "Editar",
            "total_clientes_dashboard": total_clientes,
            "total_mascotas_dashboard": total_mascotas,
        },
    )

@login_required
def cliente_delete(request, pk):
    cliente = get_object_or_404(Cliente, pk=pk)
    if request.method == "POST":
        cliente.delete()
        return redirect("gestion_clientes:cliente_list")
    return render(request, "gestion_clientes/cliente_confirm_delete.html", {"cliente": cliente})


# -------------------------------
# MASCOTAS (por cliente)
# -------------------------------
@login_required
def mascota_list_by_cliente(request, cliente_id):
    cliente = get_object_or_404(Cliente, pk=cliente_id)
    mascotas = cliente.mascotas.all().order_by("nombre")  # usa related_name si lo tienes
    return render(
        request,
        "gestion_clientes/mascota_list.html",
        {"cliente": cliente, "mascotas": mascotas},
    )


@login_required
def mascota_create_for_cliente(request, cliente_id):
    cliente = get_object_or_404(Cliente, pk=cliente_id)
    if request.method == "POST":
        form = MascotaForm(request.POST)
        if form.is_valid():
            mascota = form.save(commit=False)
            mascota.cliente = cliente
            mascota.save()
            return redirect("gestion_clientes:mascota_list_by_cliente", cliente_id=cliente.id)
    else:
        form = MascotaForm()
    return render(
        request,
        "gestion_clientes/mascota_form.html",
        {"form": form, "cliente": cliente, "accion": "Crear"},
    )


@login_required
def mascota_update_for_cliente(request, cliente_id, pk):
    cliente = get_object_or_404(Cliente, pk=cliente_id)
    mascota = get_object_or_404(Mascota, pk=pk, cliente=cliente)
    if request.method == "POST":
        form = MascotaForm(request.POST, instance=mascota)
        if form.is_valid():
            form.save()
            return redirect("gestion_clientes:mascota_list_by_cliente", cliente_id=cliente.id)
    else:
        form = MascotaForm(instance=mascota)
    return render(
        request,
        "gestion_clientes/mascota_form.html",
        {"form": form, "cliente": cliente, "accion": "Editar"},
    )


@login_required
def mascota_delete_for_cliente(request, cliente_id, pk):
    cliente = get_object_or_404(Cliente, pk=cliente_id)
    mascota = get_object_or_404(Mascota, pk=pk, cliente=cliente)
    if request.method == "POST":
        mascota.delete()
        return redirect("gestion_clientes:mascota_list_by_cliente", cliente_id=cliente.id)
    return render(
        request,
        "gestion_clientes/mascota_confirm_delete.html",
        {"mascota": mascota, "cliente": cliente},
    )



@login_required
def mascota_list_global(request):
    qs = Mascota.objects.select_related("cliente").all().order_by("nombre")

    q = (request.GET.get("q") or "").strip()
    if q:
        qs = qs.filter(
            Q(nombre__icontains=q)
            | Q(raza__icontains=q)
            | Q(cliente__nombre__icontains=q)
        )

    paginator = Paginator(qs, 20)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(
        request,
        "gestion_clientes/mascota_list_global.html",
        {
            "mascotas": page_obj.object_list,
            "page_obj": page_obj,
            "q": q,
        },
    )


@login_required
def mascota_create_global(request):

    if request.method == "POST":
        form = MascotaForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect("gestion_clientes:mascota_list_global")
    else:
        form = MascotaForm()
    return render(
        request,
        "gestion_clientes/mascota_form.html",
        {"form": form, "cliente": None, "accion": "Crear"},
    )
@login_required
def historial_mascota(request, mascota_id):
    mascota = get_object_or_404(Mascota, pk=mascota_id)
    # gracias al related_name="consultas" en el modelo
    consultas = mascota.consultas.all().order_by("-fecha", "-id")

    return render(
        request,
        "gestion_clientes/historial_mascota.html",
        {
            "mascota": mascota,
            "consultas": consultas,
        },
    )

@login_required
def nueva_consulta(request, mascota_id):
    mascota = get_object_or_404(Mascota, pk=mascota_id)

    if request.method == "POST":
        form = ConsultaForm(request.POST)
        if form.is_valid():
            consulta = form.save(commit=False)
            consulta.mascota = mascota
            # 👇 por si acaso, asignamos estado inicial
            if not consulta.estado:
                consulta.estado = "PENDIENTE"
            consulta.save()
            return redirect("gestion_clientes:historial_mascota", mascota_id=mascota.id)
        else:
            print("ERRORES DEL FORM:", form.errors)
    else:
        form = ConsultaForm()

    return render(
        request,
        "gestion_clientes/consulta_form.html",
        {"form": form, "mascota": mascota},
    )
