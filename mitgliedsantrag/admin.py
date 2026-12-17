from django.contrib import admin

from .models import Mitgliedsantrag


@admin.register(Mitgliedsantrag)
class MitgliedsantragAdmin(admin.ModelAdmin):
    list_display = ("name", "mobilnummer", "erstellt_am", "bearbeitet")
    list_filter = ("bearbeitet",)
    # IBAN/Unterschriften/PDF bewusst nicht hier anzeigen – das PDF gibt es im Adminpanel
    exclude = ("iban", "unterschrift", "unterschrift2", "pdf_datei")
    readonly_fields = ("iban_maskiert", "erstellt_am")
