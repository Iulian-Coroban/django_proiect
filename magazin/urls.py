from django.urls import path, re_path
from . import views

urlpatterns = [
    path('', views.index, name="index"),
    path('info', views.info, name="info"),
    path('log', views.afis_log, name="log"),
    path('istoric', views.istoric, name="istoric"),
    path('despre', views.despre, name="despre"),
    path('produse', views.lista_produse, name="produse"),
    path('produse/<int:id_program>', views.detaliu_produs, name="detaliu_produs"),
    path('adauga_program', views.adauga_program, name="adauga_program"),
    path('categorii/<str:nume_categorie>', views.produse_categorie, name="produse_categorie"),
    path('contact', views.contact, name="contact"),
    path('mesaje', views.pagina_mesaje, name="mesaje"),
    path('cos_virtual', views.pagina_in_lucru, name="cos_virtual"),
    path('inregistrare', views.inregistrare, name="inregistrare"),
    path('login', views.autentificare, name="login"),
    path('logout', views.delogare, name="logout"),
    path('profil', views.profil, name="profil"),
    path('schimba_parola', views.schimba_parola, name="schimba_parola"),
    path('actualizeaza_date', views.actualizeaza_date, name="actualizeaza_date"),
    path('interzis', views.interzis, name="interzis"),
    path('confirma_mail/<str:cod>/', views.confirma_email, name="confirma_email"),
    path('retrimite_confirmare/<str:username>/', views.retrimite_confirmare, name="retrimite_confirmare"),
    re_path(r'^accesare(?P<id_accesare>\d+)$', views.detalii_accesare, name="detalii_accesare"),
]