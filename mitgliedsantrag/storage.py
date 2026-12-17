import os
import uuid

from django.conf import settings
from django.core.files.storage import FileSystemStorage


class PrivateFileSystemStorage(FileSystemStorage):
    """Dateien ohne öffentliche URL. Auslieferung nur über geprüfte Views (FileResponse).

    Der Speicherort wird bei jedem Zugriff aus settings.PRIVATE_MEDIA_ROOT gelesen.
    """

    @property
    def base_location(self):
        return settings.PRIVATE_MEDIA_ROOT

    @property
    def location(self):
        return os.path.abspath(self.base_location)

    def url(self, name):
        raise ValueError("Vertrauliche Dateien haben keine öffentliche URL.")


def private_storage():
    """Speicher für vertrauliche Dateien – außerhalb des öffentlichen /media/-Ordners."""
    return PrivateFileSystemStorage()


def _random_name(prefix: str, ext: str) -> str:
    # Keine Namen im Dateinamen: nicht erratbar und keine personenbezogenen Daten im Pfad
    return f"{prefix}_{uuid.uuid4().hex}.{ext}"


def signatur_pfad(instance, filename):
    return f"mitgliedsantrag/signaturen/{_random_name('unterschrift', 'png')}"


def pdf_pfad(instance, filename):
    return f"mitgliedsantrag/pdfs/{_random_name('mitgliedsantrag', 'pdf')}"
