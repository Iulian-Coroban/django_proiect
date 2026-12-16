from django.db import models
from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.contrib.postgres.fields import ArrayField
from django.urls import reverse


class Utilizator(AbstractUser):
    telefon = models.CharField(max_length=15)
    data_nasterii = models.DateField()
    tara = models.CharField(max_length=50)
    cod = models.CharField(max_length=100, null=True, blank=True)
    cod_generat_la = models.DateTimeField(null=True, blank=True)
    email_confirmat = models.BooleanField(default=False)

    REQUIRED_FIELDS = ['email', 'telefon', 'data_nasterii', 'tara']

    class Meta:
        verbose_name = "utilizator"
        verbose_name_plural = "utilizatori"

    def __str__(self):
        return self.username


class Categorie(models.Model):
    nume_categorie = models.CharField(
        max_length=50, 
        unique=True, 
        error_messages={'unique': 'aceasta categorie exista deja in baza de date!'},
        help_text="introduceti numele categoriei (ex: programe acasa)."
    )
    slug = models.SlugField(
        max_length=50, 
        unique=True,
        error_messages={'invalid': 'slug-ul poate contine doar litere, cifre, cratime sau underscore.'}
    )
    descriere = models.TextField(null=True, blank=True)
    culoare = models.CharField(
        max_length=7,
        default='#000000',
        help_text="codul de culoare in format hex, ex: #ff5733.",
        error_messages={'max_length': 'codul de culoare poate avea cel mult 7 caractere.'}
    )
    sigla = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        help_text="calea catre imaginea siglei sau numele unei iconite font awesome, ex: fa-dumbbell."
    )
    imagine = models.ImageField(upload_to='categorii/', null=True, blank=True)

    class Meta:
        verbose_name_plural = "categorii"
        ordering = ['nume_categorie']
        constraints = [
            models.CheckConstraint(
                condition=models.Q(culoare__regex=r'^#[0-9A-Fa-f]{6}$'),
                name='culoare_format_hex'
            )
        ]

    def __str__(self):
        return self.nume_categorie

    def get_absolute_url(self):
        return reverse('produse_categorie', args=[self.nume_categorie])


class Antrenor(models.Model):
    nume_complet = models.CharField(max_length=100)
    email = models.EmailField(
        unique=True, 
        null=True, 
        blank=True,
        error_messages={'invalid': 'adresa de email introdusa nu este valida.'}
    )
    ani_experienta = models.IntegerField(default=0)

    class Meta:
        verbose_name_plural = "antrenori"
        constraints = [
            models.CheckConstraint(condition=models.Q(ani_experienta__gte=0), name='experienta_pozitiva')
        ]
        indexes = [models.Index(fields=['nume_complet'])]

    def __str__(self):
        return f"{self.nume_complet} ({self.ani_experienta} ani exp.)"


class Echipament(models.Model):
    nume = models.CharField(
        max_length=50,
        help_text="ex: gantere, bara olimpica, benzi elastice.",
        error_messages={
            'max_length': 'numele echipamentului poate avea cel mult 50 de caractere.',
            'blank': 'numele echipamentului nu poate fi gol.'
        }
    )
    material = models.CharField(max_length=50, null=True, blank=True)

    class Meta:
        verbose_name = "echipament"
        verbose_name_plural = "echipamente"

    def __str__(self):
        return self.nume


class ProgramAntrenament(models.Model):
    DIFICULTATE_CHOICES = [
        ('incepator', 'incepator'),
        ('intermediar', 'intermediar'),
        ('avansat', 'avansat'),
    ]

    nume = models.CharField(max_length=100)
    categorie = models.ForeignKey(Categorie, on_delete=models.CASCADE)
    antrenor = models.ForeignKey(Antrenor, on_delete=models.SET_NULL, null=True)
    echipamente = models.ManyToManyField(Echipament, blank=True)
    
    dificultate = models.CharField(
        max_length=20, 
        choices=DIFICULTATE_CHOICES, 
        default='incepator',
        help_text="selectati nivelul de dificultate al antrenamentului."
    )
    disponibil = models.BooleanField(
        default=True, 
        blank=True,
        help_text="debifati daca programul este scos temporar din vanzare."
    )
    pret = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        error_messages={
            'invalid': 'pretul introdus nu este un numar valid.',
            'max_digits': 'pretul poate avea cel mult 6 cifre in total.'
        }
    )
    zile_pe_saptamana = models.IntegerField(default=3)
    grupe_musculare = ArrayField(
        models.CharField(max_length=30),
        blank=True,
        default=list,
        help_text="lista grupelor musculare lucrate, ex: piept, triceps."
    )
    imagine = models.ImageField(
        upload_to='programe/',
        null=True,
        blank=True,
        help_text="imaginea reprezentativa a programului de antrenament."
    )
    stoc = models.PositiveIntegerField(default=10)
    taguri = ArrayField(
        models.CharField(max_length=30),
        default=list,
        blank=True,
        help_text="lista de taguri, ex: hipertrofie, forta, acasa."
    )

    data_adaugare = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "program antrenament"
        verbose_name_plural = "programe antrenament"
        ordering = ['-data_adaugare']
        constraints = [
            models.CheckConstraint(condition=models.Q(pret__gt=0), name='pret_strict_pozitiv'),
            models.CheckConstraint(condition=models.Q(zile_pe_saptamana__gte=1), name='minim_o_zi_antrenament'),
            models.CheckConstraint(condition=models.Q(zile_pe_saptamana__lte=7), name='maxim_sapte_zile'),
            models.UniqueConstraint(
                fields=['nume', 'categorie'],
                condition=models.Q(disponibil=True),
                name='nume_unic_in_categorie_daca_disponibil'
            )
        ]
        indexes = [
            models.Index(fields=['pret']),
            models.Index(fields=['dificultate']),
            models.Index(fields=['data_adaugare'])
        ]

    def __str__(self):
        return f"{self.nume} - {self.pret} ron"

    def get_absolute_url(self):
        return reverse('detaliu_produs', args=[self.id])


