from django.contrib import messages
from django.contrib.auth.models import User
from django.db.models import FileField
from django.http import FileResponse, Http404
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from accounts.models import Role, UserProfile
from accounts.permissions import ADMIN, HOCA, MEDIA, VERWALTUNG, has_role, role_required
from downloads.models import Download
from fuehrung.models import Moscheefuehrung
from gemeinde.models import VorstandMitglied
from hauptseite.models import KontaktNachricht, Neuigkeit
from kalender.models import Event
from mitgliedsantrag.models import Mitgliedsantrag
from raumvermietung.models import RaumvermietungsAnfrage

from .forms import (BenutzerAnlegenForm, DownloadForm, EventForm, NeuigkeitForm,
                    PasswortSetzenForm, VorstandForm)


# --------------------------------------------------------------------------- Helfer

def _get_obj(model, pk):
    """Objekt per ID holen; ungültige/fehlende IDs ergeben None statt 500-Fehler."""
    if pk is None or not str(pk).isdigit():
        return None
    return model.objects.filter(pk=int(pk)).first()


def _file_fields(obj):
    return [f for f in obj._meta.get_fields() if isinstance(f, FileField)]


def _delete_with_files(obj):
    for f in _file_fields(obj):
        datei = getattr(obj, f.name)
        if datei:
            datei.delete(save=False)
    obj.delete()


def _alte_dateien_aufraeumen(alt, neu):
    """Nach dem Ersetzen/Entfernen eines Bildes die alte Datei vom Server löschen."""
    if alt is None:
        return
    for f in _file_fields(alt):
        alte_datei = getattr(alt, f.name)
        if alte_datei and alte_datei.name != getattr(neu, f.name).name:
            alte_datei.storage.delete(alte_datei.name)


def _crud(request, *, model, form_class, template, redirect_name, objects, titel_singular):
    """Liste + Anlegen/Bearbeiten/Löschen für einfache Inhalte."""
    edit_obj = _get_obj(model, request.GET.get("edit"))

    if request.method == "POST":
        action = request.POST.get("action")
        obj = _get_obj(model, request.POST.get("id"))
        if action == "delete":
            if obj:
                _delete_with_files(obj)
                messages.success(request, f"{titel_singular} gelöscht.")
            else:
                messages.error(request, f"{titel_singular} nicht gefunden.")
            return redirect(redirect_name)

        alt = model.objects.get(pk=obj.pk) if obj else None
        form = form_class(request.POST, request.FILES, instance=obj)
        if form.is_valid():
            neu = form.save()
            _alte_dateien_aufraeumen(alt, neu)
            messages.success(request, f"{titel_singular} {'gespeichert' if obj else 'angelegt'}.")
            return redirect(redirect_name)
        edit_obj = obj
    else:
        form = form_class(instance=edit_obj)

    return render(request, template, {"objects": objects, "form": form, "edit_obj": edit_obj})


def _inbox(request, *, model, template, redirect_name, objects, extra=None):
    """Eingegangene Anfragen: als bearbeitet markieren oder löschen."""
    if request.method == "POST":
        obj = _get_obj(model, request.POST.get("id"))
        action = request.POST.get("action")
        if obj is None:
            messages.error(request, "Eintrag nicht gefunden.")
        elif action == "toggle":
            obj.bearbeitet = not obj.bearbeitet
            obj.save(update_fields=["bearbeitet"])
            messages.success(request, "Bearbeitungsstatus geändert.")
        elif action == "delete":
            _delete_with_files(obj)
            messages.success(request, "Eintrag gelöscht.")
        return redirect(redirect_name)

    filter_ = request.GET.get("filter", "offen")
    if filter_ == "offen":
        objects = objects.filter(bearbeitet=False)
    elif filter_ == "erledigt":
        objects = objects.filter(bearbeitet=True)
    ctx = {"objects": objects, "filter": filter_}
    ctx.update(extra or {})
    return render(request, template, ctx)


# --------------------------------------------------------------------------- Dashboard

@role_required(VERWALTUNG, MEDIA, HOCA)
def admin_dashboard(request):
    karten = []
    u = request.user
    if has_role(u, VERWALTUNG):
        karten += [
            ("Kontaktanfragen", "admin_kontakt", KontaktNachricht.objects.filter(bearbeitet=False).count()),
            ("Moscheeführungen", "admin_fuehrung", Moscheefuehrung.objects.filter(bearbeitet=False).count()),
            ("Raumvermietung", "admin_raumvermietung", RaumvermietungsAnfrage.objects.filter(bearbeitet=False).count()),
            ("Mitgliedsanträge", "admin_mitgliedsantrag", Mitgliedsantrag.objects.filter(bearbeitet=False).count()),
        ]
    return render(request, "adminpanel/dashboard.html", {"karten": karten})


