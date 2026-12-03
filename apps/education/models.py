from django.db import models
from django.utils import timezone

from common.models import BaseModel


class Categorie(BaseModel):
    nom = models.CharField(max_length=100, unique=True)

    class Meta:
        ordering = ["nom"]
        verbose_name = "catégorie"
        verbose_name_plural = "catégories"

    def __str__(self):
        return self.nom


class ContenuEducatif(BaseModel):
    categorie = models.ForeignKey(
        Categorie, on_delete=models.PROTECT, related_name="contenus"
    )
    titre = models.CharField(max_length=200)
    sous_titre = models.CharField(max_length=255, blank=True)
    contenu = models.TextField()
    mots_cles = models.CharField(max_length=255, blank=True)
    auteur = models.CharField(max_length=150)
    date_publication = models.DateField(default=timezone.localdate)
    date_modification = models.DateField(auto_now=True)

    class Meta:
        ordering = ["-date_publication"]
        verbose_name = "contenu éducatif"
        verbose_name_plural = "contenus éducatifs"

    def __str__(self):
        return self.titre
