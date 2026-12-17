from django.shortcuts import redirect, render

from eyup_sultan_moschee.security import is_honeypot_filled, notify_staff, rate_limited

from .forms import MoscheefuehrungForm


def fuehrung_anfrage(request):
    if request.method == 'POST':
        if is_honeypot_filled(request):
            return redirect('anfrage_danke')
        form = MoscheefuehrungForm(request.POST)
        if rate_limited(request, "fuehrung", limit=5, window=3600):
            form.add_error(None, "Zu viele Anfragen in kurzer Zeit. Bitte versuchen Sie es später erneut.")
        elif form.is_valid():
            form.save()
            notify_staff("Neue Anmeldung zur Moscheeführung",
                         "Es ist eine neue Anmeldung zur Moscheeführung eingegangen. Bitte im Adminpanel ansehen.")
            return redirect('anfrage_danke')
    else:
        form = MoscheefuehrungForm()

    return render(request, 'fuehrung/anfrage.html', {'form': form})


def anfrage_danke(request):
    return render(request, 'fuehrung/anfrage_danke.html')
