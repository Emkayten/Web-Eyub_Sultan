# Website auf den Server bringen

Anleitung für einen Linux-Server (Debian/Ubuntu) mit SSH-Zugang und root/sudo-Rechten.
Aufbau: **nginx** (HTTPS, statische Dateien) → **gunicorn** (Django) → **SQLite**.

```
/srv/eyup-sultan/
├── app/            ← dieses Git-Repository (+ .venv, .env)
├── data/           ← db.sqlite3, media/, private_media/, cache/   (NICHT im Git!)
├── staticfiles/    ← von collectstatic erzeugt
└── backups/
```

## 1. Pakete und Benutzer

```sh
sudo apt update && sudo apt install -y python3 python3-venv git nginx certbot python3-certbot-nginx sqlite3 fonts-dejavu-core
sudo adduser --system --group --home /srv/eyup-sultan eyupsultan
sudo mkdir -p /srv/eyup-sultan/{data/media,data/private_media,data/cache,staticfiles,backups}
sudo chown -R eyupsultan:www-data /srv/eyup-sultan
sudo chmod 750 /srv/eyup-sultan/data /srv/eyup-sultan/backups
sudo chmod 700 /srv/eyup-sultan/data/private_media
sudo chmod 2750 /srv/eyup-sultan/data/media      # nginx (www-data) darf öffentliche Uploads lesen
```

## 2. Code holen und einrichten

```sh
sudo -u eyupsultan -H sh -c '
  cd /srv/eyup-sultan &&
  git clone https://github.com/Emkayten/Web-Eyub_Sultan.git app &&
  cd app && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
'
```

## 3. Konfiguration (.env)

```sh
sudo -u eyupsultan cp /srv/eyup-sultan/app/.env.example /srv/eyup-sultan/app/.env
sudo -u eyupsultan nano /srv/eyup-sultan/app/.env
sudo chmod 600 /srv/eyup-sultan/app/.env
```

Mindestens setzen:

```
DJANGO_DEBUG=0
DJANGO_SECRET_KEY=<python3 -c "import secrets; print(secrets.token_urlsafe(64))">
DJANGO_ALLOWED_HOSTS=example.de,www.example.de
DJANGO_CSRF_TRUSTED_ORIGINS=https://example.de,https://www.example.de
DJANGO_ADMIN_PATH=<etwas-nicht-erratbares>/
DJANGO_DB_PATH=/srv/eyup-sultan/data/db.sqlite3
DJANGO_MEDIA_ROOT=/srv/eyup-sultan/data/media
DJANGO_PRIVATE_MEDIA_ROOT=/srv/eyup-sultan/data/private_media
DJANGO_STATIC_ROOT=/srv/eyup-sultan/staticfiles
DJANGO_CACHE_DIR=/srv/eyup-sultan/data/cache
```

## 4. Datenbank, statische Dateien, erster Admin

```sh
cd /srv/eyup-sultan/app
sudo -u eyupsultan .venv/bin/python manage.py migrate
sudo -u eyupsultan .venv/bin/python manage.py collectstatic --noinput
sudo -u eyupsultan .venv/bin/python manage.py createsuperuser
sudo -u eyupsultan .venv/bin/python manage.py check --deploy
```

Der Superuser hat automatisch alle Rechte im Adminpanel (`/adminpanel/`).
Weitere Mitarbeitende dort unter **Benutzerverwaltung** anlegen und Rollen vergeben.

**Bestehende Inhalte übernehmen (optional):** Statt einer leeren Datenbank kann die lokale
`db.sqlite3` nach `/srv/eyup-sultan/data/` und der lokale Ordner `media/` nach
`/srv/eyup-sultan/data/media/` kopiert werden (z. B. mit `scp`), danach `migrate` ausführen.
Vorher Testdaten (Test-Anträge, Test-Nachrichten) löschen.

## 5. Dienste

```sh
sudo cp deploy/gunicorn-eyup-sultan.service /etc/systemd/system/eyup-sultan.service
sudo systemctl daemon-reload && sudo systemctl enable --now eyup-sultan
sudo systemctl status eyup-sultan

sudo cp deploy/nginx-eyup-sultan.conf /etc/nginx/sites-available/eyup-sultan
sudo nano /etc/nginx/sites-available/eyup-sultan          # Domain eintragen
sudo ln -s /etc/nginx/sites-available/eyup-sultan /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx
sudo certbot --nginx -d example.de -d www.example.de     # HTTPS-Zertifikat (verlängert sich automatisch)
```

## 6. Firewall und Backups

```sh
sudo apt install -y ufw && sudo ufw allow OpenSSH && sudo ufw allow 'Nginx Full' && sudo ufw enable
sudo -u eyupsultan crontab -e      # Zeile:  0 3 * * *  /srv/eyup-sultan/app/deploy/backup.sh
```

Backups enthalten Mitgliedsanträge mit IBAN und Unterschrift – nur verschlüsselt außerhalb des Servers lagern.

## 7. Updates einspielen

```sh
sudo -u eyupsultan /srv/eyup-sultan/app/deploy/update.sh
```

(Für den Neustart am Ende braucht `eyupsultan` ein sudo-Recht nur für
`systemctl restart eyup-sultan`, alternativ den Neustart als Admin ausführen.)

## Checkliste vor dem Livegang

- [ ] Impressum und Datenschutzerklärung vollständig ausgefüllt (Platzhalter in `[...]`)
- [ ] Telefonnummer/E-Mail auf der Kontaktseite geprüft
- [ ] Echter Spenden-Link auf der Startseite
- [ ] `DJANGO_DEBUG=0`, eigener `DJANGO_SECRET_KEY`
- [ ] HTTPS funktioniert, danach `DJANGO_HSTS_SECONDS=31536000` setzen
- [ ] Test: Kontaktformular, Mitgliedsantrag, Login, Adminpanel
- [ ] `https://<domain>/media/mitgliedsantrag/...` liefert 404 (vertrauliche Dateien nicht öffentlich)
