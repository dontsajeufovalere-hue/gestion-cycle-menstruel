from django.contrib import admin

from .models import Categorie, ContenuEducatif


@admin.register(Categorie)
class CategorieAdmin(admin.ModelAdmin):
    list_display = ("nom",)
    search_fields = ("nom",)


@admin.register(ContenuEducatif)
class ContenuEducatifAdmin(admin.ModelAdmin):
    list_display = ("titre", "categorie", "auteur", "date_publication")
    list_filter = ("categorie",)
    search_fields = ("titre", "mots_cles", "contenu")
