from django.contrib import admin

from .models import EnregistrementHumeur, EnregistrementSymptome, Humeur, Symptome


@admin.register(Symptome)
class SymptomeAdmin(admin.ModelAdmin):
    list_display = ("nom", "actif")
    list_filter = ("actif",)
    search_fields = ("nom",)


@admin.register(Humeur)
class HumeurAdmin(admin.ModelAdmin):
    list_display = ("nom", "actif")
    list_filter = ("actif",)
    search_fields = ("nom",)


@admin.register(EnregistrementSymptome)
class EnregistrementSymptomeAdmin(admin.ModelAdmin):
    list_display = ("utilisateur", "symptome", "date_observation", "intensite")
    list_filter = ("symptome",)


@admin.register(EnregistrementHumeur)
class EnregistrementHumeurAdmin(admin.ModelAdmin):
    list_display = ("utilisateur", "humeur", "date_observation", "intensite")
    list_filter = ("humeur",)
