from django import forms
from .models import Moscheefuehrung
from django.utils import timezone
from datetime import time

class MoscheefuehrungForm(forms.ModelForm):
    datenschutz = forms.BooleanField(
        label="Ich habe die Datenschutzerklärung gelesen und stimme der Verarbeitung meiner Angaben zur Bearbeitung der Anmeldung zu.",
        required=True,
    )

    class Meta:
        model = Moscheefuehrung
        fields = [
            'einrichtung',
            'ansprechperson',
            'email',
            'telefon',
            'teilnehmerzahl',
            'wunschtermin',
            'uhrzeit',
            'nachricht',
        ]
        widgets = {
            'wunschtermin': forms.DateInput(
                attrs={
                    'type': 'date',
                },
                format='%Y-%m-%d',
            ),
            'uhrzeit': forms.TimeInput(
                attrs={
                    'type': 'time',
                    'step': 900,  # 900 Sekunden = 15 Minuten
                    'min': '09:00',
                    'max': '20:00',
                },
                format='%H:%M',
            ),
            'nachricht': forms.Textarea(attrs={'rows': 4, 'maxlength': 3000}),
            'telefon': forms.TextInput(attrs={'placeholder': 'z. B. +49 123 4567890'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # 'min' bei jedem Aufruf neu setzen (sonst bliebe das Datum vom Serverstart stehen)
        self.fields['wunschtermin'].widget.attrs['min'] = timezone.localdate().isoformat()
        self.fields['teilnehmerzahl'].widget.attrs.update({'min': 1, 'max': 500})

    def clean_teilnehmerzahl(self):
        anzahl = self.cleaned_data.get('teilnehmerzahl')
        if anzahl is not None and not (1 <= anzahl <= 500):
            raise forms.ValidationError("Bitte eine Teilnehmerzahl zwischen 1 und 500 angeben.")
        return anzahl

    def clean_wunschtermin(self):
        datum = self.cleaned_data.get('wunschtermin')
        if datum and datum < timezone.localdate():
            raise forms.ValidationError("Der Wunschtermin muss in der Zukunft liegen.")
        return datum

    def clean_uhrzeit(self):
        uhrzeit = self.cleaned_data.get('uhrzeit')
        if uhrzeit:
            # Uhrzeit nur zwischen 9:00 und 20:00 Uhr
            if not (time(9, 0) <= uhrzeit <= time(20, 0)):
                raise forms.ValidationError("Die Uhrzeit muss zwischen 9:00 und 20:00 Uhr liegen.")
            # Minuten müssen 00, 15, 30 oder 45 sein
            if uhrzeit.minute not in (0, 15, 30, 45):
                raise forms.ValidationError("Die Minuten müssen 00, 15, 30 oder 45 sein.")
        return uhrzeit
