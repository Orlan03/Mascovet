from django.shortcuts import render, redirect, get_object_or_404
from django.db import transaction
from django.http import JsonResponse
from django.db.models.functions import TruncDay, TruncMonth
from datetime import datetime, timedelta

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from itertools import zip_longest
from django.contrib import messages
from collections import OrderedDict
from app.gestion_clientes.models import Cliente
from app.inventario.models import Articulo
from .models import NotaVenta, DetalleNota, DeudaCliente
from .forms import  *
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic import DetailView
from django.db import transaction

from .models import Factura
from .forms import FacturaForm, DetalleFacturaFormSet
from django.db.models.functions import Coalesce
from django.utils.dateparse import parse_date
from .models import Abono
from decimal import Decimal
from django.db.models import Sum, Q, Value, DecimalField
IVA_RATE = Decimal('0.15')


from decimal import Decimal
from django.utils import timezone
from django.db.models import Sum
from django.shortcuts import render

from .models import NotaVenta, Factura, DeudaCliente


def ventas_dashboard(request):
    hoy = timezone.localdate()
    primer_dia_mes = hoy.replace(day=1)
    total_hoy = Decimal('0.00')

    # Notas de venta de hoy
    notas_hoy_qs = NotaVenta.objects.filter(fecha=hoy).prefetch_related('detalles')
    for nota in notas_hoy_qs:
        for det in nota.detalles.all():
            total_hoy += det.subtotal

    # Facturas de hoy
    facturas_hoy_qs = Factura.objects.filter(fecha=hoy).prefetch_related('detalles')
    for fac in facturas_hoy_qs:
        for det in fac.detalles.all():
            total_hoy += det.subtotal

    notas_mes_qs = NotaVenta.objects.filter(fecha__gte=primer_dia_mes, fecha__lte=hoy)
    facturas_mes_qs = Factura.objects.filter(fecha__gte=primer_dia_mes, fecha__lte=hoy)

    total_mes_notas = notas_mes_qs.aggregate(total=Sum('total'))['total'] or Decimal('0.00')
    total_mes_facturas = facturas_mes_qs.aggregate(total=Sum('total'))['total'] or Decimal('0.00')
    total_mes = total_mes_notas + total_mes_facturas

    total_credito_pendiente = (
        DeudaCliente.objects.aggregate(saldo=Sum('saldo'))['saldo']
        or Decimal('0.00')
    )

    notas_hoy = notas_hoy_qs.count()

    context = {
        "total_hoy": total_hoy,
        "total_mes": total_mes,
        "total_credito_pendiente": total_credito_pendiente,
        "notas_hoy": notas_hoy,
    }
    return render(request, "ventas/dashboard.html", context)

@login_required
def nueva_nota(request):
    # Solo renderiza el formulario “bonito” para agregar productos.
    return render(request, 'ventas/nota_form.html')

