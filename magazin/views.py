from django.shortcuts import render, get_object_or_404, redirect
from django.http import HttpResponse, HttpResponseBadRequest, HttpResponseForbidden
from django.conf import settings
from django.core.paginator import Paginator
from django.contrib import messages
from django.contrib.auth import login as autentifica_utilizator, logout as delogheaza_utilizator, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.urls import reverse
from django.utils import timezone
import datetime
import json
import os
import time
from django.core.mail import send_mail, EmailMultiAlternatives
from email.mime.image import MIMEImage
import logging
from django.template.loader import render_to_string
from weasyprint import HTML
from .models import ProgramAntrenament, Categorie, TipMesaj, Departament, Profil, Utilizator
from .forms import (
    FiltruProduseForm, ContactForm, genereaza_cod_cerere,
    calculeaza_varsta_ani_luni, proceseaza_mesaj_html, AdaugaProgramForm,
    InregistrareForm, LoginForm, ActualizeazaDateForm, genereaza_cod_confirmare
)

logger = logging.getLogger(__name__)



class Accesare:
    contor = 0
    istoric_accesari = []

    def __init__(self, ip_client, url, parametri=None):
        Accesare.contor += 1
        self.id = Accesare.contor
        self.ip_client = ip_client
        self.url_accesat = url
        self.parametri = parametri if parametri is not None else {}
        self.data_accesare = datetime.datetime.now()
        Accesare.istoric_accesari.append(self)

    def lista_parametri(self):
        rezultat = []
        for cheie, valoare in self.parametri.items():
            if valoare == "":
                valoare = None
            rezultat.append((cheie, valoare))
        return rezultat

    def url(self):
        return self.url_accesat

    def pagina(self):
        return self.url_accesat.split('?')[0]

    def data(self, format_string=None):
        if format_string is None:
            zile = ["Luni", "Marti", "Miercuri", "Joi", "Vineri", "Sambata", "Duminica"]
            luni = ["Ianuarie", "Februarie", "Martie", "Aprilie", "Mai", "Iunie", "Iulie",
                    "August", "Septembrie", "Octombrie", "Noiembrie", "Decembrie"]
            return f"{zile[self.data_accesare.weekday()]}, {self.data_accesare.day} {luni[self.data_accesare.month-1]} {self.data_accesare.year}"
        else:
            return self.data_accesare.strftime(format_string)

    def calculeaza_data(self, tip_afisare=""):
        if tip_afisare == "zi":
            data_formatata = self.data("%d-%m-%Y")
        elif tip_afisare == "timp":
            data_formatata = self.data("%H:%M:%S")
        else:
            data_formatata = self.data()
        return f"<h2>Data și ora</h2>\n        <p>{data_formatata}</p>"

    def __str__(self):
        return (f"id: {self.id}\n"
                f"ip_client: {self.ip_client}\n"
                f"url: {self.url()}\n"
                f"pagina: {self.pagina()}\n"
                f"data: {self.data()}\n"
                f"lista_parametri: {self.lista_parametri()}\n"
                f"-------------------------")

def index(request):
    Accesare(request.META.get('REMOTE_ADDR'), request.get_full_path(), dict(request.GET))
    return render(request, 'magazin/index.html')

def info(request):
    fisier_pdf([])
    trimite_email()
    ip_client = request.ip if hasattr(request, 'ip') else request.META.get('REMOTE_ADDR')
    accesare_curenta = Accesare(ip_client, request.get_full_path(), dict(request.GET))
    parametru_data = request.GET.get('data', '')
    html_sectiune_data = accesare_curenta.calculeaza_data(parametru_data)
    return render(request, 'magazin/info.html', {'sectiune_data': html_sectiune_data})

