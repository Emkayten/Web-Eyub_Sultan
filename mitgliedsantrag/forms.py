import base64
import binascii
import io

from django import forms
from PIL import Image
from stdnum import bic as stdnum_bic
from stdnum import iban as stdnum_iban

from .models import Mitgliedsantrag

MAX_SIGNATURE_BYTES = 1024 * 1024  # 1 MB reicht für eine Unterschrift locker
DATA_URL_PREFIX = "data:image/png;base64,"


def decode_signature(data_url: str) -> bytes:
    """Prüft eine Unterschrift aus dem Canvas (data:image/png;base64,...) und gibt PNG-Bytes zurück."""
    if not data_url or not data_url.startswith(DATA_URL_PREFIX):
        raise forms.ValidationError("Ungültige Unterschrift.")
    encoded = data_url[len(DATA_URL_PREFIX):]
    if len(encoded) > MAX_SIGNATURE_BYTES * 4 // 3 + 4:
        raise forms.ValidationError("Die Unterschrift ist zu groß.")
    try:
        raw = base64.b64decode(encoded, validate=True)
    except (binascii.Error, ValueError):
        raise forms.ValidationError("Ungültige Unterschrift.")
    try:
        with Image.open(io.BytesIO(raw)) as img:
            if img.format != "PNG" or img.width > 4000 or img.height > 2000:
                raise forms.ValidationError("Ungültige Unterschrift.")
            img.verify()
    except forms.ValidationError:
        raise
    except Exception:
        raise forms.ValidationError("Ungültige Unterschrift.")
    return raw


class MitgliedsantragForm(forms.ModelForm):
    BEITRAG_CHOICES = [(str(b), f"{b} €") for b in range(5, 55, 5)]

    # Unterschriften kommen als Data-URL aus dem Canvas (hidden inputs)
    unterschrift_data = forms.CharField(widget=forms.HiddenInput, required=False)
    unterschrift_data_2 = forms.CharField(widget=forms.HiddenInput, required=False)
    abweichender_kontoinhaber = forms.BooleanField(required=False)

    zustimmung_datenschutz = forms.BooleanField(
        required=True, error_messages={"required": "Bitte stimmen Sie der Datenverarbeitung zu."}
    )
    ueber18 = forms.BooleanField(
        required=True, error_messages={"required": "Bitte bestätigen Sie, dass Sie mindestens 18 Jahre alt sind."}
    )
    angaben_korrekt = forms.BooleanField(
        required=True, error_messages={"required": "Bitte bestätigen Sie die Richtigkeit Ihrer Angaben."}
    )

    class Meta:
        model = Mitgliedsantrag
        # Ausdrücklich nur diese Felder – 'bearbeitet', Dateien usw. darf die Öffentlichkeit NICHT setzen
        fields = ["name", "adresse", "mobilnummer", "kontoinhaber", "iban", "bic", "beitrag", "zahlungstermin"]
        widgets = {
            "name": forms.TextInput(attrs={"autocomplete": "name", "maxlength": 255}),
            "adresse": forms.TextInput(attrs={"autocomplete": "street-address", "maxlength": 255}),
            "mobilnummer": forms.TextInput(attrs={"autocomplete": "tel", "inputmode": "tel"}),
            "iban": forms.TextInput(attrs={"autocomplete": "off", "spellcheck": "false"}),
            "bic": forms.TextInput(attrs={"autocomplete": "off", "spellcheck": "false"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Wird automatisch mit dem Namen befüllt, wenn kein abweichender Kontoinhaber angegeben ist
        self.fields["kontoinhaber"].required = False
        self.fields["beitrag"].widget = forms.Select(choices=self.BEITRAG_CHOICES)

    def clean_iban(self):
        iban = (self.cleaned_data.get('iban') or "").replace(" ", "").upper()
        if not stdnum_iban.is_valid(iban):
            raise forms.ValidationError("Bitte eine gültige IBAN angeben.")
        return iban

    def clean_bic(self):
        bic = (self.cleaned_data.get('bic') or "").replace(" ", "").upper()
        if not stdnum_bic.is_valid(bic):
            raise forms.ValidationError("Bitte eine gültige BIC angeben (8 oder 11 Zeichen).")
        return bic

    def clean_unterschrift_data(self):
        data = self.cleaned_data.get("unterschrift_data")
        if not data:
            raise forms.ValidationError("Bitte unterschreiben Sie den Antrag.")
        return decode_signature(data)

    def clean_unterschrift_data_2(self):
        data = self.cleaned_data.get("unterschrift_data_2")
        return decode_signature(data) if data else None

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("abweichender_kontoinhaber"):
            if not (cleaned.get("kontoinhaber") or "").strip():
                self.add_error("kontoinhaber", "Bitte den Namen des Kontoinhabers angeben.")
            if not cleaned.get("unterschrift_data_2") and "unterschrift_data_2" not in self.errors:
                self.add_error("unterschrift_data_2", "Bei abweichendem Kontoinhaber muss dieser ebenfalls unterschreiben.")
        else:
            # Ohne abweichenden Kontoinhaber ist der Antragsteller selbst Kontoinhaber
            if cleaned.get("name"):
                cleaned["kontoinhaber"] = cleaned["name"]
                self.instance.kontoinhaber = cleaned["name"]
            cleaned["unterschrift_data_2"] = None
        return cleaned
