from django.shortcuts import render, get_object_or_404
from django.http import HttpResponse, HttpResponseBadRequest, QueryDict
from django.conf import settings
from django.core.paginator import Paginator
import datetime
from django.core.mail import send_mail
import logging
from django.template.loader import render_to_string
from weasyprint import HTML
from .models import ProgramAntrenament, Categorie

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


def construieste_querystring(sort, coloana, taguri, pagina=None):
    parametri = QueryDict(mutable=True)
    parametri['sort'] = sort
    parametri['coloana'] = coloana
    for tag in taguri:
        parametri.appendlist('tag', tag)
    if pagina:
        parametri['pagina'] = pagina
    return parametri.urlencode()


def filtreaza_sorteaza_pagineaza(request, programe):
    coloana = request.GET.get('coloana')
    if coloana not in COLOANE_PERMISE:
        coloana = 'nume'

    sort = request.GET.get('sort')
    if sort not in ('a', 'd'):
        sort = 'a'

    taguri_active = request.GET.getlist('tag')

    if taguri_active:
        programe = programe.filter(taguri__contains=taguri_active)

    ordine = coloana if sort == 'a' else f'-{coloana}'
    programe = programe.order_by(ordine)

    paginator = Paginator(programe, settings.PROD_PER_PAG)
    pagina = paginator.get_page(request.GET.get('pagina'))

    for program in pagina.object_list:
        taguri_program = []
        for tag in program.taguri:
            taguri_dupa_click = taguri_active if tag in taguri_active else taguri_active + [tag]
            taguri_program.append({
                'nume': tag,
                'querystring': construieste_querystring(sort, coloana, taguri_dupa_click)
            })
        program.taguri_cu_link = taguri_program

    taguri_active_cu_link = []
    for tag in taguri_active:
        taguri_ramase = [t for t in taguri_active if t != tag]
        taguri_active_cu_link.append({
            'nume': tag,
            'querystring': construieste_querystring(sort, coloana, taguri_ramase)
        })

    taguri_disponibile_cu_link = []
    for tag in TAGURI_DISPONIBILE:
        if tag not in taguri_active:
            taguri_disponibile_cu_link.append({
                'nume': tag,
                'querystring': construieste_querystring(sort, coloana, taguri_active + [tag])
            })

    linkuri_sortare = {}
    for camp in COLOANE_PERMISE:
        sens_nou = 'd' if (coloana == camp and sort == 'a') else 'a'
        linkuri_sortare[camp] = construieste_querystring(sens_nou, camp, taguri_active)

    querystring_anterioara = None
    if pagina.has_previous():
        querystring_anterioara = construieste_querystring(sort, coloana, taguri_active, pagina.previous_page_number())

    querystring_urmatoare = None
    if pagina.has_next():
        querystring_urmatoare = construieste_querystring(sort, coloana, taguri_active, pagina.next_page_number())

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
    }


def lista_produse(request):
    Accesare(request.META.get('REMOTE_ADDR'), request.get_full_path(), dict(request.GET))
    context = filtreaza_sorteaza_pagineaza(request, ProgramAntrenament.objects.all())
    return render(request, 'magazin/produse.html', context)


def produse_categorie(request, nume_categorie):
    Accesare(request.META.get('REMOTE_ADDR'), request.get_full_path(), dict(request.GET))
    categorie = get_object_or_404(Categorie, nume_categorie=nume_categorie)
    context = filtreaza_sorteaza_pagineaza(request, ProgramAntrenament.objects.filter(categorie=categorie))
    context['categorie'] = categorie
    return render(request, 'magazin/produse.html', context)


def detaliu_produs(request, id_program):
    Accesare(request.META.get('REMOTE_ADDR'), request.get_full_path(), dict(request.GET))
    program = get_object_or_404(ProgramAntrenament, id=id_program)

    taguri_program = []
    for tag in program.taguri:
        taguri_program.append({
            'nume': tag,
            'querystring': construieste_querystring('a', 'nume', [tag])
        })

    produse_similare = ProgramAntrenament.objects.filter(categorie=program.categorie).exclude(id=program.id).order_by('?')[:settings.NR_PRODUSE_SIMILARE]

    context = {
        'program': program,
        'taguri_program': taguri_program,
        'produse_similare': produse_similare,
        'stoc_min': settings.STOC_MIN,
    }
    return render(request, 'magazin/detaliu_produs.html', context)


def pagina_in_lucru(request):
    Accesare(request.META.get('REMOTE_ADDR'), request.get_full_path(), dict(request.GET))
    return render(request, 'magazin/in_lucru.html')




def trimite_email():
    send_mail(
        subject='Salutare!',
        message='Salut. Ce mai faci?',
        html_message='<h1>Salut</h1><p>Ce mai faci?</p>',
        from_email='program.antrenament.ic@gmail.com',
        recipient_list=['iulian.coroban62@gmail.com'],
        fail_silently=False,
    )



def fisier_pdf(vect_ids):
    try:
        cod_html = render_to_string("magazin/template.html", {})
        html = HTML(string=cod_html)
        print(cod_html)
        html.write_pdf("temp.pdf")
    except Exception as e:
        print(f"Eroare: {e}")
        logger.error("Eroare")