def afis_log(request):
    trimite_email()
    ip_client = request.ip if hasattr(request, 'ip') else request.META.get('REMOTE_ADDR')
    Accesare(ip_client, request.get_full_path(), dict(request.GET))
    
    toate_accesarile = Accesare.istoric_accesari
    accesari_de_afisat = toate_accesarile

    ultimele = request.GET.get('ultimele')
    mesaj_eroare_ultimele = ""
    if ultimele is not None:
        try:
            n = int(ultimele)
            if n > len(toate_accesarile):
                mesaj_eroare_ultimele = f"<p style='color:red;'>Exista doar {len(toate_accesarile)} accesari fata de {n} accesari cerute</p>"
                accesari_de_afisat = toate_accesarile
            else:
                accesari_de_afisat = toate_accesarile[-n:]
        except ValueError:
            return HttpResponseBadRequest("Parametrul 'ultimele' trebuie sa fie numar intreg.")

    iduri_param_list = request.GET.getlist('iduri')
    if iduri_param_list:
        dubluri = request.GET.get('dubluri', 'false').lower() == 'true'
        id_uri_cerute = []
        for sir_iduri in iduri_param_list:
            for id_str in sir_iduri.split(','):
                try:
                    id_uri_cerute.append(int(id_str.strip()))
                except ValueError:
                    continue
        
        accesari_filtrate_id = []
        iduri_adaugate = set()
        for id_cautat in id_uri_cerute:
            if not dubluri and id_cautat in iduri_adaugate:
                continue
            for acc in toate_accesarile:
                if acc.id == id_cautat:
                    accesari_filtrate_id.append(acc)
                    iduri_adaugate.add(id_cautat)
                    break
        accesari_de_afisat = accesari_filtrate_id

    html_content = ""
    
    param_accesari = request.GET.get('accesari')
    if param_accesari == 'nr':
        html_content += f"<section><h3>Accesari in sesiunea curenta: {len(toate_accesarile)}</h3></section>"
    elif param_accesari == 'detalii':
        html_content += "<section><h3>Detalii Date si Ore:</h3><ul>"
        for acc in toate_accesarile:
            html_content += f"<li>{acc.data_accesare.strftime('%d-%m-%Y %H:%M:%S')}</li>"
        html_content += "</ul></section>"

    parametri_log = request.GET.keys()
    html_content += f"<section><h3>Parametri primiti ({len(parametri_log)}):</h3><ul>"
    for p in parametri_log:
        html_content += f"<li>{p}</li>"
    html_content += "</ul></section>"
    
    if mesaj_eroare_ultimele:
        html_content += mesaj_eroare_ultimele

    param_tabel = request.GET.get('tabel')
    if param_tabel:
        proprietati = []
        if param_tabel == 'tot':
            proprietati = ['id', 'ip_client', 'url', 'pagina', 'data', 'lista_parametri']
        else:
            proprietati = [p.strip() for p in param_tabel.split(',')]
            
        html_content += "<table border='1'><tr>"
        for prop in proprietati:
            html_content += f"<th>{prop}</th>"
        html_content += "</tr>"
        
        for acc in accesari_de_afisat:
            html_content += "<tr>"
            for prop in proprietati:
                valoare = ""
                if prop == 'id': valoare = acc.id
                elif prop == 'ip_client': valoare = acc.ip_client
                elif prop == 'url': valoare = acc.url()
                elif prop == 'pagina': valoare = acc.pagina()
                elif prop == 'data': valoare = acc.data()
                elif prop == 'lista_parametri': valoare = acc.lista_parametri()
                else: valoare = "N/A"
                html_content += f"<td>{valoare}</td>"
            html_content += "</tr>"
        html_content += "</table>"
    else:
        html_content += "<ul>"
        for acc in accesari_de_afisat:
            afisaj_str = str(acc).replace('\n', '<br>')
            html_content += f"<li>{afisaj_str}</li>"
        html_content += "</ul>"

    dictionar_frecvente = {}
    for acc in toate_accesarile:
        pag = acc.pagina()
        dictionar_frecvente[pag] = dictionar_frecvente.get(pag, 0) + 1
    
    if dictionar_frecvente:
        pag_min = min(dictionar_frecvente, key=dictionar_frecvente.get)
        pag_max = max(dictionar_frecvente, key=dictionar_frecvente.get)
        html_content += f"<div><p><b>Pagina cea mai putin accesata:</b> {pag_min}</p>"
        html_content += f"<p><b>Pagina cea mai mult accesata:</b> {pag_max}</p></div>"

    return render(request, 'magazin/log.html', {'continut_log': html_content})

