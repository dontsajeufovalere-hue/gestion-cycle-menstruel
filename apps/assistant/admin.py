from django.contrib import admin

from .models import Conversation, Message


@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    list_display = ("titre", "utilisateur", "date_creation")
    search_fields = ("titre",)


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ("conversation", "auteur", "date_envoi")
    list_filter = ("auteur",)
