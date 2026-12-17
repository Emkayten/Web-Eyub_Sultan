from datetime import date, datetime, timedelta

from django.shortcuts import render
from django.utils import timezone

from .models import Event

MIN_DATUM = date(2000, 1, 1)
MAX_DATUM = date(2100, 12, 31)


def wochen_kontext(start_param: str | None) -> dict:
    """Berechnet die anzuzeigende Woche (immer ab Montag) samt Terminen."""
    heute = timezone.localdate()
    wochenstart = None
    if start_param:
        try:
            wochenstart = datetime.strptime(start_param, "%Y-%m-%d").date()
        except ValueError:
            wochenstart = None
    if wochenstart is None or not (MIN_DATUM <= wochenstart <= MAX_DATUM):
        wochenstart = heute
    wochenstart = wochenstart - timedelta(days=wochenstart.weekday())  # auf Montag normalisieren

    wochenende = wochenstart + timedelta(days=6)
    events = list(Event.objects.filter(date__range=[wochenstart, wochenende]).order_by('date', 'start_time'))
    wochentage = []
    for i in range(7):
        tag = wochenstart + timedelta(days=i)
        wochentage.append({"datum": tag, "events": [e for e in events if e.date == tag], "heute": tag == heute})

    return {
        "wochenstart": wochenstart,
        "wochenende": wochenende,
        "wochentage": wochentage,
        "events": events,
        "prev_week": wochenstart - timedelta(days=7),
        "next_week": wochenstart + timedelta(days=7),
    }


def wochenansicht(request):
    return render(request, "kalender/wochenansicht.html", wochen_kontext(request.GET.get('start')))
