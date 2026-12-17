from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_POST

from eyup_sultan_moschee.security import rate_limited

from .forms import LoginForm

GENERIC_ERROR = (
    "Anmeldung fehlgeschlagen. Bitte Benutzername und Passwort prüfen. "
    "Nach mehreren Fehlversuchen wird das Konto vorübergehend gesperrt."
)


@sensitive_post_parameters("password")
@csrf_protect
@never_cache
def login_view(request):
    if request.user.is_authenticated:
        return redirect('startseite')

    form = LoginForm(request.POST or None)
    next_url = request.POST.get('next') or request.GET.get('next') or ''

    if request.method == 'POST':
        # Zusätzlich pro IP begrenzen (Schutz gegen Durchprobieren vieler Benutzernamen)
        if rate_limited(request, "login", limit=20, window=900):
            messages.error(request, "Zu viele Anmeldeversuche. Bitte später erneut versuchen.")
        elif form.is_valid():
            user = authenticate(
                request,
                username=form.cleaned_data['username'],
                password=form.cleaned_data['password'],
            )
            if user is not None:
                login(request, user)
                messages.success(request, f"Willkommen, {user.get_username()}!")
                if next_url and url_has_allowed_host_and_scheme(
                    next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
                ):
                    return redirect(next_url)
                return redirect('startseite')
            messages.error(request, GENERIC_ERROR)

    return render(request, 'accounts/login.html', {'form': form, 'next': next_url})


@require_POST
def logout_view(request):
    logout(request)
    messages.success(request, "Sie wurden abgemeldet.")
    return redirect('startseite')
