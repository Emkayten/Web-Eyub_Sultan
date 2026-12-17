from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models

from .storage import pdf_pfad, private_storage, signatur_pfad

telefon_validator = RegexValidator(
    regex=r'^[0-9+() /-]{6,20}$',
    message="Bitte eine gültige Telefonnummer eingeben (nur Ziffern, +, (), /, - und Leerzeichen).",
)


class Mitgliedsantrag(models.Model):
    name = models.CharField("Name und Vorname", max_length=255)
    adresse = models.CharField("Adresse", max_length=255)
    mobilnummer = models.CharField("Mobilnummer", max_length=20, validators=[telefon_validator])
    kontoinhaber = models.CharField("Kontoinhaber", max_length=255)
    iban = models.CharField("IBAN", max_length=34)
    bic = models.CharField("BIC", max_length=11)
    beitrag = models.DecimalField(
        "Monatlicher Beitrag", max_digits=5, decimal_places=2,
        validators=[MinValueValidator(5), MaxValueValidator(999)],
    )
    zahlungstermin = models.CharField(
        "Zahlungstermin",
        max_length=10,
        choices=[("1.", "1. des Monats"), ("15.", "15. des Monats")],
        default="1."
    )
    unterschrift = models.ImageField(
        "Unterschrift", upload_to=signatur_pfad, storage=private_storage, blank=True, null=True
    )
    unterschrift2 = models.ImageField(
        "2. Unterschrift", upload_to=signatur_pfad, storage=private_storage, blank=True, null=True
    )

    pdf_datei = models.FileField("PDF-Datei", upload_to=pdf_pfad, storage=private_storage)
    erstellt_am = models.DateTimeField("Erstellt am", auto_now_add=True)
    bearbeitet = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Mitgliedsantrag"
        verbose_name_plural = "Mitgliedsanträge"
        ordering = ["-erstellt_am"]

    def __str__(self):
        return f"Mitgliedsantrag von {self.name} am {self.erstellt_am.date()}"

    @property
    def iban_maskiert(self):
        return f"{self.iban[:4]} **** **** {self.iban[-4:]}" if self.iban else ""

    def dateien_loeschen(self):
        for field in (self.unterschrift, self.unterschrift2, self.pdf_datei):
            if field:
                field.delete(save=False)