def istoric(request):
    Accesare(request.META.get('REMOTE_ADDR'), request.get_full_path(), dict(request.GET))
    return render(request, 'magazin/istoric.html')

def despre(request):
    Accesare(request.META.get('REMOTE_ADDR'), request.get_full_path(), dict(request.GET))
    return render(request, 'magazin/despre.html')
    
def detalii_accesare(request, id_accesare):
    html = f"<h1>Detalii pentru accesarea cu id-ul {id_accesare}</h1>"
    gasit = False
    for acc in Accesare.istoric_accesari:
        if acc.id == int(id_accesare):
            html += f"<p>{str(acc).replace(chr(10), '<br>')}</p>"
            gasit = True
            break
    if not gasit:
        html += "<p>Nu exista nicio accesare cu acest id.</p>"
    return HttpResponse(html)

COLOANE_PERMISE = ['nume', 'pret', 'zile_pe_saptamana']
TAGURI_DISPONIBILE = ['hipertrofie', 'forta', 'rezistenta', 'acasa', 'sala', 'incepatori', 'split', 'full body', 'volum mare']


def construieste_querystring(request, sort, coloana, taguri, pagina=None):
    parametri = request.GET.copy()
    parametri['sort'] = sort
    parametri['coloana'] = coloana
    if 'tag' in parametri:
        del parametri['tag']
    for tag in taguri:
        parametri.appendlist('tag', tag)
    if pagina:
        parametri['pagina'] = pagina
    elif 'pagina' in parametri:
        del parametri['pagina']
    return parametri.urlencode()


