"""Gemeinsame Helfer für Spam-Schutz, Rate-Limits und Upload-Prüfung."""
import logging

from django.conf import settings
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.mail import send_mail

logger = logging.getLogger(__name__)

HONEYPOT_FIELD = "website"


def client_ip(request) -> str:
    if getattr(settings, "USE_X_REAL_IP", False):
        ip = request.META.get("HTTP_X_REAL_IP")
        if ip:
            return ip.strip()
    return request.META.get("REMOTE_ADDR", "")


def is_honeypot_filled(request) -> bool:
    """Bots füllen das unsichtbare Feld 'website' aus – echte Menschen nicht."""
    return bool(request.POST.get(HONEYPOT_FIELD, "").strip())


def rate_limited(request, scope: str, limit: int = 5, window: int = 600) -> bool:
    """True, wenn diese IP in `window` Sekunden mehr als `limit` Mal `scope` ausgelöst hat."""
    key = f"rl:{scope}:{client_ip(request)}"
    added = cache.add(key, 1, window)
    if added:
        return False
    try:
        count = cache.incr(key)
    except ValueError:
        cache.set(key, 1, window)
        return False
    return count > limit


def notify_staff(subject: str, body: str) -> None:
    """Optional: Mail an die in DJANGO_NOTIFY_EMAILS hinterlegten Adressen.

    Bewusst ohne personenbezogene Details – nur ein Hinweis, im Adminpanel nachzusehen.
    """
    recipients = getattr(settings, "NOTIFY_EMAILS", [])
    if not recipients:
        return
    try:
        send_mail(subject, body, None, recipients, fail_silently=False)
    except Exception:  # Mailfehler dürfen das Formular nicht kaputt machen
        logger.exception("Benachrichtigungs-Mail konnte nicht gesendet werden")


def validate_file_size(f):
    max_size = getattr(settings, "MAX_UPLOAD_SIZE", 10 * 1024 * 1024)
    if f and f.size > max_size:
        raise ValidationError(f"Die Datei ist zu groß (max. {max_size // (1024 * 1024)} MB).")


def validate_pdf(f):
    """Prüft, ob die hochgeladene Datei wirklich ein PDF ist (nicht nur die Endung)."""
    validate_file_size(f)
    pos = f.tell() if hasattr(f, "tell") else 0
    f.seek(0)
    header = f.read(5)
    f.seek(pos)
    if header != b"%PDF-":
        raise ValidationError("Die Datei ist kein gültiges PDF.")
