from django.conf import settings
from django.db import models

from common.models import BaseModel


class Conversation(BaseModel):
    utilisateur = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="conversations"
    )
    titre = models.CharField(max_length=200)
    date_creation = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date_creation"]
        verbose_name = "conversation"
        verbose_name_plural = "conversations"

    def __str__(self):
        return self.titre


class Message(BaseModel):
    class Auteur(models.TextChoices):
        UTILISATEUR = "UTILISATEUR", "Utilisateur"
        IA = "IA", "IA"

    conversation = models.ForeignKey(
        Conversation, on_delete=models.CASCADE, related_name="messages"
    )
    contenu = models.TextField()
    auteur = models.CharField(max_length=20, choices=Auteur.choices)
    date_envoi = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["date_envoi"]
        verbose_name = "message"
        verbose_name_plural = "messages"

    def __str__(self):
        return f"{self.auteur} – {self.contenu[:40]}"
