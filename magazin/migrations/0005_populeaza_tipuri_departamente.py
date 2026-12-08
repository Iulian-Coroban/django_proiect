from django.db import migrations

DEPARTAMENTE = ['Administratie', 'Suport Tehnic', 'QA', 'Angajari', 'Comenzi', 'Marketing']

TIPURI_MESAJ = [
    ('reclamatie', 3, ['Administratie', 'Suport Tehnic']),
    ('intrebare', 2, ['Suport Tehnic', 'Marketing']),
    ('review', 4, ['QA', 'Administratie']),
    ('cerere', 4, ['Angajari', 'Administratie', 'Comenzi']),
    ('programare', 5, ['Comenzi', 'Marketing']),
]


def populeaza(apps, schema_editor):
    Departament = apps.get_model('magazin', 'Departament')
    TipMesaj = apps.get_model('magazin', 'TipMesaj')
    TipMesajDepartament = apps.get_model('magazin', 'TipMesajDepartament')

    departamente_create = {}
    for nume in DEPARTAMENTE:
        departamente_create[nume] = Departament.objects.create(nume=nume)

    for nume, min_zile, nume_departamente in TIPURI_MESAJ:
        tip = TipMesaj.objects.create(nume=nume, min_zile_asteptare=min_zile)
        for nume_departament in nume_departamente:
            TipMesajDepartament.objects.create(tip_mesaj=tip, departament=departamente_create[nume_departament])


def sterge(apps, schema_editor):
    TipMesaj = apps.get_model('magazin', 'TipMesaj')
    Departament = apps.get_model('magazin', 'Departament')
    TipMesaj.objects.all().delete()
    Departament.objects.all().delete()


class Migration(migrations.Migration):

    dependencies = [
        ('magazin', '0004_departament_tipmesaj_tipmesajdepartament_and_more'),
    ]

    operations = [
        migrations.RunPython(populeaza, sterge),
    ]
