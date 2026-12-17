from django.shortcuts import render

from .models import Download


def downloads_view(request):
    return render(request, 'downloads/downloads.html', {
        'downloads': Download.objects.all(),
    })
