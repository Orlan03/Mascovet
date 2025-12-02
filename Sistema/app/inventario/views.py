# app/inventario/views.py
from decimal import Decimal


from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q, Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_GET, require_http_methods
from django.middleware.csrf import get_token
from django.views.decorators.csrf import ensure_csrf_cookie
from django.db.models.deletion import ProtectedError
from .forms import *
from .models import Articulo, Grupo, MovimientoCabecera

from django.contrib.auth.decorators import login_required
# ========= Helpers =========
def _wants_json(request):
    return (
        request.headers.get("x-requested-with") == "XMLHttpRequest"
        or "application/json" in (request.headers.get("accept") or "")
    )


# ========== DASHBOARD ==========
@login_required
def inventario_dashboard(request):
    return render(request, "inventario/dashboard.html")


# ========== GRUPOS ==========
@login_required
def grupo_list(request):
    grupos = Grupo.objects.all()
    return render(request, "inventario/grupo_list.html", {"grupos": grupos})


@login_required
def grupo_create(request):
    if request.method == "POST":
        form = GrupoForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect("inventario:grupo_list")
    else:
        form = GrupoForm()
    return render(request, "inventario/grupo_form.html", {"form": form})


@login_required
def grupo_update(request, pk):
    grupo = get_object_or_404(Grupo, pk=pk)
    if request.method == "POST":
        form = GrupoForm(request.POST, instance=grupo)
        if form.is_valid():
            form.save()
            return redirect("inventario:grupo_list")
    else:
        form = GrupoForm(instance=grupo)
    return render(request, "inventario/grupo_form.html", {"form": form, "grupo": grupo})


@login_required
def grupo_delete(request, pk):
    grupo = get_object_or_404(Grupo, pk=pk)
    if request.method == "POST":
        grupo.delete()
        return redirect("inventario:grupo_list")
    return render(request, "inventario/grupo_confirm_delete.html", {"grupo": grupo})


# ========== ARTÍCULOS ==========
@login_required
@ensure_csrf_cookie
def articulo_list(request):
    # Construcción del queryset (filtra primero, ordena al final)
    qs = (
        Articulo.objects
        .select_related("grupo")
        .filter(activo=True)          # ← quítala si aún no agregas el campo 'activo'
        .order_by("nombre")
    )

    q = (request.GET.get("q") or "").strip()
    grupo_id = request.GET.get("grupo") or ""

    if q:
        qs = qs.filter(
            Q(nombre__icontains=q)
            | Q(descripcion__icontains=q)
            | Q(codigo__icontains=q)
        )
    if grupo_id:
        qs = qs.filter(grupo_id=grupo_id)

    paginator = Paginator(qs, 20)
    page_obj = paginator.get_page(request.GET.get("page"))

    ctx = {
        "articulos": page_obj.object_list,
        "page_obj": page_obj,
        "is_paginated": page_obj.has_other_pages(),
        "grupos": Grupo.objects.all(),
        "q": q,
        "grupo_selected": grupo_id,
    }
    return render(request, "inventario/articulo_list.html", ctx)



@login_required
def articulo_create(request):
    if request.method == "POST":
        form = ArticuloForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect("inventario:articulo_list")
    else:
        form = ArticuloForm()
    return render(request, "inventario/articulo_form.html", {"form": form})


@login_required
def articulo_update(request, pk):
    articulo = get_object_or_404(Articulo, pk=pk)
    if request.method == "POST":
        form = ArticuloForm(request.POST, instance=articulo)
        if form.is_valid():
            form.save()
            return redirect("inventario:articulo_list")
    else:
        form = ArticuloForm(instance=articulo)
    return render(request, "inventario/articulo_form.html", {"form": form, "articulo": articulo})


from django.db.models.deletion import ProtectedError

@login_required
@require_http_methods(["GET", "POST", "DELETE"])
def articulo_delete(request, pk):
    articulo = get_object_or_404(Articulo, pk=pk)
    if request.method in ("POST", "DELETE"):
        # Borrado lógico
        articulo.activo = False
        articulo.save(update_fields=["activo"])
        if _wants_json(request):
            return JsonResponse({"ok": True, "soft_deleted": True})
        return redirect("inventario:articulo_list")

    get_token(request)
    return render(request, "inventario/articulo_confirm_delete.html", {"articulo": articulo})


from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import JsonResponse
from django.urls import reverse

@login_required
def articulo_search(request):
    q = (request.GET.get("q") or "").strip()
    grupo = request.GET.get("grupo")

    qs = (Articulo.objects
          .select_related("grupo")
          .filter(activo=True)
          .order_by("nombre"))

    if q:
        qs = qs.filter(
            Q(nombre__icontains=q) |
            Q(descripcion__icontains=q) |
            Q(codigo__icontains=q)
        )
    if grupo:
        qs = qs.filter(grupo_id=grupo)

    qs = qs[:50]

    results = [{
        "id": a.pk,
        "codigo": a.codigo or "",
        "nombre": a.nombre or "",
        "descripcion": a.descripcion or "",
        "unidad": a.unidad or "",
        "grupo": a.grupo.nombre if a.grupo_id else "",
        "precio": float(a.precio or 0),
        "precio_venta": float(a.precio_venta or 0),
        "tiene_iva": bool(a.tiene_iva),
        "stock": float(a.stock or 0),
        "edit_url": reverse("inventario:articulo_update", args=[a.pk]),
        "delete_url": reverse("inventario:articulo_delete", args=[a.pk]),
    } for a in qs]

    return JsonResponse({"results": results})


