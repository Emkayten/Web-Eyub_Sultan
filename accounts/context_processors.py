from .permissions import ADMIN, HOCA, MEDIA, VERWALTUNG, get_user_roles


def user_roles_context(request):
    roles = get_user_roles(request.user) if hasattr(request, "user") else set()
    is_admin = ADMIN in roles
    return {
        'is_admin': is_admin,
        'is_verwaltung': is_admin or VERWALTUNG in roles,
        'is_media': is_admin or MEDIA in roles,
        'is_hoca': is_admin or HOCA in roles,
        'can_access_panel': bool(roles),
    }
