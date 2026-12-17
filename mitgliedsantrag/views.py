import datetime
import io
import logging
import time
from pathlib import Path

from django.conf import settings
from django.core.files.base import ContentFile
from django.db import transaction
from django.http import FileResponse, Http404
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from pypdf import PdfReader, PdfWriter
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

from eyup_sultan_moschee.security import is_honeypot_filled, notify_staff, rate_limited

from .forms import MitgliedsantragForm
from .models import Mitgliedsantrag

logger = logging.getLogger(__name__)

VORLAGE_PDF = settings.BASE_DIR / "static/pdf/Mitgliedsantrag_Neu_2024.pdf"
SESSION_KEY = "mitgliedsantrag_download"
DOWNLOAD_GUELTIG_SEKUNDEN = 60 * 30

# Schrift mit türkischen Sonderzeichen (ş, ğ, ı, İ ...). Helvetica kann diese nicht darstellen.
_FONT_KANDIDATEN = [
    settings.BASE_DIR / "static/fonts/DejaVuSans.ttf",
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    Path("/usr/share/fonts/dejavu/DejaVuSans.ttf"),
    Path("C:/Windows/Fonts/arial.ttf"),
]
_font_name = None


def _pdf_font():
    global _font_name
    if _font_name:
        return _font_name
    for pfad in _FONT_KANDIDATEN:
        if pfad.exists():
            try:
                pdfmetrics.registerFont(TTFont("AntragFont", str(pfad)))
                _font_name = "AntragFont"
                return _font_name
            except Exception:
                logger.warning("Schrift %s konnte nicht geladen werden", pfad)
    _font_name = "Helvetica"
    return _font_name


def _erzeuge_pdf(antrag, sig1: bytes, sig2: bytes | None) -> bytes:
    packet = io.BytesIO()
    can = canvas.Canvas(packet)
    can.setFont(_pdf_font(), 11)

    can.drawString(300, 660, antrag.name)
    can.drawString(300, 620, antrag.adresse)
    can.drawString(300, 580, antrag.mobilnummer)
    can.drawString(300, 540, antrag.kontoinhaber)
    can.drawString(300, 500, antrag.iban)
    can.drawString(300, 460, antrag.bic)
    can.drawString(350, 415, f"{antrag.beitrag} EUR")
    if antrag.zahlungstermin == "1.":
        can.drawString(215, 380, "X")
    elif antrag.zahlungstermin == "15.":
        can.drawString(350, 380, "X")
    can.drawString(70, 140, datetime.date.today().strftime("%d.%m.%Y"))

    can.drawImage(ImageReader(io.BytesIO(sig1)), 140, 120, width=150, height=50, mask='auto')
    if sig2:
        can.drawImage(ImageReader(io.BytesIO(sig2)), 290, 120, width=150, height=50, mask='auto')
    can.save()

    packet.seek(0)
    overlay = PdfReader(packet)
    output = PdfWriter(clone_from=str(VORLAGE_PDF))
    # Nur die erste Seite der Vorlage verwenden
    while len(output.pages) > 1:
        output.remove_page(len(output.pages) - 1)
    output.pages[0].merge_page(overlay.pages[0])

    out = io.BytesIO()
    output.write(out)
    return out.getvalue()


def mitgliedsantrag_view(request):
    if request.method == "POST":
        if is_honeypot_filled(request):
            return redirect("mitgliedsantrag_success")
        form = MitgliedsantragForm(request.POST)
        if rate_limited(request, "mitgliedsantrag", limit=5, window=3600):
            form.add_error(None, "Zu viele Anträge in kurzer Zeit. Bitte versuchen Sie es später erneut.")
        elif form.is_valid():
            sig1 = form.cleaned_data["unterschrift_data"]
            sig2 = form.cleaned_data.get("unterschrift_data_2")
            antrag = form.save(commit=False)
            try:
                pdf_bytes = _erzeuge_pdf(antrag, sig1, sig2)
            except Exception:
                logger.exception("PDF für Mitgliedsantrag konnte nicht erzeugt werden")
                form.add_error(None, "Der Antrag konnte leider nicht verarbeitet werden. Bitte versuchen Sie es später erneut.")
            else:
                with transaction.atomic():
                    antrag.unterschrift.save("u.png", ContentFile(sig1), save=False)
                    if sig2:
                        antrag.unterschrift2.save("u2.png", ContentFile(sig2), save=False)
                    antrag.pdf_datei.save("antrag.pdf", ContentFile(pdf_bytes), save=False)
                    antrag.save()

                # Nur diese Browser-Sitzung darf das eigene PDF kurz danach herunterladen
                request.session[SESSION_KEY] = {"id": antrag.pk, "ts": int(time.time())}
                notify_staff(
                    "Neuer Mitgliedsantrag",
                    "Es ist ein neuer Mitgliedsantrag eingegangen. Bitte im Adminpanel ansehen.",
                )
                return redirect("mitgliedsantrag_success")
    else:
        form = MitgliedsantragForm()

    return render(request, "mitgliedsantrag/formular.html", {"form": form})


@never_cache
def mitgliedsantrag_success(request):
    info = request.session.get(SESSION_KEY)
    hat_pdf = bool(info and time.time() - info.get("ts", 0) < DOWNLOAD_GUELTIG_SEKUNDEN)
    return render(request, "mitgliedsantrag/erfolg.html", {"hat_pdf": hat_pdf})


@never_cache
def mitgliedsantrag_eigenes_pdf(request):
    """Liefert dem Antragsteller sein eigenes PDF – nur in derselben Sitzung und nur 30 Minuten lang."""
    info = request.session.get(SESSION_KEY)
    if not info or time.time() - info.get("ts", 0) > DOWNLOAD_GUELTIG_SEKUNDEN:
        raise Http404
    try:
        antrag = Mitgliedsantrag.objects.get(pk=info["id"])
    except Mitgliedsantrag.DoesNotExist:
        raise Http404
    if not antrag.pdf_datei:
        raise Http404
    return FileResponse(antrag.pdf_datei.open("rb"), as_attachment=True, filename="Mitgliedsantrag.pdf",
                        content_type="application/pdf")
