from django.shortcuts import render
from django.http import HttpResponse, HttpResponseBadRequest
import datetime
from django.core.mail import send_mail
import logging
from django.template.loader import render_to_string
from weasyprint import HTML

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
    return render(request, 'index.html')

def info(request):
    fisier_pdf([])
    trimite_email()
    ip_client = request.ip if hasattr(request, 'ip') else request.META.get('REMOTE_ADDR')
    accesare_curenta = Accesare(ip_client, request.get_full_path(), dict(request.GET))
    parametru_data = request.GET.get('data', '')
    html_sectiune_data = accesare_curenta.calculeaza_data(parametru_data)
    return render(request, 'info.html', {'sectiune_data': html_sectiune_data})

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

    return render(request, 'log.html', {'continut_log': html_content})

def istoric(request):
    Accesare(request.META.get('REMOTE_ADDR'), request.get_full_path(), dict(request.GET))
    return render(request, 'istoric.html')

def despre(request):
    Accesare(request.META.get('REMOTE_ADDR'), request.get_full_path(), dict(request.GET))
    return render(request, 'despre.html')
    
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

def pagina_in_lucru(request):
    Accesare(request.META.get('REMOTE_ADDR'), request.get_full_path(), dict(request.GET))
    return render(request, 'in_lucru.html')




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
        cod_html = render_to_string("template.html", {})
        html = HTML(string=cod_html)
        print(cod_html)
        html.write_pdf("temp.pdf")
    except Exception as e:
        print(f"Eroare: {e}")
        logger.error("Eroare")