def filtreaza_sorteaza_pagineaza(request, programe, categorie=None):
    coloana_bruta = request.GET.get('coloana')
    sort_brut_log = request.GET.get('sort')
    taguri_log = request.GET.getlist('tag')
    logger.debug(f"Calcul filtre produse: coloana={coloana_bruta}, sort={sort_brut_log}, taguri={taguri_log}")

    coloana = coloana_bruta if coloana_bruta in COLOANE_PERMISE else 'nume'
    if coloana_bruta and coloana_bruta not in COLOANE_PERMISE:
        messages.error(request, f"coloana de sortare '{coloana_bruta}' nu este valida; s-a folosit 'nume'.")

    sort_brut = request.GET.get('sort')
    sort = sort_brut if sort_brut in ('a', 'd') else 'a'
    if sort_brut and sort_brut not in ('a', 'd'):
        messages.error(request, f"directia de sortare '{sort_brut}' nu este valida; s-a folosit crescator.")

    if coloana_bruta:
        messages.info(request, f"Sortare aplicata după coloana '{coloana}' ({'crescator' if sort == 'a' else 'descrescator'}).")

    taguri_active = request.GET.getlist('tag')
    if taguri_active:
        messages.info(request, f"Filtrare aplicata după {len(taguri_active)} tag(uri).")
        programe = programe.filter(taguri__contains=taguri_active)

    nume_categorie_curenta = categorie.nume_categorie if categorie else None
    form = FiltruProduseForm(request.GET if request.GET else None, nume_categorie_curenta=nume_categorie_curenta)

    produse_per_pagina = settings.PROD_PER_PAG
    nr_coloane = 3
    filtre_formular_aplicate = False

    if form.is_bound and form.is_valid():
        date = form.cleaned_data

        if form.categorie_manipulata:
            messages.error(request, "Categoria transmisa prin formular nu corespunde paginii curente; valoarea a fost ignorata.")

        if date.get('nume'):
            programe = programe.filter(nume__icontains=date['nume'])
            filtre_formular_aplicate = True
        if date.get('dificultate'):
            programe = programe.filter(dificultate=date['dificultate'])
            filtre_formular_aplicate = True
        if date.get('disponibil'):
            programe = programe.filter(disponibil=True)
            filtre_formular_aplicate = True
        if date.get('zile_pe_saptamana') is not None:
            programe = programe.filter(zile_pe_saptamana=date['zile_pe_saptamana'])
            filtre_formular_aplicate = True
        if date.get('pret_min') is not None:
            programe = programe.filter(pret__gte=date['pret_min'])
            filtre_formular_aplicate = True
        if date.get('pret_max') is not None:
            programe = programe.filter(pret__lte=date['pret_max'])
            filtre_formular_aplicate = True
        if date.get('stoc_min') is not None:
            programe = programe.filter(stoc__gte=date['stoc_min'])
            filtre_formular_aplicate = True
        if date.get('grupa_musculara'):
            programe = programe.filter(grupe_musculare__contains=[date['grupa_musculara']])
            filtre_formular_aplicate = True
        if date.get('adaugat_dupa'):
            programe = programe.filter(data_adaugare__date__gte=date['adaugat_dupa'])
            filtre_formular_aplicate = True
        if date.get('antrenor'):
            programe = programe.filter(antrenor=date['antrenor'])
            filtre_formular_aplicate = True

        if date.get('produse_per_pagina'):
            produse_per_pagina = int(date['produse_per_pagina'])
        if date.get('nr_coloane'):
            nr_coloane = int(date['nr_coloane'])

        valoare_anterioara = request.session.get('produse_per_pagina')
        if valoare_anterioara is not None and valoare_anterioara != produse_per_pagina:
            messages.warning(request, "Ati schimbat numarul de produse pe pagina; e posibil sa fi sarit peste unele produse sau sa le vedeti din nou pe cele deja vizualizate.")
        request.session['produse_per_pagina'] = produse_per_pagina
    elif form.is_bound and not form.is_valid():
        messages.error(request, "Filtrele introduse sunt invalide; au fost ignorate.")

    ordine = coloana if sort == 'a' else f'-{coloana}'
    programe = programe.order_by(ordine)

    paginator = Paginator(programe, produse_per_pagina)
    pagina = paginator.get_page(request.GET.get('pagina'))

    messages.debug(request, f"Numar de produse gasite inainte de paginare: {paginator.count}.")

    if taguri_active or filtre_formular_aplicate:
        if paginator.count > 0:
            messages.success(request, f"Filtrarea a returnat {paginator.count} produse.")
        else:
            messages.warning(request, "Nu exista programe care sa corespunda filtrelor selectate.")

    for program in pagina.object_list:
        taguri_program = []
        for tag in program.taguri:
            taguri_dupa_click = taguri_active if tag in taguri_active else taguri_active + [tag]
            taguri_program.append({
                'nume': tag,
                'querystring': construieste_querystring(request, sort, coloana, taguri_dupa_click)
            })
        program.taguri_cu_link = taguri_program

    taguri_active_cu_link = []
    for tag in taguri_active:
        taguri_ramase = [t for t in taguri_active if t != tag]
        taguri_active_cu_link.append({
            'nume': tag,
            'querystring': construieste_querystring(request, sort, coloana, taguri_ramase)
        })

    taguri_disponibile_cu_link = []
    for tag in TAGURI_DISPONIBILE:
        if tag not in taguri_active:
            taguri_disponibile_cu_link.append({
                'nume': tag,
                'querystring': construieste_querystring(request, sort, coloana, taguri_active + [tag])
            })

    linkuri_sortare = {}
    for camp in COLOANE_PERMISE:
        sens_nou = 'd' if (coloana == camp and sort == 'a') else 'a'
        linkuri_sortare[camp] = construieste_querystring(request, sens_nou, camp, taguri_active)

    querystring_anterioara = None
    if pagina.has_previous():
        querystring_anterioara = construieste_querystring(request, sort, coloana, taguri_active, pagina.previous_page_number())

    querystring_urmatoare = None
    if pagina.has_next():
        querystring_urmatoare = construieste_querystring(request, sort, coloana, taguri_active, pagina.next_page_number())

    return {
        'programe': pagina.object_list,
        'pagina': pagina,
        'paginator': paginator,
        'sort': sort,
        'coloana': coloana,
        'taguri_active': taguri_active_cu_link,
        'taguri_disponibile': taguri_disponibile_cu_link,
        'linkuri_sortare': linkuri_sortare,
        'querystring_anterioara': querystring_anterioara,
        'querystring_urmatoare': querystring_urmatoare,
        'stoc_min': settings.STOC_MIN,
        'form': form,
        'nr_coloane': nr_coloane,
    }


