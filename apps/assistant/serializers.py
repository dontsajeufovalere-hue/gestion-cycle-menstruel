from rest_framework import serializers

from common.serializers import RelationDuProprietaire, utilisateur_courant

from .models import Conversation, Message


class ConversationSerializer(serializers.ModelSerializer):
    utilisateur = utilisateur_courant()

    class Meta:
        model = Conversation
        fields = "__all__"


class MessageSerializer(serializers.ModelSerializer):
    conversation = RelationDuProprietaire(queryset=Conversation.objects.all())

    class Meta:
        model = Message
        fields = "__all__"
        read_only_fields = ["auteur"]
