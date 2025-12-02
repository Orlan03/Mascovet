# compras/views.py
import csv
from decimal import Decimal

import pandas as pd
from django.db import transaction
from django.db.models import Sum, F, Q
from django.http import JsonResponse, HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse_lazy, reverse
from django.views.generic import ListView, CreateView, UpdateView, View
from django.contrib.auth.decorators import login_required
from .models import Proveedor, OrdenCompra, AbonoCompra
from .forms import (
    ProveedorForm,
    OrdenCompraForm,
    DetalleOCFormSet,
    AbonoCompraForm,
)
from app.inventario.models import Articulo


# ======================================================================
# LISTA / EXPORT DE ÓRDENES
# ======================================================================
class OrdenCompraListView(ListView):
    model = OrdenCompra
    template_name = "compras/ordencompra_list.html"
    context_object_name = "ordenes"
    paginate_by = 10

    def get_estado_choices(self):
        return OrdenCompra.ESTADO_CHOICES

    def get_queryset(self):
        qs = super().get_queryset().select_related("proveedor")
        req = self.request.GET

        q = req.get("q", "").strip()
        if q:
            if q.isdigit():
                qs = qs.filter(id=q)
            else:
                qs = qs.filter(proveedor__nombre__icontains=q)

        estado = req.get("estado", "")
        if estado:
            qs = qs.filter(estado=estado)

        start = req.get("start_date", "")
        if start:
            qs = qs.filter(fecha__gte=start)

        end = req.get("end_date", "")
        if end:
            qs = qs.filter(fecha__lte=end)

        return qs.order_by("-fecha")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        qs = ctx["ordenes"]  # ya paginados

        ctx["total_general"] = sum(o.total for o in qs)
        ctx["saldo_general"] = sum(
            o.saldo for o in qs if o.forma_pago == OrdenCompra.CREDITO
        )
        return ctx


class OrdenCompraExportCSV(View):
    def get(self, request, *args, **kwargs):
        qs = OrdenCompra.objects.select_related("proveedor").all()
        req = request.GET

        # mismos filtros que la lista
        q = req.get("q", "").strip()
        if q:
            if q.isdigit():
                qs = qs.filter(id=q)
            else:
                qs = qs.filter(proveedor__nombre__icontains=q)

        estado = req.get("estado", "")
        if estado:
            qs = qs.filter(estado=estado)

        start = req.get("start_date", "")
        if start:
            qs = qs.filter(fecha__gte=start)

        end = req.get("end_date", "")
        if end:
            qs = qs.filter(fecha__lte=end)

        qs = qs.order_by("-fecha")

        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = (
            'attachment; filename="ordenes_compra.csv"'
        )
        writer = csv.writer(response)
        writer.writerow(
            ["ID", "Proveedor", "Fecha", "Total", "Pago", "Saldo", "Estado"]
        )
        for oc in qs:
            writer.writerow(
                [
                    oc.id,
                    oc.proveedor.nombre,
                    oc.fecha,
                    f"{oc.total:.2f}",
                    oc.get_forma_pago_display(),
                    f"{oc.saldo:.2f}",
                    oc.get_estado_display(),
                ]
            )
        return response


class OrdenCompraExportExcel(View):
    def get(self, request, *args, **kwargs):
        qs = OrdenCompra.objects.select_related("proveedor").all()
        req = request.GET

        q = req.get("q", "").strip()
        if q:
            if q.isdigit():
                qs = qs.filter(id=q)
            else:
                qs = qs.filter(proveedor__nombre__icontains=q)

        estado = req.get("estado", "")
        if estado:
            qs = qs.filter(estado=estado)

        start = req.get("start_date", "")
        if start:
            qs = qs.filter(fecha__gte=start)

        end = req.get("end_date", "")
        if end:
            qs = qs.filter(fecha__lte=end)

        qs = qs.order_by("-fecha")

        data = []
        for oc in qs:
            data.append(
                {
                    "ID": oc.id,
                    "Proveedor": oc.proveedor.nombre,
                    "Fecha": oc.fecha,
                    "Total": float(oc.total),
                    "Pago": oc.get_forma_pago_display(),
                    "Saldo": float(oc.saldo),
                    "Estado": oc.get_estado_display(),
                }
            )
        df = pd.DataFrame(data)
        response = HttpResponse(
            content_type=(
                "application/vnd.openxmlformats-officedocument."
                "spreadsheetml.sheet"
            )
        )
        response["Content-Disposition"] = (
            'attachment; filename="ordenes_compra.xlsx"'
        )
        with pd.ExcelWriter(response, engine="openpyxl") as writer:
            df.to_excel(writer, index=False, sheet_name="ÓrdenesCompra")
        return response