@login_required
def guardar_venta(request):
    # 0) Método
    if request.method != 'POST':
        messages.error(request, "Método no permitido.")
        return redirect('ventas:nueva_nota')

    try:
        # 1) Cliente y datos básicos
        cliente_id  = request.POST.get('cliente')
        forma_pago  = request.POST.get('forma_pago', 'CONTADO')
        observacion = request.POST.get('observacion', '')

        if not cliente_id:
            messages.error(request, "Debe seleccionar un cliente.")
            return redirect('ventas:nueva_nota')

        cliente = get_object_or_404(Cliente, pk=cliente_id)

        # 2) Listas de productos (names EXACTOS del form)
        ids        = request.POST.getlist('producto_id')
        codigos    = request.POST.getlist('producto_codigo')
        cantidades = request.POST.getlist('cantidad')
        precios    = request.POST.getlist('precio')

        if not (ids or codigos):
            messages.error(request, "Agregue al menos un producto.")
            return redirect('ventas:nueva_nota')

        # 3) Transacción
        with transaction.atomic():
            nota = NotaVenta.objects.create(
                cliente=cliente,
                observacion=observacion,
                subtotal=Decimal('0.00'),
                iva=Decimal('0.00'),
                total=Decimal('0.00'),
                forma_pago=forma_pago,
            )

            subtotal_sin_iva = Decimal('0.00')
            subtotal_con_iva = Decimal('0.00')
            filas_validas = 0
            errores_stock = []

            for prod_id, codigo, cant_str, prec_str in zip_longest(
                ids, codigos, cantidades, precios, fillvalue=''
            ):
                try:
                    # Bloqueo de fila de inventario
                    if prod_id:
                        producto = Articulo.objects.select_for_update().get(pk=int(prod_id))
                    elif codigo:
                        producto = Articulo.objects.select_for_update().get(codigo=codigo)
                    else:
                        continue

                    cantidad = Decimal(str(cant_str or '0'))
                    precio   = Decimal(str(prec_str or '0'))
                    if cantidad <= 0 or precio < 0:
                        continue

                    stock_disp = Decimal(str(producto.stock or 0))
                    if cantidad > stock_disp:
                        errores_stock.append(
                            f"{producto.codigo} - {producto.nombre}: solicitado {cantidad}, disponible {stock_disp}"
                        )
                        continue

                except (Articulo.DoesNotExist, ValueError, InvalidOperation):
                    continue

                filas_validas += 1
                subtotal_linea = (cantidad * precio).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

                if getattr(producto, 'tiene_iva', False):
                    subtotal_con_iva += subtotal_linea
                else:
                    subtotal_sin_iva += subtotal_linea

                DetalleNota.objects.create(
                    nota=nota,
                    producto=producto,
                    cantidad=cantidad,
                    precio_unitario=precio,
                    subtotal=subtotal_linea,
                )

                # Descuento de stock seguro
                producto.stock = (stock_disp - cantidad)
                producto.save(update_fields=["stock"])

            # 4) Validaciones post-bucle
            if errores_stock:
                nota.delete()
                messages.error(request, "Stock insuficiente en:\n" + "\n".join(errores_stock))
                return redirect('ventas:nueva_nota')

            if filas_validas == 0:
                nota.delete()
                messages.error(request, "No se recibieron productos válidos. Revisa cantidades/precios.")
                return redirect('ventas:nueva_nota')

            # 5) Totales + deuda si aplica
            nota.subtotal = (subtotal_sin_iva + subtotal_con_iva).quantize(Decimal('0.01'))
            nota.iva      = (subtotal_con_iva * IVA_RATE).quantize(Decimal('0.01'))
            nota.total    = (nota.subtotal + nota.iva).quantize(Decimal('0.01'))
            nota.save()

            if nota.forma_pago == 'CREDITO':
                DeudaCliente.objects.create(
                    cliente=cliente,
                    nota=nota,
                    total=nota.total,
                    saldo=nota.total
                )

        # 6) Éxito → Detalle
        return redirect('ventas:detalle_nota', numero=nota.numero)

    except Exception as e:
        # Log simple en consola (opcional: usar logging)
        print("ERROR guardar_venta:", repr(e))
        messages.error(request, f"Ocurrió un error al guardar la nota: {e}")
        return redirect('ventas:nueva_nota')

    return redirect('ventas:nueva_nota')
def buscar_clientes(request):
    term = request.GET.get('term', '')
    qs = Cliente.objects.filter(Q(nombre__icontains=term) | Q(cedula__icontains=term))[:10]
    resultados = [{
        'id': c.id,
        'label': f"{c.nombre} {c.apellido}",
        'value': f"{c.nombre} {c.apellido}",
        'cedula': c.cedula,
        'direccion': c.direccion,
        'telefono': c.telefono,
        'correo': c.email
    } for c in qs]
    return JsonResponse(resultados, safe=False)


