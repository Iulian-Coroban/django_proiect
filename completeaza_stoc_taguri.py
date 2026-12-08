import random
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'proiect_magazin.settings')
django.setup()

from django.conf import settings
from magazin.models import ProgramAntrenament

taguri_posibile = ['hipertrofie', 'forta', 'rezistenta', 'acasa', 'sala', 'incepatori', 'split', 'full body', 'volum mare']

for program in ProgramAntrenament.objects.all():
    if random.choice([True, False]):
        program.stoc = random.randint(0, settings.STOC_MIN - 1)
    else:
        program.stoc = random.randint(settings.STOC_MIN, 50)
    program.taguri = random.sample(taguri_posibile, random.randint(2, 4))
    program.save()

print(f"actualizate {ProgramAntrenament.objects.count()} programe")
