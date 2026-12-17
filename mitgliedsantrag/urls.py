from django.urls import path

from . import views

urlpatterns = [
    path("", views.mitgliedsantrag_view, name="mitgliedsantrag"),
    path("erfolg/", views.mitgliedsantrag_success, name="mitgliedsantrag_success"),
    path("erfolg/pdf/", views.mitgliedsantrag_eigenes_pdf, name="mitgliedsantrag_eigenes_pdf"),
]