class Recenzie(models.Model):
    program = models.ForeignKey(ProgramAntrenament, on_delete=models.CASCADE)
    
    rating = models.IntegerField(
        help_text="nota de la 1 la 5.",
        error_messages={
            'min_value': 'nota minima este 1.',
            'max_value': 'nota maxima este 5.'
        }
    )
    comentariu = models.TextField(null=True, blank=True)
    data_postare = models.DateField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "recenzii"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(rating__gte=1) & models.Q(rating__lte=5), 
                name='rating_valid_1_5'
            )
        ]

    def __str__(self):
        return f"recenzie {self.rating}/5 pentru {self.program.nume}"


class Profil(models.Model):
    utilizator = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    judet = models.CharField(max_length=50, blank=True, null=True)
    oras = models.CharField(max_length=50, blank=True, null=True)
    strada = models.CharField(max_length=100, blank=True, null=True)
    cod_postal = models.CharField(max_length=10, blank=True, null=True)

    class Meta:
        verbose_name = "profil"
        verbose_name_plural = "profiluri"

    def __str__(self):
        return self.utilizator.username


class Comanda(models.Model):
    STATUS_CHOICES = [
        ('inregistrata', 'inregistrata'),
        ('procesare', 'in procesare'),
        ('efectuata', 'efectuata')
    ]

    utilizator = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    data_inregistrarii = models.DateTimeField(auto_now_add=True)
    prin_curier = models.BooleanField(default=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='inregistrata')
    produse = models.ManyToManyField(ProgramAntrenament, through='ElementComanda')

    class Meta:
        verbose_name = "comanda"
        verbose_name_plural = "comenzi"

    def __str__(self):
        return f"comanda {self.id} - {self.utilizator.username}"


class ElementComanda(models.Model):
    comanda = models.ForeignKey(Comanda, on_delete=models.CASCADE)
    produs = models.ForeignKey(ProgramAntrenament, on_delete=models.CASCADE)
    cantitate = models.PositiveIntegerField(default=1)

    class Meta:
        verbose_name = "element comanda"
        verbose_name_plural = "elemente comanda"

    def __str__(self):
        return f"{self.cantitate} x {self.produs.nume}"


class Departament(models.Model):
    nume = models.CharField(max_length=50, unique=True)
    sef = models.ForeignKey('Angajat', on_delete=models.SET_NULL, null=True, blank=True, related_name='departamente_conduse')

    class Meta:
        verbose_name = "departament"
        verbose_name_plural = "departamente"

    def __str__(self):
        return self.nume


class Angajat(models.Model):
    utilizator = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    departament = models.ForeignKey(Departament, on_delete=models.SET_NULL, null=True, related_name='angajati')
    functie = models.CharField(max_length=50)
    data_angajarii = models.DateField()
    salariu = models.DecimalField(max_digits=8, decimal_places=2)

    class Meta:
        verbose_name = "angajat"
        verbose_name_plural = "angajati"

    def __str__(self):
        return f"{self.utilizator.username} - {self.functie}"


class TipMesaj(models.Model):
    nume = models.CharField(max_length=20, unique=True)
    min_zile_asteptare = models.PositiveIntegerField()
    departamente = models.ManyToManyField(Departament, through='TipMesajDepartament')

    class Meta:
        verbose_name = "tip mesaj"
        verbose_name_plural = "tipuri mesaj"

    def __str__(self):
        return self.nume


class TipMesajDepartament(models.Model):
    tip_mesaj = models.ForeignKey(TipMesaj, on_delete=models.CASCADE)
    departament = models.ForeignKey(Departament, on_delete=models.CASCADE)

    class Meta:
        verbose_name = "legatura tip mesaj - departament"
        verbose_name_plural = "legaturi tip mesaj - departament"

    def __str__(self):
        return f"{self.tip_mesaj.nume} - {self.departament.nume}"


class ListaFavorite(models.Model):
    utilizator = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    program = models.ForeignKey(ProgramAntrenament, on_delete=models.CASCADE)
    data_adaugare = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "program favorit"
        verbose_name_plural = "programe favorite"

    def __str__(self):
        return f"{self.utilizator.username} - {self.program.nume}"


class IntrebareProdus(models.Model):
    utilizator = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    program = models.ForeignKey(ProgramAntrenament, on_delete=models.CASCADE)
    text = models.TextField()
    data = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "intrebare produs"
        verbose_name_plural = "intrebari produse"

    def __str__(self):
        return f"intrebare de la {self.utilizator.username} despre {self.program.nume}"


class RaspunsIntrebare(models.Model):
    intrebare = models.ForeignKey(IntrebareProdus, on_delete=models.CASCADE)
    angajat = models.ForeignKey(Angajat, on_delete=models.SET_NULL, null=True)
    text = models.TextField()
    data = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "raspuns la intrebare"
        verbose_name_plural = "raspunsuri la intrebari"

    def __str__(self):
        return f"raspuns la intrebarea {self.intrebare.id}"