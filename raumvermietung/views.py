from django.shortcuts import redirect, render

from eyup_sultan_moschee.security import is_honeypot_filled, notify_staff, rate_limited

from .forms import RaumvermietungsForm


def raumvermietung_anfrage(request):
    if request.method == 'POST':
        if is_honeypot_filled(request):
            return redirect('raumvermietung_bestaetigung')
        form = RaumvermietungsForm(request.POST)
        if rate_limited(request, "raumvermietung", limit=5, window=3600):
            form.add_error(None, "Zu viele Anfragen in kurzer Zeit. Bitte versuchen Sie es später erneut.")
        elif form.is_valid():
            form.save()
            notify_staff("Neue Raumvermietungsanfrage",
                         "Es ist eine neue Raumvermietungsanfrage eingegangen. Bitte im Adminpanel ansehen.")
            return redirect('raumvermietung_bestaetigung')
    else:
        form = RaumvermietungsForm()
    return render(request, 'raumvermietung/formular.html', {'form': form})


def raumvermietung_bestaetigung(request):
    return render(request, 'raumvermietung/bestaetigung.html')
