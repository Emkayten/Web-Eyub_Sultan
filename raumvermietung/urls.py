from django.urls import path
from . import views

urlpatterns = [
    path('anfrage/', views.raumvermietung_anfrage, name='raumvermietung_anfrage'),
    path('bestaetigung/', views.raumvermietung_bestaetigung, name='raumvermietung_bestaetigung'),
]