# --------------------------------------------------------------------------- Benutzer (nur admin)

@role_required(ADMIN)
@never_cache
def benutzerverwaltung(request):
    profiles = (UserProfile.objects.select_related("user").prefetch_related("roles")
                .order_by("user__username"))
    # Profile für Benutzer anlegen, die (z. B. per createsuperuser) ohne Profil entstanden sind
    for user in User.objects.filter(userprofile__isnull=True):
        UserProfile.objects.get_or_create(user=user)

    if request.method == "POST":
        aktion = request.POST.get("action")
        if aktion == "roles":
            gueltige = set(Role.objects.values_list("id", flat=True))
            admin_role = Role.objects.filter(name=ADMIN).first()
            for profile in profiles:
                ids = {int(r) for r in request.POST.getlist(f"roles_{profile.id}") if r.isdigit()} & gueltige
                # Schutz: sich selbst nicht die Admin-Rolle entziehen (sonst sperrt man sich aus)
                if profile.user_id == request.user.id and admin_role and admin_role.id not in ids \
                        and not request.user.is_superuser:
                    ids.add(admin_role.id)
                    messages.warning(request, "Sie können sich die Admin-Rolle nicht selbst entziehen.")
                profile.roles.set(ids)
            messages.success(request, "Rollen gespeichert.")
        return redirect("admin_benutzerverwaltung")

    return render(request, "adminpanel/benutzerverwaltung.html", {
        "profiles": profiles,
        "roles": Role.objects.all(),
        "anlegen_form": BenutzerAnlegenForm(),
    })


@role_required(ADMIN)
@require_POST
def benutzer_hinzufuegen(request):
    form = BenutzerAnlegenForm(request.POST)
    if form.is_valid():
        user = User.objects.create_user(username=form.cleaned_data["username"],
                                        password=form.cleaned_data["password1"])
        profile, _ = UserProfile.objects.get_or_create(user=user)
        profile.roles.set(form.cleaned_data["rollen"])
        messages.success(request, f"Benutzer „{user.username}“ wurde angelegt.")
        return redirect("admin_benutzerverwaltung")

    return render(request, "adminpanel/benutzerverwaltung.html", {
        "profiles": UserProfile.objects.select_related("user").prefetch_related("roles").order_by("user__username"),
        "roles": Role.objects.all(),
        "anlegen_form": form,
        "anlegen_offen": True,
    })


@role_required(ADMIN)
@require_POST
def benutzer_aktion(request, user_id):
    ziel = _get_obj(User, user_id)
    if ziel is None:
        raise Http404
    aktion = request.POST.get("action")
    eigenes_konto = ziel.pk == request.user.pk
    profile, _ = UserProfile.objects.get_or_create(user=ziel)

    if ziel.is_superuser and not request.user.is_superuser and aktion in ("deaktivieren", "loeschen"):
        messages.error(request, "Superuser können nur von Superusern deaktiviert oder gelöscht werden.")
        return redirect("admin_benutzerverwaltung")

    if aktion == "entsperren":
        profile.reset_attempts()
        if not ziel.is_active:
            ziel.is_active = True
            ziel.save(update_fields=["is_active"])
        messages.success(request, f"„{ziel.username}“ wurde entsperrt.")
    elif aktion == "deaktivieren" and not eigenes_konto:
        ziel.is_active = False
        ziel.save(update_fields=["is_active"])
        messages.success(request, f"„{ziel.username}“ wurde deaktiviert.")
    elif aktion == "aktivieren":
        ziel.is_active = True
        ziel.save(update_fields=["is_active"])
        messages.success(request, f"„{ziel.username}“ wurde aktiviert.")
    elif aktion == "loeschen" and not eigenes_konto:
        if ziel.is_superuser and not request.user.is_superuser:
            messages.error(request, "Superuser können nur von Superusern gelöscht werden.")
        else:
            name = ziel.username
            ziel.delete()
            messages.success(request, f"„{name}“ wurde gelöscht.")
    elif eigenes_konto and aktion in ("deaktivieren", "loeschen"):
        messages.error(request, "Das eigene Konto kann hier nicht deaktiviert oder gelöscht werden.")
    return redirect("admin_benutzerverwaltung")


@role_required(ADMIN)
@never_cache
def benutzer_passwort(request, user_id):
    ziel = _get_obj(User, user_id)
    if ziel is None:
        raise Http404
    if ziel.is_superuser and not request.user.is_superuser:
        messages.error(request, "Das Passwort eines Superusers kann nur ein Superuser ändern.")
        return redirect("admin_benutzerverwaltung")
    form = PasswortSetzenForm(ziel, request.POST or None)
    if request.method == "POST" and form.is_valid():
        ziel.set_password(form.cleaned_data["password1"])
        ziel.save(update_fields=["password"])
        UserProfile.objects.get_or_create(user=ziel)[0].reset_attempts()
        messages.success(request, f"Neues Passwort für „{ziel.username}“ gesetzt.")
        return redirect("admin_benutzerverwaltung")
    return render(request, "adminpanel/passwort.html", {"ziel": ziel, "form": form})


