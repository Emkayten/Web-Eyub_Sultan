from django.db import migrations

ROLLEN = ["admin", "verwaltung", "media", "hoca"]


def rollen_anlegen(apps, schema_editor):
    Role = apps.get_model("accounts", "Role")
    for name in ROLLEN:
        Role.objects.get_or_create(name=name)


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0003_role_remove_userprofile_role_userprofile_roles"),
    ]

    operations = [
        migrations.RunPython(rollen_anlegen, migrations.RunPython.noop),
    ]