# ======================================================================
# CREAR / EDITAR ORDEN + ACTUALIZAR STOCK
# ======================================================================
@transaction.atomic
def ordencompra_create(request):
    """
    Crea OC + detalles y actualiza stock al alza.
    """
    orden = OrdenCompra()
    if request.method == "POST":
        form = OrdenCompraForm(request.POST)
        formset = DetalleOCFormSet(request.POST, instance=orden)

        if form.is_valid() and formset.is_valid():
            orden = form.save()
            formset.instance = orden
            detalles = formset.save()  # lista de DetalleOrdenCompra

            for det in detalles:
                if det.articulo_id:
                    Articulo.objects.filter(pk=det.articulo_id).update(
                        stock=F("stock") + det.cantidad
                    )

            return redirect("compras:ordencompra_list")
    else:
        form = OrdenCompraForm()
        formset = DetalleOCFormSet(instance=orden)

    return render(
        request,
        "compras/ordencompra_form.html",
        {"form": form, "formset": formset},
    )


@transaction.atomic
def ordencompra_update(request, pk):
    """
    Edita OC y reajusta stock:
      - resta lo que tenía antes
      - suma los nuevos valores
    """
    orden = get_object_or_404(OrdenCompra, pk=pk)

    if request.method == "POST":
        form = OrdenCompraForm(request.POST, instance=orden)
        formset = DetalleOCFormSet(request.POST, instance=orden)

        DetalleModel = formset.model
        fk_name = formset.fk.name
        detalles_originales = list(
            DetalleModel.objects.filter(**{fk_name: orden})
        )

        if form.is_valid() and formset.is_valid():
            # 1) revertir stock anterior
            for det in detalles_originales:
                if det.articulo_id:
                    Articulo.objects.filter(pk=det.articulo_id).update(
                        stock=F("stock") - det.cantidad
                    )

            # 2) guardar cambios y nuevos detalles
            orden = form.save()
            formset.instance = orden
            detalles_nuevos = formset.save()

            # 3) sumar stock con los nuevos valores
            for det in detalles_nuevos:
                if det.articulo_id:
                    Articulo.objects.filter(pk=det.articulo_id).update(
                        stock=F("stock") + det.cantidad
                    )

            return redirect("compras:ordencompra_detail", orden.pk)
    else:
        form = OrdenCompraForm(instance=orden)
        formset = DetalleOCFormSet(instance=orden)

    return render(
        request,
        "compras/ordencompra_form.html",
        {"form": form, "formset": formset},
    )


# ======================================================================
# DETALLE ORDEN + ABONOS DESDE LA MISMA PANTALLA
# ======================================================================
@transaction.atomic
def ordencompra_detail(request, pk):
    orden = get_object_or_404(OrdenCompra, pk=pk)
    abonos = orden.abonos.order_by("fecha", "id")

    # ⚠ antes usabas a.valor (no existe), ahora a.monto
    pagado = sum(a.monto for a in abonos) + orden.abono_inicial
    total = orden.total
    saldo = orden.saldo

    progreso_pct = 0
    if total > 0:
        progreso_pct = ((total - saldo) / total) * 100

    if request.method == "POST":
        form_abono = AbonoCompraForm(request.POST, orden=orden)
        if form_abono.is_valid():
            abono = form_abono.save(commit=False)
            abono.orden = orden
            abono.save()
            orden.recalcular_saldo()
            return redirect("compras:ordencompra_detail", pk=orden.pk)
    else:
        form_abono = AbonoCompraForm(orden=orden)

    ctx = {
        "orden": orden,
        "abonos": abonos,
        "form_abono": form_abono,
        "pagado": pagado,
        "progreso_pct": progreso_pct,
    }
    return render(request, "compras/ordencompra_detail.html", ctx)


# ======================================================================
# PROVEEDORES
# ======================================================================
class ProveedorListView(ListView):
    model = Proveedor
    template_name = "compras/proveedor_list.html"
    context_object_name = "proveedores"


class ProveedorCreateView(CreateView):
    model = Proveedor
    form_class = ProveedorForm
    template_name = "compras/proveedor_form.html"
    success_url = reverse_lazy("compras:proveedor_list")


class ProveedorUpdateView(UpdateView):
    model = Proveedor
    form_class = ProveedorForm
    template_name = "compras/proveedor_form.html"
    success_url = reverse_lazy("compras:proveedor_list")


def compras_dashboard(request):
    return render(request, "compras/dashboard.html")


# ======================================================================
# BUSCADORES AJAX
# ======================================================================
def buscar_proveedores(request):
    term = request.GET.get("term", "")
    qs = Proveedor.objects.filter(nombre__icontains=term)[:10]
    data = []
    for p in qs:
        data.append(
            {
                "id": p.pk,
                "label": p.nombre,
                "telefono": p.telefono,
                "email": p.email,
            }
        )
    return JsonResponse(data, safe=False)


