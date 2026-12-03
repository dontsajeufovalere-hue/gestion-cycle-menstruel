from rest_framework.exceptions import NotFound
from rest_framework.generics import RetrieveUpdateAPIView
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.menstruations.serializers import MenstruationSerializer, representer_prediction
from common.exceptions import RegleMetierError

from . import services
from .models import Profil, Utilisateur
from .serializers import (
    ChangementMotDePasseSerializer,
    ConnexionSerializer,
    EmailSerializer,
    InscriptionSerializer,
    JetonRafraichissementSerializer,
    ProfilSerializer,
    ReinitialisationSerializer,
    SuppressionCompteSerializer,
)


class RoutePublique(APIView):
    """Route sans jeton. Pas d'authentification : un jeton périmé ne doit pas la bloquer."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def donnees(self, serializer_class):
        serializer = serializer_class(data=self.request.data)
        serializer.is_valid(raise_exception=True)
        return serializer.validated_data


class InscriptionView(RoutePublique):
    def post(self, request):
        donnees = self.donnees(InscriptionSerializer)
        utilisateur, profil, menstruation, prediction = services.inscrire(donnees)
        return Response(
            {
                "utilisateur": {
                    "id": utilisateur.id,
                    "email": utilisateur.email,
                    "role": utilisateur.role,
                    "date_inscription": utilisateur.date_inscription,
                },
                "profil": ProfilSerializer(profil).data,
                # null quand les informations du cycle n'ont pas été fournies
                "menstruation": MenstruationSerializer(menstruation).data if menstruation else None,
                "prediction": representer_prediction(prediction) if menstruation else None,
                "jetons": services.emettre_jetons(utilisateur),
            },
            status=201,
        )


class ConnexionView(RoutePublique):
    throttle_scope = "connexion"

    def post(self, request):
        donnees = self.donnees(ConnexionSerializer)
        utilisateur = Utilisateur.objects.filter(email__iexact=donnees["email"].strip()).first()
        # Même réponse que l'email ou le mot de passe soit faux
        if utilisateur is None or not utilisateur.check_password(donnees["mot_de_passe"]):
            raise RegleMetierError("IDENTIFIANTS_INVALIDES", "Email ou mot de passe incorrect.")
        if not utilisateur.actif:
            raise RegleMetierError("COMPTE_INACTIF", "Ce compte est désactivé.")
        return Response(
            {
                "jetons": services.emettre_jetons(utilisateur),
                "utilisateur": {
                    "id": utilisateur.id,
                    "email": utilisateur.email,
                    "role": utilisateur.role,
                },
            }
        )


class RafraichirView(RoutePublique):
    def post(self, request):
        donnees = self.donnees(JetonRafraichissementSerializer)
        refresh = services.lire_refresh(donnees["rafraichissement"])
        return Response({"acces": str(refresh.access_token)})


class DeconnexionView(APIView):
    """Connectée : invalide le jeton de rafraîchissement (204)."""

    def post(self, request):
        serializer = JetonRafraichissementSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        refresh = services.lire_refresh(serializer.validated_data["rafraichissement"])
        if str(refresh["user_id"]) != str(request.user.pk):
            raise RegleMetierError("TOKEN_INVALIDE", "Jeton absent, expiré ou invalide.")
        refresh.blacklist()
        return Response(status=204)


class MotDePasseOublieView(RoutePublique):
    throttle_scope = "mot_de_passe"

    def post(self, request):
        email = self.donnees(EmailSerializer)["email"]
        utilisateur = Utilisateur.objects.filter(email__iexact=email, actif=True).first()
        if utilisateur is not None:
            services.envoyer_code_reinitialisation(utilisateur)
        # Réponse identique que l'email existe ou non : on ne révèle pas les comptes
        return Response(
            {"message": "Si un compte existe pour cet email, un code vient d'être envoyé."}
        )


class MotDePasseReinitialiserView(RoutePublique):
    throttle_scope = "mot_de_passe"

    def post(self, request):
        donnees = self.donnees(ReinitialisationSerializer)
        services.reinitialiser_mot_de_passe(donnees["code"], donnees["nouveau_mot_de_passe"])
        return Response({"message": "Votre mot de passe a été modifié."})


class MotDePasseChangerView(APIView):
    def post(self, request):
        serializer = ChangementMotDePasseSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        donnees = serializer.validated_data
        if not request.user.check_password(donnees["ancien_mot_de_passe"]):
            raise RegleMetierError(
                "MOT_DE_PASSE_INCORRECT", "L'ancien mot de passe est incorrect.", "ancien_mot_de_passe"
            )
        request.user.set_password(donnees["nouveau_mot_de_passe"])
        request.user.save(update_fields=["password"])
        return Response({"message": "Votre mot de passe a été modifié."})


class ProfilView(RetrieveUpdateAPIView):
    """GET et PATCH /profil/ : toujours le profil de la personne connectée."""

    serializer_class = ProfilSerializer
    http_method_names = ["get", "patch", "head", "options"]
    pagination_class = None

    def get_object(self):
        profil = Profil.objects.select_related("utilisateur").filter(
            utilisateur=self.request.user
        ).first()
        if profil is None:
            raise NotFound()
        return profil


class CompteView(APIView):
    """DELETE /compte/ : suppression définitive, confirmée par le mot de passe (204)."""

    def delete(self, request):
        serializer = SuppressionCompteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if not request.user.check_password(serializer.validated_data["mot_de_passe"]):
            raise RegleMetierError(
                "MOT_DE_PASSE_INCORRECT", "Le mot de passe est incorrect.", "mot_de_passe"
            )
        request.user.delete()  # CASCADE : profil, menstruations, flux, enregistrements, suivi…
        return Response(status=204)
