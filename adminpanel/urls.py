from django.urls import path

from . import views

urlpatterns = [
    path('', views.admin_dashboard, name='admin_dashboard'),
    path('benutzerverwaltung/', views.benutzerverwaltung, name='admin_benutzerverwaltung'),
    path('benutzer/hinzufuegen/', views.benutzer_hinzufuegen, name='admin_benutzer_hinzufuegen'),
    path('benutzer/<int:user_id>/aktion/', views.benutzer_aktion, name='admin_benutzer_aktion'),
    path('benutzer/<int:user_id>/passwort/', views.benutzer_passwort, name='admin_benutzer_passwort'),
    path('downloads/', views.downloads_verwaltung, name='admin_downloads'),
    path('neuigkeiten/', views.neuigkeiten_verwaltung, name='admin_neuigkeiten'),
    path('kontakt/', views.kontakt_verwaltung, name='admin_kontakt'),
    path('fuehrung/', views.fuehrung_verwaltung, name='admin_fuehrung'),
    path('raumvermietung/', views.raumvermietung_verwaltung, name='admin_raumvermietung'),
    path('mitgliedsantrag/', views.mitgliedsantrag_verwaltung, name='admin_mitgliedsantrag'),
    path('mitgliedsantrag/<int:pk>/pdf/', views.mitgliedsantrag_pdf, name='admin_mitgliedsantrag_pdf'),
    path('vorstand/', views.vorstand_verwaltung, name='admin_vorstand'),
    path('kalender/', views.kalender_adminpanel, name='admin_kalender'),
]
