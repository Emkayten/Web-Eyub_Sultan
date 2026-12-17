from datetime import timedelta

from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render

from eyup_sultan_moschee.security import is_honeypot_filled, notify_staff, rate_limited
from kalender.views import wochen_kontext

from .forms import KontaktForm
from .models import Neuigkeit


def startseite(request):
    context = {"neuigkeiten": Neuigkeit.objects.order_by('-erstellt_am')[:6]}
    context.update(wochen_kontext(request.GET.get('start')))
    return render(request, "hauptseite/startseite.html", context)


def neuigkeiten_liste(request):
    paginator = Paginator(Neuigkeit.objects.order_by('-erstellt_am'), 12)
    seite = paginator.get_page(request.GET.get('seite'))
    return render(request, 'hauptseite/neuigkeiten_liste.html', {'seite': seite})


def neuigkeit_detail(request, pk):
    neuigkeit = get_object_or_404(Neuigkeit, pk=pk)
    return render(request, 'hauptseite/neuigkeit_detail.html', {'neuigkeit': neuigkeit})


def kontakt_view(request):
    if request.method == 'POST':
        if is_honeypot_filled(request):
            return redirect('kontakt_danke')
        form = KontaktForm(request.POST)
        if rate_limited(request, "kontakt", limit=5, window=3600):
            form.add_error(None, "Zu viele Nachrichten in kurzer Zeit. Bitte versuchen Sie es später erneut.")
        elif form.is_valid():
            form.save()
            notify_staff("Neue Kontaktanfrage",
                         "Es ist eine neue Nachricht über das Kontaktformular eingegangen. Bitte im Adminpanel ansehen.")
            return redirect('kontakt_danke')
    else:
        form = KontaktForm()
    return render(request, 'hauptseite/kontakt.html', {'form': form})


def kontakt_danke(request):
    return render(request, 'hauptseite/kontakt_danke.html')


def impressum(request):
    return render(request, 'hauptseite/impressum.html')


def datenschutz(request):
    return render(request, 'hauptseite/datenschutz.html')
