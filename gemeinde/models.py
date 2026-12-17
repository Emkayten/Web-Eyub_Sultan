from django.db import models
from django.templatetags.static import static

class VorstandMitglied(models.Model):
    ROLLEN = [
        ('leiter', 'Leiter'),
        ('verwaltung', 'Verwaltung'),
        ('vorstand', 'Vorstand'),
        ('beauftragte', 'Beauftragte/r'),
    ]

    GESCHLECHTER = [
        ('maennlich', 'Männlich'),
        ('weiblich', 'Weiblich'),
    ]

    name = models.CharField(max_length=100)
    aufgabe = models.TextField()
    rolle = models.CharField(max_length=20, choices=ROLLEN)
    geschlecht = models.CharField(max_length=10, choices=GESCHLECHTER)
    bild = models.ImageField(upload_to='vorstandsbilder/', blank=True, null=True)
    reihenfolge = models.PositiveIntegerField("Reihenfolge", default=100,
                                              help_text="Kleinere Zahl = weiter oben")

    class Meta:
        verbose_name = "Vorstandsmitglied"
        verbose_name_plural = "Vorstandsmitglieder"
        ordering = ['rolle', 'reihenfolge', 'name']

    def __str__(self):
        return self.name

    def bild_url(self):
        if self.bild:
            return self.bild.url
        if self.geschlecht == 'weiblich':
            return static('images/female.png')
        return static('images/male.png')