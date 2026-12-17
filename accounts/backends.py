from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend

from .models import UserProfile


class LockoutModelBackend(ModelBackend):
    """Wie ModelBackend, aber mit Sperre nach zu vielen Fehlversuchen.

    Gilt für ALLE Logins (eigene Login-Seite und Django-Admin). Für unbekannte
    Benutzernamen und gesperrte Konten wird trotzdem ein Passwort-Hash berechnet,
    damit man über die Antwortzeit nicht herausfinden kann, welche Konten existieren.
    """

    def authenticate(self, request, username=None, password=None, **kwargs):
        UserModel = get_user_model()
        if username is None:
            username = kwargs.get(UserModel.USERNAME_FIELD)
        if username is None or password is None:
            return None
        try:
            user = UserModel._default_manager.get_by_natural_key(username)
        except UserModel.DoesNotExist:
            UserModel().set_password(password)
            return None

        profile, _ = UserProfile.objects.get_or_create(user=user)
        if profile.is_locked_out():
            UserModel().set_password(password)
            if request is not None:
                request.login_locked_out = True
            return None

        if user.check_password(password) and self.user_can_authenticate(user):
            if profile.failed_attempts or profile.sperre_count or profile.lockout_until:
                profile.reset_attempts()
            return user

        profile.register_failed_attempt()
        return None
