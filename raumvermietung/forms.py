from django import forms
from django.utils import timezone

from .models import RaumvermietungsAnfrage


class RaumvermietungsForm(forms.ModelForm):
    datenschutz = forms.BooleanField(
        label="Ich habe die Datenschutzerklärung gelesen und stimme der Verarbeitung meiner Angaben zur Bearbeitung der Anfrage zu.",
        required=True,
    )

    class Meta:
        model = RaumvermietungsAnfrage
        fields = ['name', 'telefonnummer', 'email', 'anlass', 'wunschdatum',
                  'uhrzeit_von', 'uhrzeit_bis', 'anzahl_gaeste', 'nachricht']
        widgets = {
            'wunschdatum': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'uhrzeit_von': forms.TimeInput(attrs={'type': 'time'}, format='%H:%M'),
            'uhrzeit_bis': forms.TimeInput(attrs={'type': 'time'}, format='%H:%M'),
            'nachricht': forms.Textarea(attrs={'rows': 4, 'maxlength': 3000}),
            'telefonnummer': forms.TextInput(attrs={'inputmode': 'tel', 'autocomplete': 'tel'}),
            'email': forms.EmailInput(attrs={'autocomplete': 'email'}),
            'name': forms.TextInput(attrs={'autocomplete': 'name'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['wunschdatum'].widget.attrs['min'] = timezone.localdate().isoformat()

    def clean_wunschdatum(self):
        datum = self.cleaned_data.get('wunschdatum')
        if datum and datum < timezone.localdate():
            raise forms.ValidationError("Das Wunschdatum darf nicht in der Vergangenheit liegen.")
        return datum

    def clean(self):
        cleaned = super().clean()
        von, bis = cleaned.get('uhrzeit_von'), cleaned.get('uhrzeit_bis')
        if von and bis and bis <= von:
            self.add_error('uhrzeit_bis', "Die Endzeit muss nach der Startzeit liegen.")
        return cleaned
