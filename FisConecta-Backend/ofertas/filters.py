import django_filters

from .models import Oferta


class OfertaFilter(django_filters.FilterSet):
    """?area=datos-e-ia&modalidad=remoto&ubicacion=lima&estado=activa"""

    area = django_filters.CharFilter(field_name="area__slug")
    ubicacion = django_filters.CharFilter(field_name="ubicacion", lookup_expr="icontains")
    empresa = django_filters.NumberFilter(field_name="empresa_id")
    cierra_antes_de = django_filters.DateFilter(field_name="fecha_limite", lookup_expr="lte")

    class Meta:
        model = Oferta
        fields = ["area", "modalidad", "tipo", "ubicacion", "empresa", "estado", "cierra_antes_de"]