from django.contrib.sitemaps import Sitemap
from django.urls import reverse
from .models import ProgramAntrenament


class ProgramSitemap(Sitemap):
    changefreq = "weekly"
    priority = 0.8

    def items(self):
        return ProgramAntrenament.objects.filter(disponibil=True)

    def lastmod(self, obj):
        return obj.data_adaugare


class VederiStaticeSitemap(Sitemap):
    changefreq = "monthly"
    priority = 0.5

    def items(self):
        return ['index', 'despre', 'produse', 'contact']

    def location(self, item):
        return reverse(item)
