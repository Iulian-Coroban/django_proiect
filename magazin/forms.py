import re
import random
import string
import datetime
from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.utils import timezone
from .models import ProgramAntrenament, Antrenor, TipMesaj, Departament, TipMesajDepartament, Utilizator, Profil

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


def calculeaza_varsta(data_nasterii):
    astazi = datetime.date.today()
    return astazi.year - data_nasterii.year - ((astazi.month, astazi.day) < (data_nasterii.month, data_nasterii.day))


def calculeaza_varsta_ani_luni(data_nasterii):
    ani = calculeaza_varsta(data_nasterii)
    astazi = datetime.date.today()
    luni = astazi.month - data_nasterii.month
    if astazi.day < data_nasterii.day:
        luni -= 1
    luni = luni % 12
    return ani, luni


def capitalizeaza_dupa_terminatori(text):
    rezultat = list(text)
    n = len(rezultat)
    i = 0
    while i < n:
        if rezultat[i] in '.?!':
            j = i + 1
            while j < n and rezultat[j] == '.':
                j += 1
            while j < n and rezultat[j] == ' ':
                j += 1
            if j < n and rezultat[j].isalpha():
                rezultat[j] = rezultat[j].upper()
            i = j
        else:
            i += 1
    return ''.join(rezultat)


def proceseaza_mesaj_html(mesaj):
    paragrafe_html = []
    for paragraf in mesaj.split('\n'):
        paragraf = re.sub(r' {2,}', ' ', paragraf.strip())
        if not paragraf:
            continue
        paragraf = capitalizeaza_dupa_terminatori(paragraf)
        paragrafe_html.append(f"<p>{paragraf}</p>")
    return ''.join(paragrafe_html)


def genereaza_cod_cerere():
    litere = ''.join(random.choices(string.ascii_uppercase, k=4))
    cifre = ''.join(random.choices(string.digits, k=6))
    suma_cifre = sum(int(c) for c in cifre)
    verificare = chr(ord('a') + suma_cifre % 26)
    return f"{litere}{cifre}{verificare}"


def verifica_cod_cerere(cod):
    if not cod or len(cod) != 11:
        return False
    litere, cifre, verificare = cod[:4], cod[4:10], cod[10]
    if not litere.isalpha() or not litere.isupper():
        return False
    if not cifre.isdigit():
        return False
    suma_cifre = sum(int(c) for c in cifre)
    return verificare == chr(ord('a') + suma_cifre % 26)


def valideaza_incepe_cu_majuscula(valoare):
    if not valoare:
        return
    if not re.match(r'^[A-ZĂÂÎȘȚ][A-Za-zĂăÂâÎîȘșȚț \-]*$', valoare):
        raise forms.ValidationError('textul trebuie sa inceapa cu litera mare si sa contina doar litere, spatii sau cratime.')


def valideaza_majuscula_dupa_separator(valoare):
    if not valoare:
        return
    for i in range(len(valoare) - 1):
        if valoare[i] in (' ', '-') and not valoare[i + 1].isupper():
            raise forms.ValidationError('fiecare cuvant trebuie sa inceapa cu litera mare dupa spatiu sau cratima.')


def valideaza_fara_linkuri(valoare):
    if not valoare:
        return
    for token in valoare.split():
        token_lower = token.lower()
        if token_lower.startswith('http://') or token_lower.startswith('https://'):
            raise forms.ValidationError('textul nu poate contine linkuri.')
        if token.count('.') >= 2:
            raise forms.ValidationError('textul nu poate contine siruri cu mai mult de doua secvente separate prin puncte.')