def buscar_articulos(request):
    term = request.GET.get("term", "")
    qs = Articulo.objects.filter(nombre__icontains=term)[:10]
    results = []
    for art in qs:
        results.append(
            {
                "id": art.pk,
                "label": art.nombre,
                "precio": str(art.precio_venta),
            }
        )
    return JsonResponse(results, safe=False)


# ======================================================================
# LISTADO GLOBAL DE ABONOS
# ======================================================================
class AbonoCompraListView(ListView):
    model = AbonoCompra
    template_name = "compras/abono_list.html"
    context_object_name = "abonos"
    paginate_by = 20

    def get_queryset(self):
        qs = (
            AbonoCompra.objects
            .select_related("orden", "orden__proveedor")
            .order_by("-fecha", "-id")
        )
        req = self.request.GET

        q = req.get("q", "").strip()
        if q:
            qs = qs.filter(
                Q(orden__proveedor__nombre__icontains=q)
                | Q(orden__id__icontains=q)
            )

        prov = req.get("proveedor", "").strip()
        if prov:
            qs = qs.filter(orden__proveedor_id=prov)

        start = req.get("start_date", "")
        if start:
            qs = qs.filter(fecha__gte=start)

        end = req.get("end_date", "")
        if end:
            qs = qs.filter(fecha__lte=end)

        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        qs = ctx["abonos"]

        ctx["total_abonos"] = qs.aggregate(s=Sum("monto"))["s"] or Decimal("0.00")

        req = self.request.GET
        ctx["filtro_q"] = req.get("q", "")
        ctx["filtro_start"] = req.get("start_date", "")
        ctx["filtro_end"] = req.get("end_date", "")
        ctx["filtro_proveedor"] = req.get("proveedor", "")

        # Proveedores para el select de filtro y formulario
        ctx["proveedores"] = Proveedor.objects.order_by("nombre")

        # Form para registrar un abono desde la misma pantalla
        if "form_abono" not in ctx:
            ctx["form_abono"] = AbonoCompraForm()

        return ctx

    def post(self, request, *args, **kwargs):
        """
        Registrar un nuevo abono desde el mismo listado.
        """
        form = AbonoCompraForm(request.POST)
        if form.is_valid():
            abono = form.save()
            proveedor_id = abono.orden.proveedor_id
            url = reverse("compras:abono_list")
            return redirect(f"{url}?proveedor={proveedor_id}")

        # Si hay errores, recargamos la página con el form con errores
        self.object_list = self.get_queryset()
        context = self.get_context_data(form_abono=form)
        return self.render_to_response(context)


# ======================================================================
# API PARA CARGAR ÓRDENES POR PROVEEDOR (select dinámico en abonos)
# ======================================================================
def ordenes_por_proveedor_api(request):
    prov_id = request.GET.get("proveedor_id")
    qs = (
        OrdenCompra.objects
        .filter(
            proveedor_id=prov_id,
            forma_pago=OrdenCompra.CREDITO,
            saldo__gt=0,
        )
        .order_by("-fecha", "-id")
    )

    data = []
    for oc in qs:
        data.append(
            {
                "id": oc.id,
                "label": (
                    f"OC-{oc.id} · {oc.fecha.strftime('%d/%m/%Y')} · "
                    f"Saldo: {oc.saldo}"
                ),
                "saldo": str(oc.saldo),
            }
        )

    return JsonResponse(data, safe=False)
@login_required
def registrar_abono_compra(request, orden_id):
    orden = get_object_or_404(OrdenCompra, pk=orden_id)
    abonos = orden.abonos.order_by('-fecha', '-id')

    if request.method == 'POST':
        form = AbonoCompraForm(request.POST)
        if form.is_valid():
            abono = form.save(commit=False)
            abono.orden = orden

            # Validar que no se pase del saldo
            if abono.monto > orden.saldo:
                form.add_error('monto', 'El monto no puede ser mayor al saldo actual de la orden.')
            elif abono.monto <= Decimal('0'):
                form.add_error('monto', 'El monto debe ser mayor que 0.')
            else:
                abono.save()
                orden.recalcular_saldo()
                return redirect('compras:registrar_abono_compra', orden_id=orden.id)
    else:
        form = AbonoCompraForm()

    pagado = orden.total_abonado
    progreso_pct = 0
    if orden.total > 0:
        progreso_pct = (pagado / orden.total) * 100

    ctx = {
        'orden': orden,
        'abonos': abonos,
        'form': form,
        'pagado': pagado,
        'progreso_pct': progreso_pct,
    }
    return render(request, 'compras/registrar_abono.html', ctx)
