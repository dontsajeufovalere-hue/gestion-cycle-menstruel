from datetime import timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone

from common.models import BaseModel
from common.validators import duree_regles_validators


class Menstruation(BaseModel):
    utilisateur = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="menstruations"
    )
    date_debut = models.DateField()
    duree_regles = models.PositiveSmallIntegerField(validators=duree_regles_validators)
    # Calculée à l'enregistrement : date_debut + duree_regles - 1
    fin_regles = models.DateField(editable=False)
    # Calculée par le service métier (étape suivante) : veille du début de la suivante
    date_fin = models.DateField(null=True, blank=True, editable=False)
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-date_debut"]
        verbose_name = "menstruation"
        verbose_name_plural = "menstruations"

    def save(self, *args, **kwargs):
        self.fin_regles = self.date_debut + timedelta(days=self.duree_regles - 1)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.utilisateur} – {self.date_debut}"


class Flux(BaseModel):
    class Abondance(models.TextChoices):
        PEU_ABONDANTE = "PEU_ABONDANTE", "Peu abondante"
        MODEREE = "MODEREE", "Modérée"
        TRES_ABONDANTE = "TRES_ABONDANTE", "Très abondante"

    menstruation = models.ForeignKey(
        Menstruation, on_delete=models.CASCADE, related_name="flux"
    )
    date_observation = models.DateField()
    abondance = models.CharField(max_length=20, choices=Abondance.choices)
    date_creation = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["date_observation"]
        verbose_name = "flux"
        verbose_name_plural = "flux"
        constraints = [
            models.UniqueConstraint(
                fields=["menstruation", "date_observation"], name="unique_flux_par_jour"
            )
        ]

    def __str__(self):
        return f"{self.date_observation} – {self.abondance}"


class CyclePrediction(BaseModel):
    utilisateur = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="predictions"
    )
    date_debut_estimee = models.DateField(null=True, blank=True)
    date_fin_estimee = models.DateField(null=True, blank=True)
    fin_regles_estimee = models.DateField(null=True, blank=True)
    duree_regles_estimee = models.PositiveSmallIntegerField(null=True, blank=True)
    date_calcul = models.DateTimeField(default=timezone.now)
    message_explicatif = models.TextField(blank=True)

    class Meta:
        ordering = ["-date_calcul"]
        verbose_name = "prédiction de cycle"
        verbose_name_plural = "prédictions de cycle"

    def __str__(self):
        return f"{self.utilisateur} – {self.date_debut_estimee}"
