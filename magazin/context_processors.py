from django.conf import settings
from .models import Categorie

def date_firma(request):
    return {
        'firma': settings.DATE_FIRMA,
        'ip_utilizator': getattr(request, 'ip', 'IP Necunoscut')
    }

def categorii_meniu(request):
    return {
        'categorii_meniu': Categorie.objects.filter(programantrenament__isnull=False).distinct()
    }