# ========== MOVIMIENTOS ==========
@login_required
def movimiento_create(request):
    if request.method == "POST":
        cabecera_form = MovimientoCabeceraForm(request.POST)
        detalle_formset = MovimientoDetalleFormSet(request.POST, prefix="detalles")

        if cabecera_form.is_valid() and detalle_formset.is_valid():
            with transaction.atomic():
                cabecera = cabecera_form.save(commit=False)
                cabecera.save()

                total_general = Decimal("0.00")
                detalles = detalle_formset.save(commit=False)

                for det in detalles:
                    det.cabecera = cabecera
                    cantidad = det.cantidad or Decimal("0.00")
                    precio = det.precio or Decimal("0.00")
                    det.subtotal = cantidad * precio
                    det.save()
                    total_general += det.subtotal

                    if cabecera.tipo == "INGRESOS":
                        det.articulo.stock += cantidad
                    else:
                        if det.articulo.stock < cantidad:
                            raise ValueError(
                                f"El artículo {det.articulo.nombre} no tiene stock suficiente."
                            )
                        det.articulo.stock -= cantidad
                    det.articulo.save()

                if hasattr(cabecera, "total"):
                    cabecera.total = total_general
                cabecera.save()

            return redirect("inventario:movimiento_success")
    else:
        cabecera_form = MovimientoCabeceraForm()
        detalle_formset = MovimientoDetalleFormSet(prefix="detalles")

    return render(
        request,
        "inventario/movimiento_form.html",
        {"cabecera_form": cabecera_form, "detalle_formset": detalle_formset},
    )


@login_required
def movimiento_success(request):
    return render(request, "inventario/movimiento_success.html")


@login_required
def movimiento_historial(request):
    qs = (
        MovimientoCabecera.objects.order_by("-fecha")
        .annotate(total=Sum("detalles__subtotal"))
        .prefetch_related("detalles__articulo")
    )

    tipo = (request.GET.get("tipo") or "").upper()
    desde = request.GET.get("desde", "")
    hasta = request.GET.get("hasta", "")
    q = (request.GET.get("q") or "").strip()

    if tipo in ("INGRESOS", "EGRESOS"):
        qs = qs.filter(tipo=tipo)
    if desde:
        qs = qs.filter(fecha__date__gte=desde)
    if hasta:
        qs = qs.filter(fecha__date__lte=hasta)
    if q:
        qs = qs.filter(
            Q(numero__icontains=q)
            | Q(observaciones__icontains=q)
            | Q(detalles__articulo__nombre__icontains=q)
            | Q(detalles__articulo__codigo__icontains=q)
        ).distinct()

    paginator = Paginator(qs, 20)
    page_obj = paginator.get_page(request.GET.get("page"))

    ctx = {
        "page_obj": page_obj,
        "movimientos": page_obj.object_list,
        "is_paginated": page_obj.has_other_pages(),
        "tipo": tipo,
        "desde": desde,
        "hasta": hasta,
        "q": q,
    }
    return render(request, "inventario/movimiento_historial.html", ctx)


@login_required
def movimiento_update(request, pk):
    movimiento = get_object_or_404(MovimientoCabecera, pk=pk)
    detalles_anteriores = list(movimiento.detalles.all())

    if request.method == "POST":
        cabecera_form = MovimientoCabeceraForm(request.POST, instance=movimiento)
        detalle_formset = MovimientoDetalleFormSet(
            request.POST, instance=movimiento, prefix="detalles"
        )

        if cabecera_form.is_valid() and detalle_formset.is_valid():
            with transaction.atomic():
                for det in detalles_anteriores:
                    if movimiento.tipo == "INGRESOS":
                        det.articulo.stock -= det.cantidad
                    else:
                        det.articulo.stock += det.cantidad
                    det.articulo.save()

                cabecera = cabecera_form.save()
                nuevos_detalles = detalle_formset.save(commit=False)

                for det in detalle_formset.deleted_objects:
                    det.delete()

                total_general = Decimal("0.00")
                for det in nuevos_detalles:
                    det.cabecera = cabecera
                    det.subtotal = (det.cantidad or Decimal("0.00")) * (
                        det.precio or Decimal("0.00")
                    )
                    det.save()
                    total_general += det.subtotal

                    if cabecera.tipo == "INGRESOS":
                        det.articulo.stock += det.cantidad
                    else:
                        if det.articulo.stock < det.cantidad:
                            raise ValueError(
                                f"El artículo {det.articulo.nombre} no tiene stock suficiente."
                            )
                        det.articulo.stock -= det.cantidad
                    det.articulo.save()

                if hasattr(cabecera, "total"):
                    cabecera.total = total_general
                cabecera.save()

            return redirect("inventario:movimiento_success")
    else:
        cabecera_form = MovimientoCabeceraForm(instance=movimiento)
        detalle_formset = MovimientoDetalleFormSet(
            instance=movimiento, prefix="detalles"
        )

    return render(
        request,
        "inventario/movimiento_form.html",
        {"cabecera_form": cabecera_form, "detalle_formset": detalle_formset},
    )


