from django.shortcuts import render

from .models import VorstandMitglied

GRUPPEN = [
    ('leiter', 'Leitung'),
    ('verwaltung', 'Verwaltung'),
    ('vorstand', 'Vorstand'),
]


def vorstand_view(request):
    gruppen = [
        (titel, VorstandMitglied.objects.filter(rolle=rolle))
        for rolle, titel in GRUPPEN
    ]
    return render(request, 'gemeinde/vorstand.html', {
        'gruppen': gruppen,
        'ueberschrift': 'Unser Vorstand',
        'einleitung': 'Lernen Sie die Menschen kennen, die sich engagiert für die Belange unserer Gemeinde '
                      'einsetzen und mit Herz und Verantwortung unsere Moschee leiten.',
    })


def beauftragte_view(request):
    return render(request, 'gemeinde/vorstand.html', {
        'gruppen': [('Unsere Beauftragten', VorstandMitglied.objects.filter(rolle='beauftragte'))],
        'ueberschrift': 'Unsere Beauftragten',
        'einleitung': 'Unsere Beauftragten sind Ihre Ansprechpartner für einzelne Aufgabenbereiche der Gemeinde.',
        'leer_text': 'Die Beauftragten werden in Kürze hier vorgestellt.',
    })
