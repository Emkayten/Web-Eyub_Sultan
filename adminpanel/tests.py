"""Sicherheits- und Funktionstests. Ausführen mit:  python manage.py test"""
import base64
import io
import shutil
import tempfile
from datetime import timedelta

from django.contrib.auth.models import User
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from accounts.models import Role, UserProfile
from hauptseite.models import KontaktNachricht, Neuigkeit
from kalender.models import Event
from mitgliedsantrag.models import Mitgliedsantrag

TMP_MEDIA = tempfile.mkdtemp()
TMP_PRIVATE = tempfile.mkdtemp()


def signatur_data_url():
    img = Image.new("RGBA", (300, 120), (255, 255, 255, 0))
    for x in range(20, 280):
        img.putpixel((x, 60), (0, 0, 0, 255))
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def user_mit_rolle(name, *rollen):
    u = User.objects.create_user(name, password="Sehr-sicheres-Pw-123")
    profile = UserProfile.objects.get(user=u)
    profile.roles.set(Role.objects.filter(name__in=rollen))
    return u


@override_settings(MEDIA_ROOT=TMP_MEDIA, PRIVATE_MEDIA_ROOT=TMP_PRIVATE)
class BaseTest(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TMP_MEDIA, ignore_errors=True)
        shutil.rmtree(TMP_PRIVATE, ignore_errors=True)

    def setUp(self):
        cache.clear()


class OeffentlicheSeitenTest(BaseTest):
    def test_seiten_erreichbar(self):
        Neuigkeit.objects.create(titel="Test", inhalt="Hallo")
        n = Neuigkeit.objects.first()
        for name in ["startseite", "kontakt", "impressum", "datenschutz", "downloads", "vorstand", "beauftragte",
                     "wochenansicht", "mitgliedsantrag", "fuehrung_anfrage", "raumvermietung_anfrage",
                     "neuigkeiten_liste", "login"]:
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)
        self.assertEqual(self.client.get(reverse("neuigkeit_detail", args=[n.pk])).status_code, 200)

    def test_kalender_extreme_daten_kein_absturz(self):
        for start in ["0001-01-01", "9999-12-31", "quatsch", "2026-02-30"]:
            self.assertEqual(self.client.get(reverse("wochenansicht"), {"start": start}).status_code, 200)

    def test_alter_neuigkeit_upload_endpoint_entfernt(self):
        r = self.client.post("/neuigkeit-hinzufuegen/", {"titel": "Hack", "inhalt": "x"})
        self.assertEqual(r.status_code, 404)
        self.assertFalse(Neuigkeit.objects.filter(titel="Hack").exists())

    def test_kontakt_speichert_und_honeypot_blockt(self):
        daten = {"name": "Ali", "email": "ali@example.org", "nachricht": "Hallo", "datenschutz": "on"}
        self.client.post(reverse("kontakt"), daten)
        self.assertEqual(KontaktNachricht.objects.count(), 1)
        self.client.post(reverse("kontakt"), {**daten, "website": "http://spam"})
        self.assertEqual(KontaktNachricht.objects.count(), 1)

    def test_kontakt_ohne_einwilligung_abgelehnt(self):
        self.client.post(reverse("kontakt"), {"name": "Ali", "email": "ali@example.org", "nachricht": "Hallo"})
        self.assertEqual(KontaktNachricht.objects.count(), 0)

    def test_kontakt_rate_limit(self):
        daten = {"name": "Ali", "email": "ali@example.org", "nachricht": "Hallo", "datenschutz": "on"}
        for _ in range(8):
            self.client.post(reverse("kontakt"), daten)
        self.assertEqual(KontaktNachricht.objects.count(), 5)


