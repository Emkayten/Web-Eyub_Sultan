from django.urls import path

from . import views

urlpatterns = [
    path('', views.startseite, name='startseite'),
    path('neuigkeiten/', views.neuigkeiten_liste, name='neuigkeiten_liste'),
    path('neuigkeit/<int:pk>/', views.neuigkeit_detail, name='neuigkeit_detail'),
    path('kontakt/', views.kontakt_view, name='kontakt'),
    path('kontakt/danke/', views.kontakt_danke, name='kontakt_danke'),
    path('impressum/', views.impressum, name='impressum'),
    path('datenschutz/', views.datenschutz, name='datenschutz'),
]
