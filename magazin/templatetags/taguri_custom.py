from django import template
from magazin.models import ProgramAntrenament

register = template.Library()


@register.simple_tag
def nume_produse():
    nume = ProgramAntrenament.objects.values_list('nume', flat=True)
    return ", ".join(nume)
