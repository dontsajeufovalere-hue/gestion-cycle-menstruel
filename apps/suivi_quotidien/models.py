from django.conf import settings
from django.db import models

from common.models import BaseModel
from common.validators import intensite_validators


class Symptome(BaseModel):
    """Catalogue prédéfini, géré par les super admins."""

    nom = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    actif = models.BooleanField(default=True)

    class Meta:
        ordering = ["nom"]
        verbose_name = "symptôme"
        verbose_name_plural = "symptômes"

    def __str__(self):
        return self.nom


class Humeur(BaseModel):
    """Catalogue prédéfini, géré par les super admins."""

    nom = models.CharField(max_length=100, unique=True)
    actif = models.BooleanField(default=True)

    class Meta:
        ordering = ["nom"]
        verbose_name = "humeur"
        verbose_name_plural = "humeurs"

    def __str__(self):
        return self.nom


class EnregistrementSymptome(BaseModel):
    utilisateur = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="enregistrements_symptomes"
    )
    # PROTECT : un élément de catalogue se désactive (actif=False), il ne se supprime pas
    symptome = models.ForeignKey(
        Symptome, on_delete=models.PROTECT, related_name="enregistrements"
    )
    date_observation = models.DateField()
    intensite = models.PositiveSmallIntegerField(validators=intensite_validators)
    date_creation = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date_observation"]
        verbose_name = "enregistrement de symptôme"
        verbose_name_plural = "enregistrements de symptômes"
        constraints = [
            models.UniqueConstraint(
                fields=["utilisateur", "symptome", "date_observation"],
                name="unique_symptome_par_jour",
            )
        ]

    def __str__(self):
        return f"{self.symptome} – {self.date_observation}"


class EnregistrementHumeur(BaseModel):
    utilisateur = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="enregistrements_humeurs"
    )
    humeur = models.ForeignKey(Humeur, on_delete=models.PROTECT, related_name="enregistrements")
    date_observation = models.DateField()
    intensite = models.PositiveSmallIntegerField(validators=intensite_validators)
    date_creation = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date_observation"]
        verbose_name = "enregistrement d'humeur"
        verbose_name_plural = "enregistrements d'humeur"
        constraints = [
            models.UniqueConstraint(
                fields=["utilisateur", "humeur", "date_observation"],
                name="unique_humeur_par_jour",
            )
        ]

    def __str__(self):
        return f"{self.humeur} – {self.date_observation}"