@login_required
@require_http_methods(["GET", "POST", "DELETE"])
def movimiento_delete(request, pk):
    movimiento = get_object_or_404(MovimientoCabecera, pk=pk)

    if request.method in ("POST", "DELETE"):
        try:
            with transaction.atomic():
                for det in movimiento.detalles.all():
                    if movimiento.tipo == "INGRESOS":
                        det.articulo.stock -= det.cantidad
                    else:
                        det.articulo.stock += det.cantidad
                    det.articulo.save()
                movimiento.delete()

            if _wants_json(request):
                return JsonResponse({"ok": True})
            return redirect("inventario:movimiento_historial")
        except Exception as e:
            if _wants_json(request):
                return JsonResponse({"ok": False, "error": str(e)}, status=400)
            raise

    get_token(request)
    return render(request, "inventario/movimiento_confirm_delete.html", {"movimiento": movimiento})


@login_required
def movimiento_detail(request, pk):
    mov = get_object_or_404(
        MovimientoCabecera.objects.prefetch_related("detalles__articulo"),
        pk=pk,
    )
    total = mov.detalles.aggregate(t=Sum("subtotal"))["t"] or Decimal("0.00")
    return render(
        request,
        "inventario/movimiento_detail.html",
        {"movimiento": mov, "total": total},
    )


# ========== APIs ==========
@login_required
def articulo_catalogo_api(request):
    q = (request.GET.get("q") or "").strip()
    grupo_id = request.GET.get("grupo")
    page = int(request.GET.get("page", 1))
    page_size = int(request.GET.get("page_size", 10))

    qs = Articulo.objects.select_related("grupo").all().order_by("nombre")
    if q:
        qs = qs.filter(
            Q(nombre__icontains=q)
            | Q(descripcion__icontains=q)
            | Q(codigo__icontains=q)
        )
    if grupo_id:
        qs = qs.filter(grupo_id=grupo_id)

    paginator = Paginator(qs, page_size)
    page_obj = paginator.get_page(page)

    results = [
        {
            "id": a.id,
            "codigo": a.codigo or "",
            "nombre": a.nombre or "",
            "descripcion": a.descripcion or "",
            "grupo": a.grupo.nombre if a.grupo_id else "",
            "stock": float(a.stock or 0),
            "precio": float(a.precio or 0),
            "pvp": float(a.precio_venta or 0),
            "iva": bool(a.tiene_iva),
        }
        for a in page_obj.object_list
    ]

    return JsonResponse(
        {
            "results": results,
            "page": page_obj.number,
            "num_pages": paginator.num_pages,
            "count": paginator.count,
        }
    )


@login_required
def movimiento_historial_api(request):
    qs = (
        MovimientoCabecera.objects.order_by("-fecha")
        .annotate(total=Sum("detalles__subtotal"))
        .prefetch_related("detalles__articulo")
    )

    tipo = (request.GET.get("tipo") or "").upper()
    desde = request.GET.get("desde") or ""
    hasta = request.GET.get("hasta") or ""
    q = (request.GET.get("q") or "").strip()

    if tipo in ("INGRESOS", "EGRESOS"):
        qs = qs.filter(tipo=tipo)
    if desde:
        qs = qs.filter(fecha__date__gte=desde)
    if hasta:
        qs = qs.filter(fecha__date__lte=hasta)
    if q:
        qs = qs.filter(
            Q(numero__icontains=q)
            | Q(observaciones__icontains=q)
            | Q(detalles__articulo__nombre__icontains=q)
            | Q(detalles__articulo__codigo__icontains=q)
        ).distinct()

    page = int(request.GET.get("page", 1))
    page_size = int(request.GET.get("page_size", 20))
    paginator = Paginator(qs, page_size)
    page_obj = paginator.get_page(page)

    def row(m):
        fecha_str = m.fecha.strftime("%Y-%m-%d") if hasattr(m.fecha, "strftime") else ""
        return {
            "id": m.id,
            "numero": m.numero or "",
            "tipo": m.tipo,
            "fecha": fecha_str,
            "observaciones": m.observaciones or "",
            "total": float(m.total or 0),
        }

    data = [row(m) for m in page_obj.object_list]
    return JsonResponse(
        {
            "results": data,
            "page": page_obj.number,
            "num_pages": paginator.num_pages,
            "count": paginator.count,
        }
    )
