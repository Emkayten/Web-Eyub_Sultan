#!/bin/sh
# Neue Version einspielen (als Benutzer eyupsultan im Ordner /srv/eyup-sultan/app ausführen)
set -eu
cd /srv/eyup-sultan/app
git pull --ff-only
.venv/bin/pip install -q -r requirements.txt
.venv/bin/python manage.py migrate --noinput
.venv/bin/python manage.py collectstatic --noinput
.venv/bin/python manage.py check --deploy
sudo systemctl restart eyup-sultan
echo "Update fertig."