class LoginTest(BaseTest):
    def setUp(self):
        super().setUp()
        self.user = user_mit_rolle("chef", "admin")

    def test_login_und_logout_nur_per_post(self):
        r = self.client.post(reverse("login"), {"username": "chef", "password": "Sehr-sicheres-Pw-123"})
        self.assertRedirects(r, reverse("startseite"))
        self.assertEqual(self.client.get(reverse("logout")).status_code, 405)
        self.client.post(reverse("logout"))
        self.assertEqual(self.client.get(reverse("admin_dashboard")).status_code, 302)

    def test_sperre_nach_fehlversuchen_ohne_dauerhafte_deaktivierung(self):
        for _ in range(12):
            self.client.post(reverse("login"), {"username": "chef", "password": "falsch"})
        self.user.refresh_from_db()
        self.assertTrue(self.user.is_active, "Konto darf durch Fremde nicht dauerhaft deaktiviert werden")
        profile = UserProfile.objects.get(user=self.user)
        self.assertTrue(profile.is_locked_out())
        # Während der Sperre hilft auch das richtige Passwort nicht
        self.client.post(reverse("login"), {"username": "chef", "password": "Sehr-sicheres-Pw-123"})
        self.assertEqual(self.client.get(reverse("admin_dashboard")).status_code, 302)
        # Nach Ablauf klappt es wieder
        profile.lockout_until = timezone.now() - timedelta(seconds=1)
        profile.save()
        r = self.client.post(reverse("login"), {"username": "chef", "password": "Sehr-sicheres-Pw-123"})
        self.assertRedirects(r, reverse("startseite"))

    def test_gleiche_meldung_fuer_unbekannte_benutzer(self):
        r1 = self.client.post(reverse("login"), {"username": "gibtsnicht", "password": "x"}, follow=True)
        r2 = self.client.post(reverse("login"), {"username": "chef", "password": "x"}, follow=True)
        m1 = [str(m) for m in r1.context["messages"]]
        m2 = [str(m) for m in r2.context["messages"]]
        self.assertEqual(m1, m2)

    def test_open_redirect_verhindert(self):
        r = self.client.post(reverse("login") + "?next=https://boese.example/",
                             {"username": "chef", "password": "Sehr-sicheres-Pw-123",
                              "next": "https://boese.example/"})
        self.assertRedirects(r, reverse("startseite"))


class RollenTest(BaseTest):
    def test_anonym_wird_umgeleitet(self):
        for name in ["admin_dashboard", "admin_kontakt", "admin_mitgliedsantrag", "admin_benutzerverwaltung",
                     "admin_neuigkeiten", "admin_kalender"]:
            r = self.client.get(reverse(name))
            self.assertEqual(r.status_code, 302, name)
            self.assertIn(reverse("login"), r["Location"])

    def test_benutzer_ohne_rolle_hat_keinen_zugriff(self):
        u = user_mit_rolle("nix")
        self.client.force_login(u)
        self.assertEqual(self.client.get(reverse("admin_dashboard")).status_code, 403)

    def test_media_darf_neuigkeiten_aber_keine_antraege(self):
        self.client.force_login(user_mit_rolle("medien", "media"))
        self.assertEqual(self.client.get(reverse("admin_neuigkeiten")).status_code, 200)
        self.assertEqual(self.client.get(reverse("admin_kalender")).status_code, 200)
        self.assertEqual(self.client.get(reverse("admin_mitgliedsantrag")).status_code, 403)
        self.assertEqual(self.client.get(reverse("admin_benutzerverwaltung")).status_code, 403)

    def test_hoca_nur_kalender(self):
        self.client.force_login(user_mit_rolle("hoca1", "hoca"))
        self.assertEqual(self.client.get(reverse("admin_kalender")).status_code, 200)
        self.assertEqual(self.client.get(reverse("admin_neuigkeiten")).status_code, 403)
        self.assertEqual(self.client.get(reverse("admin_kontakt")).status_code, 403)

    def test_verwaltung_nicht_benutzerverwaltung(self):
        self.client.force_login(user_mit_rolle("vw", "verwaltung"))
        self.assertEqual(self.client.get(reverse("admin_kontakt")).status_code, 200)
        self.assertEqual(self.client.get(reverse("admin_benutzerverwaltung")).status_code, 403)
        r = self.client.post(reverse("admin_benutzer_hinzufuegen"),
                             {"username": "neu", "password1": "Sehr-sicheres-Pw-123", "password2": "Sehr-sicheres-Pw-123"})
        self.assertEqual(r.status_code, 403)
        self.assertFalse(User.objects.filter(username="neu").exists())

    def test_admin_legt_benutzer_mit_passwortpruefung_an(self):
        self.client.force_login(user_mit_rolle("chef", "admin"))
        self.client.post(reverse("admin_benutzer_hinzufuegen"),
                         {"username": "schwach", "password1": "123", "password2": "123"})
        self.assertFalse(User.objects.filter(username="schwach").exists())
        self.client.post(reverse("admin_benutzer_hinzufuegen"),
                         {"username": "stark", "password1": "Sehr-sicheres-Pw-123",
                          "password2": "Sehr-sicheres-Pw-123", "rollen": [Role.objects.get(name="media").pk]})
        self.assertTrue(UserProfile.objects.get(user__username="stark").roles.filter(name="media").exists())

    def test_admin_kann_sich_nicht_selbst_aussperren(self):
        chef = user_mit_rolle("chef", "admin")
        self.client.force_login(chef)
        profile = UserProfile.objects.get(user=chef)
        self.client.post(reverse("admin_benutzerverwaltung"), {"action": "roles"})
        self.assertTrue(profile.roles.filter(name="admin").exists())
        self.client.post(reverse("admin_benutzer_aktion", args=[chef.pk]), {"action": "deaktivieren"})
        chef.refresh_from_db()
        self.assertTrue(chef.is_active)


