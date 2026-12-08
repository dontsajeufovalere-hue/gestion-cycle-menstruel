from rest_framework import viewsets

from common.views import ProprietaireMixin

from .models import Conversation, Message
from .serializers import ConversationSerializer, MessageSerializer


class ConversationViewSet(ProprietaireMixin, viewsets.ModelViewSet):
    queryset = Conversation.objects.all()
    serializer_class = ConversationSerializer
    search_fields = ["titre"]


class MessageViewSet(ProprietaireMixin, viewsets.ModelViewSet):
    champ_proprietaire = "conversation__utilisateur"
    queryset = Message.objects.all()
    serializer_class = MessageSerializer
    filterset_fields = ["conversation"]
    ordering_fields = ["date_envoi"]

    def perform_create(self, serializer):
        # Une utilisatrice n'écrit que ses propres messages ;
        # la réponse de l'IA est gérée par le service Assistant (voir services.py).
        serializer.save(auteur=Message.Auteur.UTILISATEUR)
