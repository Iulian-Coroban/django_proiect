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


@admin.register(TipMesaj)
class TipMesajAdmin(admin.ModelAdmin):
    search_fields = ['nume', 'departamente__nume']
    search_help_text = "cautati dupa numele tipului de mesaj sau numele departamentului asociat."


@admin.register(Departament)
class DepartamentAdmin(admin.ModelAdmin):
    search_fields = ['nume', 'sef__utilizator__username']
    search_help_text = "cautati dupa numele departamentului sau numele de utilizator al sefului."


@admin.register(TipMesajDepartament)
class TipMesajDepartamentAdmin(admin.ModelAdmin):
    search_fields = ['tip_mesaj__nume', 'departament__nume']
    search_help_text = "cautati dupa numele tipului de mesaj sau numele departamentului."


class UtilizatorAdmin(UserAdmin):
    search_help_text = "cautati dupa numele de utilizator, nume, prenume sau email."


admin.site.register(Utilizator, UtilizatorAdmin)


@admin.register(Profil)
class ProfilAdmin(admin.ModelAdmin):
    search_fields = ['utilizator__username', 'oras']
    search_help_text = "cautati dupa numele de utilizator sau oras."


@admin.register(Comanda)
class ComandaAdmin(admin.ModelAdmin):
    search_fields = ['utilizator__username', 'status']
    search_help_text = "cautati dupa numele de utilizator sau statusul comenzii."


@admin.register(ElementComanda)
class ElementComandaAdmin(admin.ModelAdmin):
    search_fields = ['produs__nume', 'comanda__utilizator__username']
    search_help_text = "cautati dupa numele produsului sau numele de utilizator al clientului."


@admin.register(Angajat)
class AngajatAdmin(admin.ModelAdmin):
    search_fields = ['utilizator__username', 'functie']
    search_help_text = "cautati dupa numele de utilizator sau functia angajatului."


@admin.register(ListaFavorite)
class ListaFavoriteAdmin(admin.ModelAdmin):
    search_fields = ['utilizator__username', 'program__nume']
    search_help_text = "cautati dupa numele de utilizator sau numele programului."


@admin.register(IntrebareProdus)
class IntrebareProdusAdmin(admin.ModelAdmin):
    search_fields = ['utilizator__username', 'text']
    search_help_text = "cautati dupa numele de utilizator sau textul intrebarii."


@admin.register(RaspunsIntrebare)
class RaspunsIntrebareAdmin(admin.ModelAdmin):
    search_fields = ['text', 'angajat__utilizator__username']
    search_help_text = "cautati dupa textul raspunsului sau numele de utilizator al angajatului."