def lista_produse(request):
    Accesare(request.META.get('REMOTE_ADDR'), request.get_full_path(), dict(request.GET))
    context = filtreaza_sorteaza_pagineaza(request, ProgramAntrenament.objects.all())
    return render(request, 'magazin/produse.html', context)


def produse_categorie(request, nume_categorie):
    Accesare(request.META.get('REMOTE_ADDR'), request.get_full_path(), dict(request.GET))
    categorie = get_object_or_404(Categorie, nume_categorie=nume_categorie)
    context = filtreaza_sorteaza_pagineaza(request, ProgramAntrenament.objects.filter(categorie=categorie), categorie=categorie)
    context['categorie'] = categorie
    return render(request, 'magazin/produse.html', context)


def detaliu_produs(request, id_program):
    Accesare(request.META.get('REMOTE_ADDR'), request.get_full_path(), dict(request.GET))
    program = get_object_or_404(ProgramAntrenament, id=id_program)

    logger.debug(f"Detalii produs {program.id}: stoc={program.stoc}, nr_taguri={len(program.taguri)}")
    messages.debug(request, f"Programul {program.id} are stoc {program.stoc} si {len(program.taguri)} taguri.")

    if program.stoc < settings.STOC_MIN:
        messages.warning(request, f"Stoc limitat pentru acest produs ({program.stoc} bucati ramase).")

    taguri_program = []
    for tag in program.taguri:
        taguri_program.append({
            'nume': tag,
            'querystring': construieste_querystring(request, 'a', 'nume', [tag])
        })

    produse_similare = ProgramAntrenament.objects.filter(categorie=program.categorie).exclude(id=program.id).order_by('?')[:settings.NR_PRODUSE_SIMILARE]

    if produse_similare:
        messages.success(request, f"Au fost identificate {len(produse_similare)} produse similare in aceeasi categorie.")

    context = {
        'program': program,
        'taguri_program': taguri_program,
        'produse_similare': produse_similare,
        'stoc_min': settings.STOC_MIN,
    }
    return render(request, 'magazin/detaliu_produs.html', context)


FOLDER_MESAJE_NEREZOLVATE = os.path.join(settings.BASE_DIR, 'magazin', 'Mesaje_nerezolvate')


def asigura_folder(cale):
    try:
        os.listdir(cale)
    except FileNotFoundError:
        try:
            os.makedirs(cale)
        except OSError as e:
            logger.critical(f"Nu s-a putut crea folderul {cale}: {e}")
            raise


def salveaza_mesaj_contact(request, form):
    date = dict(form.cleaned_data)
    date.pop('email_confirmare', None)

    data_nasterii = date.pop('data_nasterii')
    ani, luni = calculeaza_varsta_ani_luni(data_nasterii)
    date['varsta'] = f"{ani} ani si {luni} luni"

    date['mesaj'] = proceseaza_mesaj_html(date['mesaj'])

    tip_mesaj = date.pop('tip_mesaj')
    departament = date.pop('departament')
    date['tip_mesaj'] = tip_mesaj.nume
    date['departament'] = departament.nume
    date['urgent'] = date['min_zile_asteptare'] == tip_mesaj.min_zile_asteptare

    asigura_folder(FOLDER_MESAJE_NEREZOLVATE)
    folder_departament = os.path.join(FOLDER_MESAJE_NEREZOLVATE, departament.nume)
    asigura_folder(folder_departament)

    timestamp = int(time.time())

    for camp_imagine in ['imagine1', 'imagine2', 'imagine3']:
        fisier_imagine = date.get(camp_imagine)
        if fisier_imagine:
            nume_fisier_imagine = f"mesaj_{timestamp}_{camp_imagine}_{fisier_imagine.name.replace(' ', '_')}"
            cale_imagine = os.path.join(folder_departament, nume_fisier_imagine)
            with open(cale_imagine, 'wb') as fisier_disc:
                for bucata in fisier_imagine.chunks():
                    fisier_disc.write(bucata)
            date[camp_imagine] = os.path.join(departament.nume, nume_fisier_imagine)
        else:
            date[camp_imagine] = None

    date['ip'] = getattr(request, 'ip', None)
    date['data_sosire'] = datetime.datetime.now().isoformat()

    sufix = '_urgent' if date['urgent'] else ''
    nume_fisier = f"mesaj_{timestamp}{sufix}.json"
    cale_fisier = os.path.join(folder_departament, nume_fisier)
    try:
        with open(cale_fisier, 'w', encoding='utf-8') as fisier_json:
            json.dump(date, fisier_json, ensure_ascii=False, indent=2, default=str)
    except OSError as e:
        logger.critical(f"Eroare critica la salvarea mesajului de contact in {cale_fisier}: {e}")
        raise

    return cale_fisier


