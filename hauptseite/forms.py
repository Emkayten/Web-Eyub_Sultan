from django import forms

from .models import KontaktNachricht


class KontaktForm(forms.ModelForm):
    datenschutz = forms.BooleanField(
        label="Ich habe die Datenschutzerklärung gelesen und stimme zu, dass meine Angaben zur Beantwortung meiner Anfrage gespeichert werden.",
        required=True,
    )

    class Meta:
        model = KontaktNachricht
        fields = ['name', 'email', 'nachricht']
        widgets = {
            'name': forms.TextInput(attrs={'autocomplete': 'name'}),
            'email': forms.EmailInput(attrs={'autocomplete': 'email'}),
            'nachricht': forms.Textarea(attrs={'rows': 5, 'maxlength': 5000}),
        }