def buscar_productos(request):
    term = request.GET.get('term', '')
    productos = Articulo.objects.filter(nombre__icontains=term)[:10]
    data = [{
        'id': p.pk,
        'label': p.nombre,
        'value': p.nombre,
        'codigo': p.codigo,
        'precio': str(p.precio_venta),
        'tiene_iva': p.tiene_iva,
        'stock': int(p.stock or 0),
    } for p in productos]
    return JsonResponse(data, safe=False)


def detalle_nota_venta(request, numero):
    nota = get_object_or_404(NotaVenta, numero=numero)
    detalles = nota.detalles.select_related('producto').all()
    return render(request, 'ventas/nota_detalle.html', {'nota': nota, 'detalles': detalles})

def listar_deudas(request):
    """
    Lista de deudas agrupadas por cliente.
    Soporta deudas originadas en:
      - Nota de Venta
      - Factura
    """
    deudas = (
        DeudaCliente.objects
        .select_related('cliente', 'nota', 'factura')
        .order_by('cliente__nombre', 'cliente__apellido', 'fecha')
    )

    grupos_dict = {}

    for d in deudas:
        c = d.cliente
        gid = c.id

        if gid not in grupos_dict:
            grupos_dict[gid] = {
                "cliente": c,
                "total_sum": Decimal("0.00"),
                "saldo_sum": Decimal("0.00"),
                "documentos": [],   # notas + facturas
            }

        g = grupos_dict[gid]
        g["total_sum"] += d.total
        g["saldo_sum"] += d.saldo

        # ------- ORIGEN DEL DOCUMENTO -------
        if d.nota is not None:
            doc_tipo = "Nota de venta"
            doc_num  = d.nota.numero
            fecha    = d.nota.fecha
            manager  = getattr(d.nota, "detalles", None)
            nota_id = d.nota.id
            factura_id = None
            es_factura = False
        elif d.factura is not None:
            doc_tipo = "Factura"
            doc_num  = d.factura.numero
            fecha    = d.factura.fecha
            manager  = getattr(d.factura, "detalles", None)
            nota_id = None
            factura_id = d.factura.id
            es_factura = True
        else:
            doc_tipo = "Documento"
            doc_num  = "-"
            fecha    = d.fecha
            manager  = None
            nota_id = None
            factura_id = None
            es_factura = False

        # ------- DETALLES (PRODUCTOS) -------
        detalles_src = []
        if manager is not None and hasattr(manager, "all"):
            # Solo llamamos .all() si realmente es un manager
            detalles_src = manager.all()

        detalles_list = []
        for det in detalles_src:
            detalles_list.append({
                "producto": det.producto,
                "cantidad": det.cantidad,
                "precio_unitario": det.precio_unitario,
                "subtotal": det.subtotal,
            })

        # ------- AGREGAR DOCUMENTO AL GRUPO -------
        g["documentos"].append({
            "tipo": doc_tipo,
            "numero": doc_num,
            "fecha": fecha,
            "total": d.total,
            "saldo": d.saldo,
            "detalles": detalles_list,
            "deuda_id": d.id,
            "es_factura": es_factura,
            "nota_id": nota_id,
            "factura_id": factura_id,
        })

    grupos = list(grupos_dict.values())

    return render(request, "ventas/listar_deudas.html", {
        "grupos": grupos,
    })


@login_required

def registrar_abono(request, deuda_id):
    deuda = get_object_or_404(DeudaCliente, pk=deuda_id)
    abonos = deuda.abonos.all().order_by('-fecha')

    if request.method == 'POST':
        form = AbonoForm(request.POST)
        if form.is_valid():
            abono = form.save(commit=False)
            abono.deuda = deuda
            abono.save()
            return redirect('ventas:registrar_abono', deuda_id=deuda.id)
    else:
        form = AbonoForm()

    # ➕ AÑADE ESTO: clases/attrs de los inputs desde la vista
    form.fields['observacion'].widget.attrs.update({
        'class': 'form-control',
        'placeholder': 'Ej. pago en efectivo'
    })
    form.fields['valor'].widget.attrs.update({
        'class': 'form-control',
        'step': '0.01',
        'min': '0.01'
    })

    # métricas para la barra y textos
    pagado = deuda.total - deuda.saldo
    progreso_pct = float(pagado / deuda.total * 100) if deuda.total else 0.0

    return render(request, 'ventas/registrar_abono.html', {
        'deuda': deuda,
        'form': form,
        'abonos': abonos,
        'pagado': pagado,
        'progreso_pct': progreso_pct,
    })

