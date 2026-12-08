from django import forms
from .models import ProgramAntrenament, Antrenor

GRUPE_MUSCULARE = ['piept', 'spate', 'umeri', 'biceps', 'triceps', 'picioare', 'fesieri', 'abdomen', 'gambe', 'trapez']
PRODUSE_PER_PAGINA_CHOICES = [(6, '6'), (12, '12'), (18, '18'), (24, '24')]
NR_COLOANE_CHOICES = [(1, '1'), (2, '2'), (3, '3')]


class FiltruProduseForm(forms.Form):
    nume = forms.CharField(
        required=False,
        label="Nume",
        widget=forms.TextInput(attrs={'placeholder': 'cauta in nume'})
    )
    categorie = forms.CharField(
        required=False,
        widget=forms.HiddenInput(attrs={'readonly': 'readonly'})
    )
    dificultate = forms.ChoiceField(
        required=False,
        label="Dificultate",
        choices=[('', 'Toate')] + list(ProgramAntrenament.DIFICULTATE_CHOICES),
        widget=forms.Select
    )
    disponibil = forms.BooleanField(
        required=False,
        label="Doar produse disponibile"
    )
    zile_pe_saptamana = forms.IntegerField(
        required=False,
        label="Zile pe saptamana",
        min_value=1,
        max_value=7,
        widget=forms.NumberInput,
        error_messages={
            'min_value': 'zilele pe saptamana trebuie sa fie minim 1.',
            'max_value': 'zilele pe saptamana trebuie sa fie maxim 7.',
        }
    )
    pret_min = forms.DecimalField(
        required=False,
        label="Pret minim",
        min_value=0,
        widget=forms.NumberInput,
        error_messages={'min_value': 'pretul minim nu poate fi negativ.'}
    )
    pret_max = forms.DecimalField(
        required=False,
        label="Pret maxim",
        min_value=0,
        widget=forms.NumberInput,
        error_messages={'min_value': 'pretul maxim nu poate fi negativ.'}
    )
    stoc_min = forms.IntegerField(
        required=False,
        label="Stoc minim",
        min_value=0,
        widget=forms.NumberInput,
        error_messages={'min_value': 'stocul minim nu poate fi negativ.'}
    )
    grupa_musculara = forms.ChoiceField(
        required=False,
        label="Grupa musculara",
        choices=[('', 'Toate')] + [(g, g) for g in GRUPE_MUSCULARE],
        widget=forms.Select
    )
    adaugat_dupa = forms.DateField(
        required=False,
        label="Adaugat dupa data",
        widget=forms.DateInput(attrs={'type': 'date'})
    )
    antrenor = forms.ModelChoiceField(
        required=False,
        label="Antrenor",
        queryset=Antrenor.objects.all(),
        widget=forms.Select
    )
    produse_per_pagina = forms.ChoiceField(
        required=False,
        label="Produse pe pagina",
        choices=PRODUSE_PER_PAGINA_CHOICES,
        widget=forms.Select
    )
    nr_coloane = forms.ChoiceField(
        required=False,
        label="Numar coloane",
        choices=NR_COLOANE_CHOICES,
        widget=forms.Select
    )

    def __init__(self, *args, nume_categorie_curenta=None, **kwargs):
        self.nume_categorie_curenta = nume_categorie_curenta
        self.categorie_manipulata = False
        super().__init__(*args, **kwargs)
        if nume_categorie_curenta:
            self.fields['categorie'].initial = nume_categorie_curenta

    def clean_categorie(self):
        valoare = self.cleaned_data.get('categorie')
        if self.nume_categorie_curenta and valoare and valoare != self.nume_categorie_curenta:
            self.categorie_manipulata = True
            return self.nume_categorie_curenta
        return valoare

    def clean(self):
        cleaned_data = super().clean()
        pret_min = cleaned_data.get('pret_min')
        pret_max = cleaned_data.get('pret_max')
        if pret_min is not None and pret_max is not None and pret_min > pret_max:
            raise forms.ValidationError('pretul minim nu poate fi mai mare decat pretul maxim.')
        return cleaned_data
