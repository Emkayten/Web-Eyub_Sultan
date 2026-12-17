"""Rollen und Zugriffsrechte für das Adminpanel.

Rollen (werden per Migration angelegt):
  admin       – darf alles, inkl. Benutzerverwaltung
  verwaltung  – Anfragen (Kontakt, Führungen, Raumvermietung), Mitgliedsanträge, Vorstand, Kalender
  media       – Neuigkeiten, Downloads, Kalender
  hoca        – Kalender
"""
from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied

ADMIN = "admin"
VERWALTUNG = "verwaltung"
MEDIA = "media"
HOCA = "hoca"
ALL_ROLES = (ADMIN, VERWALTUNG, MEDIA, HOCA)


def get_user_roles(user) -> set:
    if not user.is_authenticated:
        return set()
    cached = getattr(user, "_cached_role_names", None)
    if cached is not None:
        return cached
    from .models import UserProfile

    profile, _ = UserProfile.objects.get_or_create(user=user)
    roles = profile.role_names()
    if user.is_superuser:
        roles.add(ADMIN)
    user._cached_role_names = roles
    return roles


def has_role(user, *roles) -> bool:
    """Admins dürfen immer; sonst muss eine der genannten Rollen vorhanden sein."""
    user_roles = get_user_roles(user)
    return ADMIN in user_roles or bool(user_roles.intersection(roles))


def role_required(*roles):
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def _wrapped(request, *args, **kwargs):
            if not has_role(request.user, *roles):
                raise PermissionDenied
            return view_func(request, *args, **kwargs)
        return _wrapped
    return decorator
