from django.db import migrations


def marcheaza_confirmati(apps, schema_editor):
    Utilizator = apps.get_model('magazin', 'Utilizator')
    Utilizator.objects.update(email_confirmat=True)


def marcheaza_neconfirmati(apps, schema_editor):
    Utilizator = apps.get_model('magazin', 'Utilizator')
    Utilizator.objects.update(email_confirmat=False)


class Migration(migrations.Migration):

    dependencies = [
        ('magazin', '0002_utilizator_cod_utilizator_cod_generat_la_and_more'),
    ]

    operations = [
        migrations.RunPython(marcheaza_confirmati, marcheaza_neconfirmati),
    ]
