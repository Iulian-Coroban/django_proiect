import csv
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.http import HttpResponse
from django.utils.html import format_html
from .models import (
    Categorie, Antrenor, Echipament, ProgramAntrenament, Recenzie,
    TipMesaj, Departament, TipMesajDepartament,
    Utilizator, Profil, Comanda, ElementComanda, Angajat,
    ListaFavorite, IntrebareProdus, RaspunsIntrebare,
)

admin.site.site_title = "HypertrophyLab Admin"
admin.site.site_header = "HypertrophyLab - Administrare"
admin.site.index_title = "Panou de administrare HypertrophyLab"
admin.site.site_url = '/'


@admin.register(Categorie)
class CategorieAdmin(admin.ModelAdmin):
    list_display = ('nume_categorie', 'culoare', 'slug')
    search_fields = ['nume_categorie', 'descriere']
    search_help_text = "cautati dupa numele sau descrierea categoriei."


@admin.register(Antrenor)
class AntrenorAdmin(admin.ModelAdmin):
    list_display = ('nume_complet', 'email', 'ani_experienta')
    search_fields = ['nume_complet', 'email']
    search_help_text = "cautati dupa numele complet sau email-ul antrenorului."


@admin.register(Echipament)
class EchipamentAdmin(admin.ModelAdmin):
    list_display = ('nume', 'material')
    search_fields = ['nume', 'material']
    search_help_text = "cautati dupa numele sau materialul echipamentului."


@admin.register(Recenzie)
class RecenzieAdmin(admin.ModelAdmin):
    list_display = ('program', 'rating', 'data_postare')
    search_fields = ['program__nume', 'comentariu']
    search_help_text = "cautati dupa numele programului sau textul comentariului."


@admin.register(ProgramAntrenament)
class ProgramAntrenamentAdmin(admin.ModelAdmin):
    list_display = (
        'nume',
        'pret_colorat',
        'categorie',
        'categorie_culoare',
        'antrenor_email',
        'dificultate',
        'disponibil',
    )
    list_filter = ('categorie', 'dificultate', 'disponibil')
    ordering = ('-pret',)
    list_per_page = 5
    search_fields = ['nume', 'categorie__nume_categorie']
    search_help_text = "cautati dupa numele programului sau numele categoriei."
    actions = ['exporta_csv', 'marcheaza_indisponibil']

    fieldsets = (
        ('Informatii principale', {
            'fields': ('nume', 'categorie', 'antrenor', 'dificultate', 'disponibil', 'pret', 'zile_pe_saptamana')
        }),
        ('Detalii optionale', {
            'fields': ('echipamente', 'grupe_musculare', 'imagine'),
            'classes': ['collapse']
        }),
    )

    @admin.display(description='Pret')
    def pret_colorat(self, obj):
        culoare = 'green' if obj.disponibil else 'gray'
        return format_html('<strong style="color: {};">{} RON</strong>', culoare, obj.pret)

    @admin.display(description='Email antrenor')
    def antrenor_email(self, obj):
        if obj.antrenor:
            return obj.antrenor.email
        return '-'

    @admin.display(description='Culoare categorie')
    def categorie_culoare(self, obj):
        return obj.categorie.culoare

    @admin.action(description='Exporta programele selectate in CSV')
    def exporta_csv(self, request, queryset):
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="programe_antrenament.csv"'
        writer = csv.writer(response)
        writer.writerow(['Nume', 'Categorie', 'Pret', 'Dificultate', 'Disponibil'])
        for program in queryset:
            writer.writerow([
                program.nume,
                program.categorie.nume_categorie,
                program.pret,
                program.dificultate,
                program.disponibil
            ])
        return response

    @admin.action(description='Marcheaza programele selectate ca indisponibile')
    def marcheaza_indisponibil(self, request, queryset):
        queryset.update(disponibil=False)


admin.site.register(TipMesaj)
admin.site.register(Departament)
admin.site.register(TipMesajDepartament)
admin.site.register(Utilizator, UserAdmin)
admin.site.register(Profil)
admin.site.register(Comanda)
admin.site.register(ElementComanda)
admin.site.register(Angajat)
admin.site.register(ListaFavorite)
admin.site.register(IntrebareProdus)
admin.site.register(RaspunsIntrebare)
