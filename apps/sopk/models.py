from django.conf import settings
from django.db import models
from django.utils import timezone

from common.models import BaseModel
from common.validators import intensite_validators


class SuiviSOPK(BaseModel):
    """Sa création vaut déclaration d'un diagnostic de SOPK (jamais créé automatiquement)."""

    utilisateur = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="suivi_sopk"
    )
    date_declaration = models.DateField(default=timezone.localdate)
    actif = models.BooleanField(default=True)

    class Meta:
        verbose_name = "suivi SOPK"
        verbose_name_plural = "suivis SOPK"

    def __str__(self):
        return f"Suivi SOPK – {self.utilisateur}"


class ManifestationSOPK(BaseModel):
    """Catalogue prédéfini, géré par les super admins."""

    nom = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    actif = models.BooleanField(default=True)

    class Meta:
        ordering = ["nom"]
        verbose_name = "manifestation SOPK"
        verbose_name_plural = "manifestations SOPK"

    def __str__(self):
        return self.nom


class SuiviManifestationSOPK(BaseModel):
    suivi = models.ForeignKey(
        SuiviSOPK, on_delete=models.CASCADE, related_name="observations"
    )
    manifestation = models.ForeignKey(
        ManifestationSOPK, on_delete=models.PROTECT, related_name="observations"
    )
    date_observation = models.DateField()
    intensite = models.PositiveSmallIntegerField(validators=intensite_validators)
    zones_concernees = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["-date_observation"]
        verbose_name = "observation de manifestation SOPK"
        verbose_name_plural = "observations de manifestations SOPK"
        constraints = [
            models.UniqueConstraint(
                fields=["suivi", "manifestation", "date_observation"],
                name="unique_manifestation_par_jour",
            )
        ]

    def __str__(self):
        return f"{self.manifestation} – {self.date_observation}"
