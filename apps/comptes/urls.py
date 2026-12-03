from django.urls import path

from . import views

urlpatterns = [
    path("auth/inscription/", views.InscriptionView.as_view()),
    path("auth/connexion/", views.ConnexionView.as_view()),
    path("auth/rafraichir/", views.RafraichirView.as_view()),
    path("auth/deconnexion/", views.DeconnexionView.as_view()),
    path("auth/mot-de-passe/oublie/", views.MotDePasseOublieView.as_view()),
    path("auth/mot-de-passe/reinitialiser/", views.MotDePasseReinitialiserView.as_view()),
    path("auth/mot-de-passe/changer/", views.MotDePasseChangerView.as_view()),
    path("profil/", views.ProfilView.as_view()),
    path("compte/", views.CompteView.as_view()),
]
