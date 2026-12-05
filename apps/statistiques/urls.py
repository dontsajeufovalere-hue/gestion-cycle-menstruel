from django.urls import path

from . import views

urlpatterns = [
    path("statistiques/tableau-de-bord/", views.TableauDeBordView.as_view()),
    path("statistiques/cycles/", views.CyclesView.as_view()),
    path("statistiques/symptomes/", views.SymptomesView.as_view()),
    path("statistiques/humeurs/", views.HumeursView.as_view()),
    path("statistiques/sopk/", views.SopkView.as_view()),
]