class ContactForm(forms.Form):
    nume = forms.CharField(
        max_length=10,
        label="Nume",
        validators=[valideaza_incepe_cu_majuscula, valideaza_majuscula_dupa_separator],
        error_messages={
            'required': 'numele este obligatoriu.',
            'max_length': 'numele poate avea cel mult 10 caractere.',
        }
    )
    prenume = forms.CharField(
        required=False,
        max_length=30,
        label="Prenume",
        help_text="prenumele pot fi separate prin spatiu sau cratima.",
        validators=[valideaza_incepe_cu_majuscula, valideaza_majuscula_dupa_separator],
        error_messages={'max_length': 'prenumele poate avea cel mult 30 de caractere.'}
    )
    cnp = forms.CharField(
        required=False,
        max_length=13,
        label="CNP",
        widget=forms.TextInput(attrs={'maxlength': 13, 'oninput': "document.getElementById('contor-cnp').innerText = this.value.replace(/[^0-9]/g, '').length;"})
    )
    data_nasterii = forms.DateField(
        label="Data nasterii",
        widget=forms.DateInput(attrs={'type': 'date'}),
        error_messages={'required': 'data nasterii este obligatorie.', 'invalid': 'data nasterii nu este valida.'}
    )
    email = forms.EmailField(
        label="E-mail",
        error_messages={'required': 'e-mailul este obligatoriu.', 'invalid': 'adresa de e-mail nu este valida.'}
    )
    email_confirmare = forms.EmailField(
        label="Confirmare e-mail",
        error_messages={'required': 'confirmarea e-mailului este obligatorie.', 'invalid': 'adresa de e-mail nu este valida.'}
    )
    telefon = forms.CharField(
        required=False,
        label="Telefon",
        help_text="format acceptat: 07xxxxxxxx sau +407xxxxxxxx."
    )
    tip_mesaj = forms.ModelChoiceField(
        queryset=TipMesaj.objects.all(),
        empty_label="neselectat",
        label="Tip mesaj",
        widget=forms.Select(attrs={'onchange': 'actualizeazaDepartamente()'}),
        error_messages={
            'required': 'trebuie sa selectati un tip de mesaj.',
            'invalid_choice': 'tipul de mesaj selectat nu este valid.',
        }
    )
    departament = forms.ModelChoiceField(
        queryset=Departament.objects.all(),
        empty_label="neselectat",
        label="Departament",
        error_messages={
            'required': 'trebuie sa selectati un departament.',
            'invalid_choice': 'departamentul selectat nu este valid.',
        }
    )
    subiect = forms.CharField(
        max_length=100,
        label="Subiect",
        validators=[valideaza_incepe_cu_majuscula, valideaza_fara_linkuri],
        error_messages={
            'required': 'subiectul este obligatoriu.',
            'max_length': 'subiectul poate avea cel mult 100 de caractere.',
        }
    )
    min_zile_asteptare = forms.IntegerField(
        label="Pentru review-uri/cereri minimul de zile de asteptare trebuie setat de la 4 incolo iar pentru cereri/intrebari de la 2 incolo. Maximul e 30.",
        min_value=0,
        error_messages={
            'required': 'numarul de zile de asteptare este obligatoriu.',
            'min_value': 'numarul de zile de asteptare trebuie sa fie un numar natural.',
        }
    )
    mesaj = forms.CharField(
        widget=forms.Textarea,
        label="Mesaj (semnati la final cu numele dumneavoastra)",
        validators=[valideaza_fara_linkuri],
        error_messages={'required': 'mesajul este obligatoriu.'}
    )
    imagine1 = forms.ImageField(required=False, label="Imagine 1")
    imagine2 = forms.ImageField(required=False, label="Imagine 2")
    imagine3 = forms.ImageField(required=False, label="Imagine 3")
    gdpr = forms.BooleanField(
        required=True,
        initial=False,
        label="Sunt de acord cu prelucrarea datelor conform GDPR",
        error_messages={'required': 'trebuie sa fiti de acord cu prelucrarea datelor conform GDPR.'}
    )
    cod_cerere = forms.CharField(widget=forms.HiddenInput)

    def clean_cnp(self):
        cnp = self.cleaned_data.get('cnp')
        if not cnp:
            return cnp
        if not cnp.isdigit():
            raise forms.ValidationError('CNP-ul trebuie sa contina doar cifre.')
        if len(cnp) != 13:
            raise forms.ValidationError('CNP-ul trebuie sa aiba exact 13 cifre.')
        if cnp[0] not in '1256':
            raise forms.ValidationError('CNP-ul trebuie sa inceapa cu 1, 2, 5 sau 6.')
        luna = int(cnp[3:5])
        zi = int(cnp[5:7])
        try:
            datetime.date(2000, luna, zi)
        except ValueError:
            raise forms.ValidationError('cifrele 2-7 din CNP nu formeaza o data valida.')
        return cnp

    def clean_data_nasterii(self):
        data_nasterii = self.cleaned_data.get('data_nasterii')
        if data_nasterii and calculeaza_varsta(data_nasterii) < 18:
            raise forms.ValidationError('expeditorul trebuie sa aiba cel putin 18 ani.')
        return data_nasterii

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if email:
            domeniu = email.split('@')[-1].lower()
            if domeniu in ('guerillamail.com', 'yopmail.com'):
                raise forms.ValidationError('acest domeniu de email nu este acceptat.')
        return email

    def clean_mesaj(self):
        mesaj = self.cleaned_data.get('mesaj', '')
        cuvinte = re.findall(r'[A-Za-z0-9ĂăÂâÎîȘșȚț]+', mesaj)
        if len(cuvinte) < 5 or len(cuvinte) > 100:
            raise forms.ValidationError('mesajul trebuie sa aiba intre 5 si 100 de cuvinte.')
        for cuvant in cuvinte:
            if len(cuvant) > 15:
                raise forms.ValidationError(f"cuvantul '{cuvant}' are mai mult de 15 caractere.")
        return mesaj

    def clean_gdpr(self):
        gdpr = self.cleaned_data.get('gdpr')
        if not gdpr:
            raise forms.ValidationError('trebuie sa fiti de acord cu prelucrarea datelor conform GDPR.')
        return gdpr

    def clean_cod_cerere(self):
        cod = self.cleaned_data.get('cod_cerere')
        if not verifica_cod_cerere(cod):
            raise forms.ValidationError('codul cererii este invalid sau a fost modificat.')
        return cod

    def clean(self):
        cleaned_data = super().clean()

        email = cleaned_data.get('email')
        email_confirmare = cleaned_data.get('email_confirmare')
        if email and email_confirmare and email != email_confirmare:
            self.add_error('email_confirmare', 'adresele de email introduse nu coincid.')

        mesaj = cleaned_data.get('mesaj')
        nume = cleaned_data.get('nume')
        if mesaj and nume:
            cuvinte_mesaj = re.findall(r'[A-Za-z0-9ĂăÂâÎîȘșȚț]+', mesaj)
            if not cuvinte_mesaj or cuvinte_mesaj[-1].lower() != nume.lower():
                self.add_error('mesaj', 'ultimul cuvant din mesaj trebuie sa fie semnatura (numele dumneavoastra).')

        tip_mesaj = cleaned_data.get('tip_mesaj')
        min_zile_asteptare = cleaned_data.get('min_zile_asteptare')
        if tip_mesaj and min_zile_asteptare is not None:
            if min_zile_asteptare < tip_mesaj.min_zile_asteptare:
                self.add_error('min_zile_asteptare', f"numarul de zile trebuie sa fie cel putin {tip_mesaj.min_zile_asteptare} pentru acest tip de mesaj.")
            elif min_zile_asteptare > 30:
                self.add_error('min_zile_asteptare', 'numarul de zile de asteptare poate fi cel mult 30.')

        cnp = cleaned_data.get('cnp')
        data_nasterii = cleaned_data.get('data_nasterii')
        if cnp and data_nasterii and len(cnp) == 13 and cnp.isdigit():
            an_cnp = int(cnp[1:3])
            luna_cnp = int(cnp[3:5])
            zi_cnp = int(cnp[5:7])
            if (luna_cnp, zi_cnp) != (data_nasterii.month, data_nasterii.day) or an_cnp != data_nasterii.year % 100:
                self.add_error('cnp', 'CNP-ul nu corespunde cu data nasterii introdusa.')

        departament = cleaned_data.get('departament')
        if tip_mesaj and departament:
            if not TipMesajDepartament.objects.filter(tip_mesaj=tip_mesaj, departament=departament).exists():
                self.add_error('departament', 'departamentul selectat nu poate primi acest tip de mesaj.')

        return cleaned_data