@login_required
def historial_ventas_cliente(request, cliente_id):
    cliente = get_object_or_404(Cliente, pk=cliente_id)
    ventas = NotaVenta.objects.filter(cliente=cliente).order_by('-fecha')
    return render(request, 'ventas/historial_ventas.html', {
        'cliente': cliente,
        'ventas': ventas
    })


def buscar_clientes_historial(request):
    term = request.GET.get('term', '')
    clientes = Cliente.objects.filter(Q(nombre__icontains=term) | Q(cedula__icontains=term))[:10]
    resultados = [{
        'id': c.id,
        'label': f"{c.nombre} {c.apellido} - {c.cedula}",
        'value': f"{c.nombre} {c.apellido}",
    } for c in clientes]
    return JsonResponse(resultados, safe=False)


@login_required
def reporte_ventas(request):
    hoy = datetime.today().date()
    hace_30 = hoy - timedelta(days=29)
    hace_365 = hoy - timedelta(days=365)

    qs_dia = (NotaVenta.objects
              .filter(fecha__gte=hace_30)
              .annotate(dia=TruncDay('fecha'))
              .values('dia').annotate(total=Sum('total')).order_by('dia'))

    qs_mes = (NotaVenta.objects
              .filter(fecha__gte=hace_365)
              .annotate(mes=TruncMonth('fecha'))
              .values('mes').annotate(total=Sum('total')).order_by('mes'))

    ventas_dia = [(v['dia'].strftime('%d/%m'), float(v['total'])) for v in qs_dia]
    ventas_mes = [(v['mes'].strftime('%m/%Y'), float(v['total'])) for v in qs_mes]

    return render(request, 'ventas/reporte_ventas.html', {
        'ventas_dia': ventas_dia,
        'ventas_mes': ventas_mes,
        'total_ventas_dia': sum(t for _, t in ventas_dia),
        'total_ventas_mes': sum(t for _, t in ventas_mes),
    })
@login_required
def historial_abonos(request):
    q = request.GET.get('q', '').strip()
    desde = request.GET.get('desde', '').strip()
    hasta = request.GET.get('hasta', '').strip()

    abonos = (
        Abono.objects
        .select_related('deuda', 'deuda__cliente', 'deuda__nota')
        .order_by('-fecha', '-id')
    )

    if q:
        abonos = abonos.filter(
            Q(deuda__cliente__nombre__icontains=q) |
            Q(deuda__cliente__apellido__icontains=q) |
            Q(deuda__cliente__cedula__icontains=q)
        )

    if desde:
        d = parse_date(desde)
        if d:
            abonos = abonos.filter(fecha__gte=d)
    if hasta:
        h = parse_date(hasta)
        if h:
            abonos = abonos.filter(fecha__lte=h)

    # 👉 Usa Value(Decimal(...), output_field=DecimalField(...)) para evitar el FieldError
    zero_dec = Value(Decimal('0.00'), output_field=DecimalField(max_digits=12, decimal_places=2))

    total_abonos = abonos.aggregate(
        total=Coalesce(Sum('valor'), zero_dec)
    )['total']

    total_registros = abonos.count()

    por_cliente = (
        abonos
        .values('deuda__cliente__id',
                'deuda__cliente__nombre',
                'deuda__cliente__apellido',
                'deuda__cliente__cedula')
        .annotate(total=Coalesce(Sum('valor'), zero_dec))
        .order_by('-total')
    )

    context = {
        'abonos': abonos,
        'total_abonos': total_abonos,
        'total_registros': total_registros,
        'por_cliente': por_cliente,
        'q': q,
        'desde': desde,
        'hasta': hasta,
    }
    return render(request, 'ventas/historial_abonos.html', context)
