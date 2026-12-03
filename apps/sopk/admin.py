from django.contrib import admin

from .models import ManifestationSOPK, SuiviManifestationSOPK, SuiviSOPK


@admin.register(SuiviSOPK)
class SuiviSOPKAdmin(admin.ModelAdmin):
    list_display = ("utilisateur", "date_declaration", "actif")
    list_filter = ("actif",)


@admin.register(ManifestationSOPK)
class ManifestationSOPKAdmin(admin.ModelAdmin):
    list_display = ("nom", "actif")
    list_filter = ("actif",)
    search_fields = ("nom",)


@admin.register(SuiviManifestationSOPK)
class SuiviManifestationSOPKAdmin(admin.ModelAdmin):
    list_display = ("suivi", "manifestation", "date_observation", "intensite")
    list_filter = ("manifestation",)
