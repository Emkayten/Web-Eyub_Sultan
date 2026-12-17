from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models

telefon_validator = RegexValidator(
    regex=r'^[0-9+() /-]{6,20}$',
    message="Bitte eine gültige Telefonnummer eingeben (nur Ziffern, +, (), /, - und Leerzeichen).",
)


class RaumvermietungsAnfrage(models.Model):
    name = models.CharField("Name", max_length=100)
    telefonnummer = models.CharField("Telefonnummer", max_length=20, validators=[telefon_validator])
    email = models.EmailField("E-Mail-Adresse")
    anlass = models.CharField("Anlass (z. B. Hochzeit, Mevlid, Versammlung)", max_length=150, blank=True)
    wunschdatum = models.DateField("Wunschdatum", null=True, blank=True)
    uhrzeit_von = models.TimeField("Uhrzeit von", null=True, blank=True)
    uhrzeit_bis = models.TimeField("Uhrzeit bis", null=True, blank=True)
    anzahl_gaeste = models.PositiveIntegerField(
        "Anzahl der Gäste", validators=[MinValueValidator(1), MaxValueValidator(2000)]
    )
    nachricht = models.TextField("Nachricht", max_length=3000, blank=True)
    erstellt_am = models.DateTimeField(auto_now_add=True)
    bearbeitet = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Raumvermietungsanfrage"
        verbose_name_plural = "Raumvermietungsanfragen"
        ordering = ["-erstellt_am"]

    def __str__(self):
        return f"{self.name} ({self.email})"