def contact(request):
    Accesare(request.META.get('REMOTE_ADDR'), request.get_full_path(), dict(request.GET))

    mapare_tip_departament = {}
    for tip in TipMesaj.objects.all():
        mapare_tip_departament[tip.id] = [{'id': d.id, 'nume': d.nume} for d in tip.departamente.all()]

    if request.method == 'POST':
        form = ContactForm(request.POST, request.FILES)
        if form.is_valid():
            salveaza_mesaj_contact(request, form)
            messages.success(request, "Mesajul dumneavoastra a fost validat cu succes. Multumim!")
            form = ContactForm(initial={'cod_cerere': genereaza_cod_cerere()})
    else:
        form = ContactForm(initial={'cod_cerere': genereaza_cod_cerere()})

    context = {
        'form': form,
        'mapare_tip_departament_json': json.dumps(mapare_tip_departament),
    }
    return render(request, 'magazin/contact.html', context)


def pagina_mesaje(request):
    Accesare(request.META.get('REMOTE_ADDR'), request.get_full_path(), dict(request.GET))

    nume_departament = request.GET.get('departament', '')

    def filtru_int(valoare):
        try:
            return int(valoare)
        except (TypeError, ValueError):
            return None

    an = filtru_int(request.GET.get('an'))
    luna = filtru_int(request.GET.get('luna'))
    zi = filtru_int(request.GET.get('zi'))

    mesaje = []
    if nume_departament:
        folder_departament = os.path.join(FOLDER_MESAJE_NEREZOLVATE, nume_departament)
        try:
            nume_fisiere = sorted(os.listdir(folder_departament))
        except FileNotFoundError:
            nume_fisiere = []

        for nume_fisier in nume_fisiere:
            if not nume_fisier.endswith('.json'):
                continue
            with open(os.path.join(folder_departament, nume_fisier), encoding='utf-8') as fisier_json:
                mesaj = json.load(fisier_json)

            data_sosire = datetime.datetime.fromisoformat(mesaj.get('data_sosire'))
            if an and data_sosire.year != an:
                continue
            if luna and data_sosire.month != luna:
                continue
            if zi and data_sosire.day != zi:
                continue

            mesaje.append(mesaj)

    context = {
        'mesaje': mesaje,
        'nume_departament': nume_departament,
        'departamente': Departament.objects.all(),
    }
    return render(request, 'magazin/mesaje.html', context)


def adauga_program(request):
    Accesare(request.META.get('REMOTE_ADDR'), request.get_full_path(), dict(request.GET))

    if request.method == 'POST':
        form = AdaugaProgramForm(request.POST)
        if form.is_valid():
            program = form.save(commit=False)
            pret_cost = form.cleaned_data['pret_cost']
            procent_adaos = form.cleaned_data['procent_adaos']
            program.pret = round(pret_cost * (1 + procent_adaos / 100), 2)
            program.stoc = form.cleaned_data['numar_licente']
            program.save()
            form.save_m2m()
            messages.success(request, f"Programul '{program.nume}' a fost adaugat cu succes.")
            return redirect(program.get_absolute_url())
    else:
        form = AdaugaProgramForm()

    return render(request, 'magazin/adauga_program.html', {'form': form})


def pagina_in_lucru(request):
    Accesare(request.META.get('REMOTE_ADDR'), request.get_full_path(), dict(request.GET))
    return render(request, 'magazin/in_lucru.html')




