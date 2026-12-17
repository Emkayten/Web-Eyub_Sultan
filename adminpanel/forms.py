from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.validators import FileExtensionValidator

from accounts.models import Role
from downloads.models import Download
from eyup_sultan_moschee.security import validate_file_size
from gemeinde.models import VorstandMitglied
from hauptseite.models import Neuigkeit
from kalender.models import Event

BILD_ENDUNGEN = ["jpg", "jpeg", "png", "webp", "gif"]


class NeuigkeitForm(forms.ModelForm):
    class Meta:
        model = Neuigkeit
        fields = ["titel", "inhalt", "bild", "erstellt_am"]
        labels = {"erstellt_am": "Datum"}
        widgets = {
            "inhalt": forms.Textarea(attrs={"rows": 8}),
            "erstellt_am": forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
        }

    def clean_bild(self):
        bild = self.cleaned_data.get("bild")
        if bild and hasattr(bild, "size"):
            validate_file_size(bild)
            FileExtensionValidator(BILD_ENDUNGEN)(bild)
        return bild


class VorstandForm(forms.ModelForm):
    class Meta:
        model = VorstandMitglied
        fields = ["name", "aufgabe", "rolle", "geschlecht", "reihenfolge", "bild"]
        widgets = {"aufgabe": forms.Textarea(attrs={"rows": 3})}

    def clean_bild(self):
        bild = self.cleaned_data.get("bild")
        if bild and hasattr(bild, "size"):
            validate_file_size(bild)
            FileExtensionValidator(BILD_ENDUNGEN)(bild)
        return bild


class DownloadForm(forms.ModelForm):
    class Meta:
        model = Download
        fields = ["beschreibung", "pdf"]
        labels = {"pdf": "PDF-Datei"}
        widgets = {"pdf": forms.ClearableFileInput(attrs={"accept": "application/pdf"})}


class EventForm(forms.ModelForm):
    class Meta:
        model = Event
        fields = ["title", "date", "start_time", "end_time", "description"]
        labels = {
            "title": "Titel", "date": "Datum", "start_time": "Startzeit",
            "end_time": "Endzeit", "description": "Beschreibung",
        }
        widgets = {
            "date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "start_time": forms.TimeInput(attrs={"type": "time"}, format="%H:%M"),
            "end_time": forms.TimeInput(attrs={"type": "time"}, format="%H:%M"),
            "description": forms.Textarea(attrs={"rows": 3}),
        }

    def clean(self):
        cleaned = super().clean()
        start, ende = cleaned.get("start_time"), cleaned.get("end_time")
        if start and ende and ende <= start:
            self.add_error("end_time", "Die Endzeit muss nach der Startzeit liegen.")
        return cleaned


class _PasswortMixin(forms.Form):
    password1 = forms.CharField(label="Passwort", strip=False,
                                widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}))
    password2 = forms.CharField(label="Passwort bestätigen", strip=False,
                                widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}))

    def _pruefe_passwort(self, user):
        p1, p2 = self.cleaned_data.get("password1"), self.cleaned_data.get("password2")
        if p1 and p2 and p1 != p2:
            self.add_error("password2", "Die Passwörter stimmen nicht überein.")
        elif p1:
            try:
                validate_password(p1, user)
            except forms.ValidationError as e:
                self.add_error("password1", e)


class BenutzerAnlegenForm(_PasswortMixin):
    username = forms.CharField(label="Benutzername", max_length=150,
                               validators=[User.username_validator],
                               help_text="Buchstaben, Ziffern und @/./+/-/_")
    rollen = forms.ModelMultipleChoiceField(
        queryset=Role.objects.all(), required=False, widget=forms.CheckboxSelectMultiple, label="Rollen"
    )
    field_order = ["username", "password1", "password2", "rollen"]

    def clean_username(self):
        username = self.cleaned_data["username"]
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError("Dieser Benutzername ist bereits vergeben.")
        return username

    def clean(self):
        cleaned = super().clean()
        self._pruefe_passwort(User(username=cleaned.get("username") or ""))
        return cleaned


class PasswortSetzenForm(_PasswortMixin):
    def __init__(self, user, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned = super().clean()
        self._pruefe_passwort(self.user)
        return cleaned