def crear_factura(request):
    """
    Solo muestra el formulario de factura (usa el mismo diseño que Nota de Venta).
    El guardado real se hace en guardar_factura.
    """
    return render(request, "ventas/factura_form.html")


def detalle_factura(request, pk):
    factura = get_object_or_404(Factura, pk=pk)
    return render(request, "ventas/factura_detalle.html", {"factura": factura})

def guardar_factura(request):
    """
    Recibe el POST desde factura_form.html y crea la Factura + DetalleFactura.
    Además:
      - Descuenta stock de Articulo
      - Si forma_pago == 'CREDITO', crea una DeudaCliente ligada a la factura
    """
    if request.method != "POST":
        return redirect("ventas:nueva_factura")

    cliente_id = request.POST.get("cliente")
    observacion = request.POST.get("observacion", "").strip()
    forma_pago = request.POST.get("forma_pago") or "CONTADO"

    productos_ids = request.POST.getlist("producto_id")
    cantidades = request.POST.getlist("cantidad")
    precios = request.POST.getlist("precio")
    tiene_ivas = request.POST.getlist("tiene_iva")

    if not cliente_id:
        return redirect("ventas:nueva_factura")

    if not productos_ids:
        return redirect("ventas:nueva_factura")

    cliente = get_object_or_404(Cliente, pk=cliente_id)

    IVA_RATE = Decimal("0.15")  # 15% (igual que en tu resumen de la pantalla)
    subtotal_sin_iva = Decimal("0.00")
    base_iva = Decimal("0.00")

    with transaction.atomic():
        # Creamos la factura (el número se genera en models.save())
        factura = Factura.objects.create(
            cliente=cliente,
            observacion=observacion,
            forma_pago=forma_pago,
        )

        # Recorremos las líneas
        for idx, prod_id in enumerate(productos_ids):
            if not prod_id:
                continue

            producto = get_object_or_404(Articulo, pk=prod_id)

            cant_str = cantidades[idx] if idx < len(cantidades) else "0"
            prec_str = precios[idx] if idx < len(precios) else "0"
            iva_str  = tiene_ivas[idx] if idx < len(tiene_ivas) else "0"

            try:
                cantidad = Decimal(cant_str or "0")
            except:
                cantidad = Decimal("0")

            try:
                precio_unitario = Decimal(prec_str or "0")
            except:
                precio_unitario = Decimal("0")

            if cantidad <= 0 or precio_unitario < 0:
                continue

            subtotal_linea = cantidad * precio_unitario
            tiene_iva = (iva_str == "1")

            # 🔻 Descontar stock del producto
            # (ajusta a tu lógica: aquí evitamos que se vaya a negativo)
            if producto.stock is not None:
                nuevo_stock = producto.stock - cantidad
                if nuevo_stock < 0:
                    nuevo_stock = 0
                producto.stock = nuevo_stock
                producto.save(update_fields=["stock"])

            # Crear detalle de factura
            DetalleFactura.objects.create(
                factura=factura,
                producto=producto,
                cantidad=cantidad,
                precio_unitario=precio_unitario,
            )

            # Acumular para totales
            if tiene_iva:
                base_iva += subtotal_linea
            else:
                subtotal_sin_iva += subtotal_linea

        # Calcular IVA y total
        iva = (base_iva * IVA_RATE).quantize(Decimal("0.01"))
        subtotal = subtotal_sin_iva + base_iva
        total = subtotal + iva

        factura.subtotal = subtotal
        factura.iva = iva
        factura.total = total
        factura.save()

        # 🔻 Si es CRÉDITO, registrar deuda
        if forma_pago == "CREDITO":
            DeudaCliente.objects.create(
                cliente=cliente,
                nota=None,          # aquí no hay nota, es factura
                factura=factura,
                total=total,
                saldo=total,
            )

    return redirect("ventas:detalle_factura", pk=factura.pk)
