from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .forms import UtilisateurChangeForm, UtilisateurCreationForm
from .models import Profil, Utilisateur


@admin.register(Utilisateur)
class UtilisateurAdmin(BaseUserAdmin):
    form = UtilisateurChangeForm
    add_form = UtilisateurCreationForm
    list_display = ("email", "role", "actif", "date_inscription")
    list_filter = ("role", "actif")
    search_fields = ("email",)
    ordering = ("email",)
    readonly_fields = ("last_login",)
    filter_horizontal = ("groups", "user_permissions")
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Statut", {"fields": ("actif", "role", "is_superuser", "groups", "user_permissions")}),
        ("Dates", {"fields": ("last_login", "date_inscription")}),
    )
    add_fieldsets = (
        (None, {"classes": ("wide",), "fields": ("email", "password1", "password2", "role")}),
    )


@admin.register(Profil)
class ProfilAdmin(admin.ModelAdmin):
    list_display = ("pseudonyme", "nom", "prenom", "utilisateur", "langue")
    search_fields = ("nom", "prenom", "pseudonyme", "utilisateur__email")