# --------------------------------------------------------------------------- Inhalte

@role_required(MEDIA)
def neuigkeiten_verwaltung(request):
    return _crud(request, model=Neuigkeit, form_class=NeuigkeitForm, template="adminpanel/neuigkeiten.html",
                 redirect_name="admin_neuigkeiten", objects=Neuigkeit.objects.order_by("-erstellt_am"),
                 titel_singular="Neuigkeit")


@role_required(MEDIA)
def downloads_verwaltung(request):
    return _crud(request, model=Download, form_class=DownloadForm, template="adminpanel/downloads.html",
                 redirect_name="admin_downloads", objects=Download.objects.all(), titel_singular="Download")


@role_required(VERWALTUNG)
def vorstand_verwaltung(request):
    return _crud(request, model=VorstandMitglied, form_class=VorstandForm, template="adminpanel/vorstand.html",
                 redirect_name="admin_vorstand", objects=VorstandMitglied.objects.all(),
                 titel_singular="Mitglied")


@role_required(VERWALTUNG, MEDIA, HOCA)
def kalender_adminpanel(request):
    return _crud(request, model=Event, form_class=EventForm, template="adminpanel/kalender.html",
                 redirect_name="admin_kalender", objects=Event.objects.order_by("-date", "start_time"),
                 titel_singular="Kalendereintrag")


# --------------------------------------------------------------------------- Anfragen

@role_required(VERWALTUNG)
def kontakt_verwaltung(request):
    return _inbox(request, model=KontaktNachricht, template="adminpanel/kontakt.html",
                  redirect_name="admin_kontakt", objects=KontaktNachricht.objects.order_by("-erstellt_am"),
                  extra={"detail_felder": [("name", "Name"), ("email", "E-Mail"), ("datum", "Eingang"),
                                           ("nachricht", "Nachricht")]})


@role_required(VERWALTUNG)
def fuehrung_verwaltung(request):
    return _inbox(request, model=Moscheefuehrung, template="adminpanel/fuehrung.html",
                  redirect_name="admin_fuehrung", objects=Moscheefuehrung.objects.order_by("-erstellt_am"),
                  extra={"detail_felder": [("einrichtung", "Einrichtung"), ("ansprechperson", "Ansprechperson"),
                                           ("email", "E-Mail"), ("telefon", "Telefon"),
                                           ("teilnehmer", "Teilnehmer"), ("termin", "Wunschtermin"),
                                           ("nachricht", "Nachricht"), ("datum", "Eingang")]})


@role_required(VERWALTUNG)
def raumvermietung_verwaltung(request):
    return _inbox(request, model=RaumvermietungsAnfrage, template="adminpanel/raumvermietung.html",
                  redirect_name="admin_raumvermietung",
                  objects=RaumvermietungsAnfrage.objects.order_by("-erstellt_am"),
                  extra={"detail_felder": [("name", "Name"), ("email", "E-Mail"), ("telefon", "Telefon"),
                                           ("anlass", "Anlass"), ("termin", "Wunschtermin"),
                                           ("gaeste", "Gäste"), ("nachricht", "Nachricht"),
                                           ("datum", "Eingang")]})


@role_required(VERWALTUNG)
@never_cache
def mitgliedsantrag_verwaltung(request):
    return _inbox(request, model=Mitgliedsantrag, template="adminpanel/mitgliedsantrag.html",
                  redirect_name="admin_mitgliedsantrag", objects=Mitgliedsantrag.objects.order_by("-erstellt_am"),
                  extra={"detail_felder": [("name", "Name"), ("adresse", "Adresse"), ("mobil", "Mobilnummer"),
                                           ("kontoinhaber", "Kontoinhaber"), ("iban", "IBAN"),
                                           ("beitrag", "Beitrag"), ("termin", "Zahlungstermin"),
                                           ("datum", "Eingang")]})


@role_required(VERWALTUNG)
@never_cache
def mitgliedsantrag_pdf(request, pk):
    antrag = _get_obj(Mitgliedsantrag, pk)
    if antrag is None or not antrag.pdf_datei:
        raise Http404
    try:
        datei = antrag.pdf_datei.open("rb")
    except FileNotFoundError:
        raise Http404
    response = FileResponse(datei, content_type="application/pdf",
                            filename=f"Mitgliedsantrag_{antrag.pk}.pdf")
    response["Cache-Control"] = "private, no-store"
    return response