def validator_incepe_cu_majuscula(valoare):
    if valoare and not valoare[0].isupper():
        raise forms.ValidationError('textul trebuie sa inceapa cu litera mare.')


def validator_fara_cifre(valoare):
    if valoare and any(caracter.isdigit() for caracter in valoare):
        raise forms.ValidationError('textul nu poate contine cifre.')


class AdaugaProgramForm(forms.ModelForm):
    nume = forms.CharField(
        label="Denumire program",
        validators=[validator_incepe_cu_majuscula, validator_fara_cifre],
        error_messages={
            'required': 'denumirea programului este obligatorie.',
            'max_length': 'denumirea poate avea cel mult 100 de caractere.',
        }
    )
    antrenor = forms.ModelChoiceField(
        queryset=Antrenor.objects.all(),
        required=False,
        label="Antrenor responsabil",
        empty_label="neselectat",
        error_messages={'invalid_choice': 'antrenorul selectat nu este valid.'}
    )
    zile_pe_saptamana = forms.IntegerField(
        label="Numar de zile de antrenament pe saptamana",
        min_value=1,
        max_value=7,
        help_text="valoare intre 1 si 7.",
        error_messages={
            'required': 'numarul de zile este obligatoriu.',
            'min_value': 'numarul de zile trebuie sa fie cel putin 1.',
            'max_value': 'numarul de zile poate fi cel mult 7.',
        }
    )
    pret_cost = forms.DecimalField(
        label="Pret de cost (RON)",
        max_digits=8,
        decimal_places=2,
        help_text="pretul platit de magazin pentru acest program, fara adaos.",
        error_messages={
            'required': 'pretul de cost este obligatoriu.',
            'invalid': 'pretul de cost trebuie sa fie un numar valid.',
        }
    )
    procent_adaos = forms.DecimalField(
        label="Procent adaos comercial (%)",
        max_digits=5,
        decimal_places=2,
        help_text="valoare intre 0 si 300.",
        error_messages={
            'required': 'procentul de adaos este obligatoriu.',
            'invalid': 'procentul de adaos trebuie sa fie un numar valid.',
        }
    )
    numar_licente = forms.IntegerField(
        label="Numar de licente disponibile",
        min_value=0,
        help_text="numarul de licente determina stocul initial al programului.",
        error_messages={
            'required': 'numarul de licente este obligatoriu.',
            'min_value': 'numarul de licente nu poate fi negativ.',
            'invalid': 'numarul de licente trebuie sa fie un numar intreg.',
        }
    )
    persoana_responsabila = forms.CharField(
        required=False,
        label="Persoana responsabila",
        help_text="numele persoanei care adauga programul (opțional).",
        validators=[validator_incepe_cu_majuscula],
        error_messages={'max_length': 'numele persoanei responsabile este prea lung.'}
    )

    class Meta:
        model = ProgramAntrenament
        fields = ['nume', 'categorie', 'antrenor', 'echipamente', 'dificultate', 'zile_pe_saptamana', 'disponibil']
        error_messages = {
            'categorie': {
                'required': 'trebuie sa selectati o categorie.',
                'invalid_choice': 'categoria selectata nu este valida.',
            },
            'dificultate': {
                'required': 'trebuie sa selectati dificultatea.',
                'invalid_choice': 'dificultatea selectata nu este valida.',
            },
            'echipamente': {
                'invalid_choice': 'unul dintre echipamentele selectate nu este valid.',
            },
        }

    def clean_nume(self):
        nume = self.cleaned_data.get('nume')
        if nume and ProgramAntrenament.objects.filter(nume__iexact=nume).exists():
            raise forms.ValidationError('exista deja un program cu acest nume.')
        return nume

    def clean_pret_cost(self):
        pret_cost = self.cleaned_data.get('pret_cost')
        if pret_cost is not None and pret_cost <= 0:
            raise forms.ValidationError('pretul de cost trebuie sa fie strict pozitiv.')
        return pret_cost

    def clean_procent_adaos(self):
        procent_adaos = self.cleaned_data.get('procent_adaos')
        if procent_adaos is not None and (procent_adaos < 0 or procent_adaos > 300):
            raise forms.ValidationError('procentul de adaos trebuie sa fie intre 0 si 300.')
        return procent_adaos

    def clean(self):
        cleaned_data = super().clean()
        dificultate = cleaned_data.get('dificultate')
        zile_pe_saptamana = cleaned_data.get('zile_pe_saptamana')
        if dificultate == 'avansat' and zile_pe_saptamana is not None and zile_pe_saptamana < 3:
            self.add_error('zile_pe_saptamana', 'un program avansat necesita minim 3 zile de antrenament pe saptamana.')
        return cleaned_data


