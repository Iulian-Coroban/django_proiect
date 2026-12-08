import random
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'proiect_magazin.settings')
django.setup()

from magazin.models import Categorie, Antrenor, Echipament, ProgramAntrenament

categorii_id = list(Categorie.objects.values_list('id', flat=True))
antrenori_id = list(Antrenor.objects.values_list('id', flat=True))
echipamente_id = list(Echipament.objects.values_list('id', flat=True))
nume_folosite = set(ProgramAntrenament.objects.values_list('nume', flat=True))
ultim_id = ProgramAntrenament.objects.order_by('-id').values_list('id', flat=True).first() or 0

prefixe = ['Hipertrofie', 'Forta si Masa', 'Masa Musculara', 'Definire', 'Volum Muscular', 'Putere si Masa']
parti_corp = ['Piept', 'Spate', 'Umeri', 'Brate', 'Picioare', 'Abdomen', 'Fese', 'Gambe', 'Antebrat', 'Trapez']
sufixe = ['Avansat', 'Intermediar', 'Incepatori', 'Extrem', 'Total', 'Express', 'Clasic', 'Modern', 'Intensiv', 'Progresiv']

dificultati = ['incepator', 'intermediar', 'avansat']
grupe_posibile = ['piept', 'spate', 'umeri', 'biceps', 'triceps', 'picioare', 'fesieri', 'abdomen', 'gambe', 'trapez']

nr_programe = 40
programe = []

while len(programe) < nr_programe:
    nume = f"{random.choice(prefixe)} {random.choice(parti_corp)} {random.choice(sufixe)}"
    if nume in nume_folosite:
        continue
    nume_folosite.add(nume)

    programe.append({
        'id': ultim_id + len(programe) + 1,
        'nume': nume,
        'categorie_id': random.choice(categorii_id),
        'antrenor_id': random.choice(antrenori_id),
        'dificultate': random.choice(dificultati),
        'disponibil': random.choice([True, True, True, False]),
        'pret': round(random.uniform(49, 299), 2),
        'zile': random.randint(1, 7),
        'grupe': random.sample(grupe_posibile, random.randint(1, 3)),
        'echipamente': random.sample(echipamente_id, random.randint(1, min(3, len(echipamente_id)))),
    })


def sir_sql(text):
    return text.replace("'", "''")


def array_sql(lista):
    valori = ', '.join(f"'{sir_sql(v)}'" for v in lista)
    return f"ARRAY[{valori}]::varchar(30)[]"


linii = []

for p in programe:
    linii.append(
        "INSERT INTO magazin_programantrenament "
        "(id, nume, categorie_id, antrenor_id, dificultate, disponibil, pret, zile_pe_saptamana, grupe_musculare, imagine, data_adaugare) "
        "VALUES ({id}, '{nume}', {categorie_id}, {antrenor_id}, '{dificultate}', {disponibil}, {pret}, {zile}, {grupe}, NULL, NOW());".format(
            id=p['id'],
            nume=sir_sql(p['nume']),
            categorie_id=p['categorie_id'],
            antrenor_id=p['antrenor_id'],
            dificultate=p['dificultate'],
            disponibil=str(p['disponibil']).upper(),
            pret=p['pret'],
            zile=p['zile'],
            grupe=array_sql(p['grupe']),
        )
    )

linii.append('')

for p in programe:
    for echipament_id in p['echipamente']:
        linii.append(
            "INSERT INTO magazin_programantrenament_echipamente (programantrenament_id, echipament_id) "
            "VALUES ({pid}, {eid});".format(pid=p['id'], eid=echipament_id)
        )

linii.append('')
linii.append(
    "SELECT setval(pg_get_serial_sequence('magazin_programantrenament', 'id'), "
    "(SELECT MAX(id) FROM magazin_programantrenament));"
)

with open('inserturi_programe.sql', 'w', encoding='utf-8') as fisier:
    fisier.write('\n'.join(linii) + '\n')

print(f"generat {len(programe)} programe in inserturi_programe.sql")
