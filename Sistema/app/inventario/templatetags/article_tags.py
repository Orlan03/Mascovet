from django import template
from app.inventario.models import Articulo  # Ajusta según tu estructura de proyecto
register = template.Library()

@register.filter
def article_name(article_id):
    try:
        art = Articulo.objects.get(pk=article_id)
        return art.nombre
    except Articulo.DoesNotExist:
        return ""