class AdminInhalteTest(BaseTest):
    def setUp(self):
        super().setUp()
        self.client.force_login(user_mit_rolle("medien", "media"))

    def test_kalender_ungueltiges_datum_kein_absturz(self):
        r = self.client.post(reverse("admin_kalender"), {"title": "X", "date": "kein-datum"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(Event.objects.count(), 0)

    def test_kalender_anlegen_bearbeiten_loeschen(self):
        self.client.post(reverse("admin_kalender"), {"title": "Cuma", "date": "2026-12-18", "start_time": "13:00"})
        e = Event.objects.get()
        self.client.post(reverse("admin_kalender"), {"id": e.pk, "title": "Cuma Namazı", "date": "2026-12-18"})
        e.refresh_from_db()
        self.assertEqual(e.title, "Cuma Namazı")
        self.client.post(reverse("admin_kalender"), {"id": e.pk, "action": "delete"})
        self.assertEqual(Event.objects.count(), 0)

    def test_ungueltige_id_kein_absturz(self):
        r = self.client.post(reverse("admin_kalender"), {"id": "abc", "action": "delete"})
        self.assertEqual(r.status_code, 302)

    def test_download_nur_echte_pdfs(self):
        fake = SimpleUploadedFile("boese.pdf", b"<script>alert(1)</script>", content_type="application/pdf")
        self.client.post(reverse("admin_downloads"), {"beschreibung": "x", "pdf": fake})
        html = SimpleUploadedFile("seite.html", b"%PDF-1.4 ...", content_type="text/html")
        self.client.post(reverse("admin_downloads"), {"beschreibung": "y", "pdf": html})
        from downloads.models import Download
        self.assertEqual(Download.objects.count(), 0)
        echt = SimpleUploadedFile("ok.pdf", b"%PDF-1.4\n%%EOF", content_type="application/pdf")
        self.client.post(reverse("admin_downloads"), {"beschreibung": "z", "pdf": echt})
        self.assertEqual(Download.objects.count(), 1)

    def test_neuigkeit_bild_muss_bild_sein(self):
        fake = SimpleUploadedFile("x.png", b"keinbild", content_type="image/png")
        self.client.post(reverse("admin_neuigkeiten"),
                         {"titel": "T", "inhalt": "I", "erstellt_am": "2026-12-01T10:00", "bild": fake})
        self.assertEqual(Neuigkeit.objects.count(), 0)


class MitgliedsantragTest(BaseTest):
    def daten(self, **extra):
        d = {
            "name": "Ayşe Yılmaz", "adresse": "Musterstr. 1, 86368 Gersthofen", "mobilnummer": "0151 1234567",
            "kontoinhaber": "", "iban": "DE89 3704 0044 0532 0130 00", "bic": "COBADEFFXXX", "beitrag": "10",
            "zahlungstermin": "1.", "unterschrift_data": signatur_data_url(),
            "zustimmung_datenschutz": "on", "ueber18": "on", "angaben_korrekt": "on",
        }
        d.update(extra)
        return d

    def test_antrag_wird_privat_gespeichert(self):
        r = self.client.post(reverse("mitgliedsantrag"), self.daten())
        self.assertRedirects(r, reverse("mitgliedsantrag_success"))
        antrag = Mitgliedsantrag.objects.get()
        self.assertEqual(antrag.kontoinhaber, "Ayşe Yılmaz")
        self.assertFalse(antrag.bearbeitet)
        self.assertTrue(antrag.pdf_datei.path.startswith(TMP_PRIVATE))
        self.assertNotIn("Ay", antrag.pdf_datei.name)  # kein Name im Dateinamen
        # Antragsteller kann eigenes PDF in seiner Sitzung laden
        r = self.client.get(reverse("mitgliedsantrag_eigenes_pdf"))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(b"".join(r.streaming_content)[:5], b"%PDF-")

    def test_fremde_kommen_nicht_an_das_pdf(self):
        self.client.post(reverse("mitgliedsantrag"), self.daten())
        antrag = Mitgliedsantrag.objects.get()
        fremder = self.client_class()
        self.assertEqual(fremder.get(reverse("mitgliedsantrag_eigenes_pdf")).status_code, 404)
        self.assertEqual(fremder.get("/media/" + antrag.pdf_datei.name).status_code, 404)
        self.assertEqual(fremder.get(reverse("admin_mitgliedsantrag_pdf", args=[antrag.pk])).status_code, 302)
        fremder.force_login(user_mit_rolle("medien", "media"))
        self.assertEqual(fremder.get(reverse("admin_mitgliedsantrag_pdf", args=[antrag.pk])).status_code, 403)
        fremder.force_login(user_mit_rolle("vw", "verwaltung"))
        self.assertEqual(fremder.get(reverse("admin_mitgliedsantrag_pdf", args=[antrag.pk])).status_code, 200)

    def test_bearbeitet_kann_nicht_von_aussen_gesetzt_werden(self):
        self.client.post(reverse("mitgliedsantrag"), self.daten(bearbeitet="on"))
        self.assertFalse(Mitgliedsantrag.objects.get().bearbeitet)

    def test_ungueltige_unterschrift_abgelehnt(self):
        for sig in ["", "data:image/svg+xml;base64,PHN2Zz4=", "data:image/png;base64,!!!", "data:image/png;base64,aGFsbG8="]:
            self.client.post(reverse("mitgliedsantrag"), self.daten(unterschrift_data=sig))
        self.assertEqual(Mitgliedsantrag.objects.count(), 0)

    def test_ungueltige_iban_abgelehnt(self):
        self.client.post(reverse("mitgliedsantrag"), self.daten(iban="DE00 1234"))
        self.assertEqual(Mitgliedsantrag.objects.count(), 0)

    def test_abweichender_kontoinhaber_braucht_zweite_unterschrift(self):
        self.client.post(reverse("mitgliedsantrag"),
                         self.daten(abweichender_kontoinhaber="on", kontoinhaber="Mehmet Yılmaz"))
        self.assertEqual(Mitgliedsantrag.objects.count(), 0)
        self.client.post(reverse("mitgliedsantrag"),
                         self.daten(abweichender_kontoinhaber="on", kontoinhaber="Mehmet Yılmaz",
                                    unterschrift_data_2=signatur_data_url()))
        self.assertEqual(Mitgliedsantrag.objects.get().kontoinhaber, "Mehmet Yılmaz")

    def test_loeschen_entfernt_dateien(self):
        self.client.post(reverse("mitgliedsantrag"), self.daten())
        antrag = Mitgliedsantrag.objects.get()
        pfad = antrag.pdf_datei.path
        self.client.force_login(user_mit_rolle("vw", "verwaltung"))
        self.client.post(reverse("admin_mitgliedsantrag"), {"id": antrag.pk, "action": "delete"})
        self.assertEqual(Mitgliedsantrag.objects.count(), 0)
        import os
        self.assertFalse(os.path.exists(pfad))
