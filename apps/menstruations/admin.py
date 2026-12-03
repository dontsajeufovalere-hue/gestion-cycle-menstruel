from django.contrib import admin

from .models import CyclePrediction, Flux, Menstruation


@admin.register(Menstruation)
class MenstruationAdmin(admin.ModelAdmin):
    list_display = ("utilisateur", "date_debut", "duree_regles", "fin_regles", "date_fin")
    readonly_fields = ("fin_regles", "date_fin", "date_creation", "date_modification")
    list_filter = ("utilisateur",)


@admin.register(Flux)
class FluxAdmin(admin.ModelAdmin):
    list_display = ("menstruation", "date_observation", "abondance")
    list_filter = ("abondance",)


@admin.register(CyclePrediction)
class CyclePredictionAdmin(admin.ModelAdmin):
    list_display = ("utilisateur", "date_debut_estimee", "date_fin_estimee", "date_calcul")
    list_filter = ("utilisateur",)