def validator_telefon(valoare):
    if valoare and not re.match(r'^(07\d{8}|\+40\d{9})$', valoare):
        raise forms.ValidationError('telefonul trebuie sa contina doar cifre si sa inceapa cu 07 sau +40.')


def validator_varsta_minima(data_nasterii):
    if data_nasterii and calculeaza_varsta(data_nasterii) < 16:
        raise forms.ValidationError('trebuie sa aveti cel putin 16 ani pentru a va inregistra.')


def validator_cod_postal(valoare):
    if valoare and not re.match(r'^\d{6}$', valoare):
        raise forms.ValidationError('codul postal trebuie sa aiba exact 6 cifre.')


def validator_tara(valoare):
    if valoare and not valoare[0].isupper():
        raise forms.ValidationError('tara trebuie sa inceapa cu litera mare.')


CAMPURI_PROFIL = ['judet', 'oras', 'strada', 'cod_postal']


def genereaza_cod_confirmare():
    return ''.join(random.choices(string.ascii_letters + string.digits, k=40))


class InregistrareForm(UserCreationForm):
    email = forms.EmailField(
        label="E-mail",
        error_messages={'required': 'adresa de email este obligatorie.', 'invalid': 'adresa de email nu este valida.'}
    )
    telefon = forms.CharField(
        label="Telefon",
        validators=[validator_telefon],
        error_messages={'required': 'telefonul este obligatoriu.'}
    )
    data_nasterii = forms.DateField(
        label="Data nasterii",
        widget=forms.DateInput(attrs={'type': 'date'}),
        validators=[validator_varsta_minima],
        error_messages={'required': 'data nasterii este obligatorie.', 'invalid': 'data nasterii nu este valida.'}
    )
    tara = forms.CharField(
        label="Tara",
        validators=[validator_tara],
        error_messages={'required': 'tara este obligatorie.'}
    )
    judet = forms.CharField(required=False, label="Judet")
    oras = forms.CharField(required=False, label="Oras")
    strada = forms.CharField(required=False, label="Strada")
    cod_postal = forms.CharField(
        required=False,
        label="Cod postal",
        validators=[validator_cod_postal]
    )

    class Meta(UserCreationForm.Meta):
        model = Utilizator
        fields = UserCreationForm.Meta.fields + ('first_name', 'last_name', 'email', 'telefon', 'data_nasterii', 'tara')
        error_messages = {
            'username': {
                'required': 'numele de utilizator este obligatoriu.',
                'unique': 'acest nume de utilizator este deja folosit.',
            },
        }

    def save(self, commit=True):
        utilizator = super().save(commit=False)
        utilizator.cod = genereaza_cod_confirmare()
        utilizator.cod_generat_la = timezone.now()
        if commit:
            utilizator.save()
            date_profil = {camp: self.cleaned_data.get(camp) for camp in CAMPURI_PROFIL}
            if any(date_profil.values()):
                Profil.objects.create(utilizator=utilizator, **date_profil)
        return utilizator


