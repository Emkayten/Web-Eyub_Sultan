from django.core.validators import FileExtensionValidator
from django.db import models

from eyup_sultan_moschee.security import validate_pdf


class Download(models.Model):
    beschreibung = models.CharField(max_length=255)
    pdf = models.FileField(
        upload_to='downloads/',
        validators=[FileExtensionValidator(['pdf']), validate_pdf],
    )
    erstellt_am = models.DateTimeField(auto_now_add=True, null=True)

    class Meta:
        verbose_name = "Download"
        verbose_name_plural = "Downloads"
        ordering = ["beschreibung"]

    def __str__(self):
        return self.beschreibung
