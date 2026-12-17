from django.contrib import admin

from .models import RaumvermietungsAnfrage


@admin.register(RaumvermietungsAnfrage)
class RaumvermietungsAnfrageAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "wunschdatum", "anzahl_gaeste", "erstellt_am", "bearbeitet")
    list_filter = ("bearbeitet", "wunschdatum")
    search_fields = ("name", "email", "anlass")