def trimite_email():
    try:
        send_mail(
            subject='Salutare!',
            message='Salut. Ce mai faci?',
            html_message='<h1>Salut</h1><p>Ce mai faci?</p>',
            from_email='program.antrenament.ic@gmail.com',
            recipient_list=['iulian.coroban62@gmail.com'],
            fail_silently=False,
        )
    except Exception as e:
        logger.error(f"Eroare la trimiterea emailului de salut: {e}")



def fisier_pdf(vect_ids):
    try:
        cod_html = render_to_string("magazin/template.html", {})
        html = HTML(string=cod_html)
        print(cod_html)
        html.write_pdf("temp.pdf")
    except Exception as e:
        print(f"Eroare: {e}")
        logger.error("Eroare")


def construieste_date_sesiune(utilizator):
    date = {
        'username': utilizator.username,
        'first_name': utilizator.first_name,
        'last_name': utilizator.last_name,
        'email': utilizator.email,
        'telefon': utilizator.telefon,
        'data_nasterii': utilizator.data_nasterii.isoformat() if utilizator.data_nasterii else None,
        'tara': utilizator.tara,
    }
    try:
        profil = utilizator.profil
        date.update({
            'judet': profil.judet,
            'oras': profil.oras,
            'strada': profil.strada,
            'cod_postal': profil.cod_postal,
        })
    except Profil.DoesNotExist:
        pass
    return date


def trimite_email_confirmare(request, utilizator):
    link_confirmare = request.build_absolute_uri(reverse('confirma_email', args=[utilizator.cod]))
    context = {
        'utilizator': utilizator,
        'link_confirmare': link_confirmare,
        'ore_valabilitate': settings.VALABILITATE_COD_ORE,
    }
    text_simplu = render_to_string('magazin/email/confirmare_email.txt', context)
    html = render_to_string('magazin/email/confirmare_email.html', context)

    email = EmailMultiAlternatives(
        subject='Bine ai venit la HypertrophyLab - confirma adresa de email',
        body=text_simplu,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[utilizator.email],
    )
    email.attach_alternative(html, 'text/html')

    cale_logo = os.path.join(settings.BASE_DIR, 'magazin', 'static', 'imagini', 'logo.png')
    with open(cale_logo, 'rb') as fisier_logo:
        imagine_logo = MIMEImage(fisier_logo.read())
    imagine_logo.add_header('Content-ID', '<logo_hypertrophylab>')
    imagine_logo.add_header('Content-Disposition', 'inline', filename='logo.png')
    email.attach(imagine_logo)

    try:
        email.send(fail_silently=False)
    except Exception as e:
        logger.error(f"Eroare la trimiterea emailului de confirmare catre {utilizator.email}: {e}")


def inregistrare(request):
    if request.method == 'POST':
        form = InregistrareForm(request.POST)
        if form.is_valid():
            utilizator = form.save()
            trimite_email_confirmare(request, utilizator)
            logger.info(f"Utilizator nou inregistrat: {utilizator.username}")
            messages.success(request, "Contul a fost creat cu succes. Verificati emailul pentru a confirma adresa.")
            return redirect('login')
        else:
            messages.error(request, "Formularul de inregistrare contine erori.")
    else:
        form = InregistrareForm()
    return render(request, 'magazin/inregistrare.html', {'form': form})


def autentificare(request):
    utilizator_neconfirmat = None
    if request.method == 'POST':
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            utilizator = form.get_user()
            autentifica_utilizator(request, utilizator)
            if form.cleaned_data.get('tine_minte'):
                request.session.set_expiry(86400)
            else:
                request.session.set_expiry(0)
            request.session['date_utilizator'] = construieste_date_sesiune(utilizator)
            messages.success(request, f"Bine ai venit, {utilizator.username}!")
            return redirect('profil')
        else:
            utilizator_candidat = form.get_user()
            if utilizator_candidat and not utilizator_candidat.email_confirmat:
                utilizator_neconfirmat = utilizator_candidat
                logger.warning(f"Tentativa de login cu email neconfirmat: {utilizator_candidat.username}")
            else:
                logger.warning(f"Autentificare esuata pentru username={request.POST.get('username')}")
            messages.error(request, "Autentificare esuata. Verificati numele de utilizator si parola.")
    else:
        form = LoginForm(request)
    return render(request, 'magazin/login.html', {'form': form, 'utilizator_neconfirmat': utilizator_neconfirmat})