class LoginForm(AuthenticationForm):
    tine_minte = forms.BooleanField(required=False, label="Ține-mă minte o zi")

    error_messages = {
        **AuthenticationForm.error_messages,
        'invalid_login': 'numele de utilizator sau parola introduse sunt incorecte.',
        'inactive': 'acest cont a fost dezactivat.',
    }

    def confirm_login_allowed(self, user):
        if not user.email_confirmat:
            raise forms.ValidationError(
                'trebuie sa confirmati adresa de email inainte de a va autentifica.',
                code='email_neconfirmat',
            )
        super().confirm_login_allowed(user)


class ActualizeazaDateForm(forms.ModelForm):
    judet = forms.CharField(required=False, label="Judet")
    oras = forms.CharField(required=False, label="Oras")
    strada = forms.CharField(required=False, label="Strada")
    cod_postal = forms.CharField(
        required=False,
        label="Cod postal",
        validators=[validator_cod_postal]
    )

    class Meta:
        model = Utilizator
        fields = ['first_name', 'last_name', 'email', 'telefon', 'data_nasterii', 'tara']
        widgets = {'data_nasterii': forms.DateInput(attrs={'type': 'date'})}

    def __init__(self, *args, profil_instance=None, **kwargs):
        self.profil_instance = profil_instance
        super().__init__(*args, **kwargs)

    def save(self, commit=True):
        utilizator = super().save(commit=commit)
        date_profil = {camp: self.cleaned_data.get(camp) for camp in CAMPURI_PROFIL}
        if any(date_profil.values()):
            if self.profil_instance:
                for camp, valoare in date_profil.items():
                    setattr(self.profil_instance, camp, valoare)
                self.profil_instance.save()
            else:
                Profil.objects.create(utilizator=utilizator, **date_profil)
        return utilizator
        return cleaned_data
