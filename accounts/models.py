from datetime import timedelta

from django.contrib.auth.models import User
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone

MAX_FAILED_ATTEMPTS = 5
BASE_LOCKOUT_MINUTES = 15


class Role(models.Model):
    name = models.CharField(max_length=20, unique=True)

    class Meta:
        verbose_name = "Rolle"
        verbose_name_plural = "Rollen"
        ordering = ["name"]

    def __str__(self):
        return self.name


class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    failed_attempts = models.IntegerField(default=0)
    lockout_until = models.DateTimeField(null=True, blank=True)
    sperre_count = models.IntegerField(default=0)

    roles = models.ManyToManyField(Role, blank=True)

    def is_locked_out(self):
        return bool(self.lockout_until and timezone.now() < self.lockout_until)

    def reset_attempts(self):
        self.failed_attempts = 0
        self.lockout_until = None
        self.sperre_count = 0
        self.save(update_fields=["failed_attempts", "lockout_until", "sperre_count"])

    def register_failed_attempt(self):
        """Nach 5 Fehlversuchen zeitlich sperren; jede weitere Sperre dauert doppelt so lang
        (15 min, 30 min, 1 h, 2 h, max. 4 h). Konten werden NICHT dauerhaft deaktiviert –
        sonst könnte ein Angreifer jeden Admin aussperren, nur indem er falsche Passwörter eingibt."""
        self.failed_attempts += 1
        if self.failed_attempts >= MAX_FAILED_ATTEMPTS:
            minutes = BASE_LOCKOUT_MINUTES * (2 ** min(self.sperre_count, 4))
            self.lockout_until = timezone.now() + timedelta(minutes=minutes)
            self.failed_attempts = 0
            self.sperre_count += 1
        self.save(update_fields=["failed_attempts", "lockout_until", "sperre_count"])

    def role_names(self):
        return set(self.roles.values_list("name", flat=True))

    def __str__(self):
        return f"{self.user.username} – {', '.join(role.name for role in self.roles.all())}"


@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        UserProfile.objects.get_or_create(user=instance)