def confirma_email(request, cod):
    try:
        utilizator = Utilizator.objects.get(cod=cod)
    except Utilizator.DoesNotExist:
        return render(request, 'magazin/confirmare_email.html', {'stare': 'invalid'})

    if utilizator.email_confirmat:
        return render(request, 'magazin/confirmare_email.html', {'stare': 'deja_confirmat', 'utilizator': utilizator})

    limita = utilizator.cod_generat_la + datetime.timedelta(hours=settings.VALABILITATE_COD_ORE)
    if timezone.now() > limita:
        return render(request, 'magazin/confirmare_email.html', {'stare': 'expirat', 'utilizator': utilizator})

    utilizator.email_confirmat = True
    utilizator.save()
    logger.info(f"Email confirmat pentru utilizatorul {utilizator.username}")
    messages.success(request, "Adresa de email a fost confirmata cu succes.")
    return render(request, 'magazin/confirmare_email.html', {'stare': 'confirmat', 'utilizator': utilizator})


def retrimite_confirmare(request, username):
    utilizator = get_object_or_404(Utilizator, username=username)
    if utilizator.email_confirmat:
        messages.info(request, "Adresa de email a fost deja confirmata.")
        return redirect('login')

    utilizator.cod = genereaza_cod_confirmare()
    utilizator.cod_generat_la = timezone.now()
    utilizator.save()
    trimite_email_confirmare(request, utilizator)
    messages.success(request, "Un nou email de confirmare a fost trimis.")
    return redirect('login')


def delogare(request):
    delogheaza_utilizator(request)
    messages.success(request, "V-ati delogat cu succes.")
    return redirect('index')


@login_required
def profil(request):
    date_utilizator = request.session.get('date_utilizator', {})
    return render(request, 'magazin/profil.html', {'date_utilizator': date_utilizator})


@login_required
def schimba_parola(request):
    if request.method == 'POST':
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            utilizator = form.save()
            update_session_auth_hash(request, utilizator)
            messages.success(request, "Parola a fost schimbata cu succes.")
            return redirect('profil')
        else:
            messages.error(request, "Parola nu a putut fi schimbata. Verificati erorile de mai jos.")
    else:
        form = PasswordChangeForm(request.user)
    return render(request, 'magazin/schimba_parola.html', {'form': form})


@login_required
def actualizeaza_date(request):
    utilizator = request.user
    try:
        profil_obj = utilizator.profil
    except Profil.DoesNotExist:
        profil_obj = None

    if request.method == 'POST':
        form = ActualizeazaDateForm(request.POST, instance=utilizator, profil_instance=profil_obj)
        if form.is_valid():
            form.save()
            request.session['date_utilizator'] = construieste_date_sesiune(utilizator)
            messages.success(request, "Datele au fost actualizate cu succes.")
            return redirect('profil')
        else:
            messages.error(request, "Datele introduse contin erori.")
    else:
        initial = {}
        if profil_obj:
            initial = {
                'judet': profil_obj.judet,
                'oras': profil_obj.oras,
                'strada': profil_obj.strada,
                'cod_postal': profil_obj.cod_postal,
            }
        form = ActualizeazaDateForm(instance=utilizator, initial=initial, profil_instance=profil_obj)

    return render(request, 'magazin/actualizeaza_date.html', {'form': form})


def raspuns_403(request, titlu="", mesaj_personalizat=""):
    request.session['nr_accesari_403'] = request.session.get('nr_accesari_403', 0) + 1
    context = {
        'titlu': titlu,
        'mesaj_personalizat': mesaj_personalizat,
        'nr_accesari_403': request.session['nr_accesari_403'],
        'n_max_403': settings.N_MAX_403,
    }
    return HttpResponseForbidden(render_to_string('magazin/403.html', context, request=request))


def interzis(request):
    return raspuns_403(request, mesaj_personalizat="Nu ai dreptul sa accesezi aceasta pagina.")
