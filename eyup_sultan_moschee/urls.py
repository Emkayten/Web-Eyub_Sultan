from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "Eyüp Sultan Moschee – Technische Verwaltung"

urlpatterns = [
    path(settings.DJANGO_ADMIN_PATH, admin.site.urls),
    path('', include('hauptseite.urls')),
    path('fuehrung/', include('fuehrung.urls')),
    path('gemeinde/', include('gemeinde.urls')),
    path('mitgliedsantrag/', include('mitgliedsantrag.urls')),
    path('downloads/', include('downloads.urls')),
    path('accounts/', include('accounts.urls')),
    path('adminpanel/', include('adminpanel.urls')),
    path('kalender/', include('kalender.urls')),
    path('raumvermietung/', include('raumvermietung.urls')),
]

# Nur lokal: Uploads über Django ausliefern. Auf dem Server macht das nginx.
# (static() liefert bei DEBUG=False ohnehin nichts.)
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
