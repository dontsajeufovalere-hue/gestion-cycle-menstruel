from django.conf import settings
from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.db import models
from django.utils import timezone

from common.models import BaseModel
from common.validators import duree_cycle_validators, duree_regles_validators


class UtilisateurManager(BaseUserManager):
    use_in_migrations = True

    def _create_user(self, email, password, **extra_fields):
        if not email:
            raise ValueError("L'adresse email est obligatoire.")
        user = self.model(email=self.normalize_email(email), **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra_fields):
        extra_fields.setdefault("role", self.model.Role.UTILISATEUR)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields["role"] = self.model.Role.SUPER_ADMIN
        extra_fields["is_superuser"] = True
        return self._create_user(email, password, **extra_fields)


class Utilisateur(BaseModel, AbstractBaseUser, PermissionsMixin):
    class Role(models.TextChoices):
        UTILISATEUR = "UTILISATEUR", "Utilisateur"
        SUPER_ADMIN = "SUPER_ADMIN", "Super admin"

    email = models.EmailField(unique=True)
    actif = models.BooleanField(default=True)
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.UTILISATEUR)
    date_inscription = models.DateTimeField(default=timezone.now)

    objects = UtilisateurManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    class Meta:
        ordering = ["-date_inscription"]
        verbose_name = "utilisateur"
        verbose_name_plural = "utilisateurs"

    # Django attend is_active / is_staff : on les déduit de nos champs
    @property
    def is_active(self):
        return self.actif

    @property
    def is_staff(self):
        return self.is_superuser or self.role == self.Role.SUPER_ADMIN

    def __str__(self):
        return self.email


class Profil(BaseModel):
    utilisateur = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profil"
    )
    nom = models.CharField(max_length=100, blank=True)
    prenom = models.CharField(max_length=100, blank=True)
    pseudonyme = models.CharField(max_length=100, blank=True)
    date_naissance = models.DateField(null=True, blank=True)
    langue = models.CharField(max_length=10, default="fr")
    # Informations du cycle : facultatives
    duree_cycle_habituelle = models.PositiveSmallIntegerField(
        null=True, blank=True, validators=duree_cycle_validators
    )
    duree_regles_habituelle = models.PositiveSmallIntegerField(
        null=True, blank=True, validators=duree_regles_validators
    )
    date_debut_dernieres_menstruations = models.DateField(null=True, blank=True)
    date_modification = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "profil"
        verbose_name_plural = "profils"

    def __str__(self):
        return self.pseudonyme or str(self.utilisateur)


class CodeReinitialisation(BaseModel):
    """Code de réinitialisation du mot de passe : à usage unique, il expire.

    Seul l'empreinte (SHA-256) est stockée : une fuite de la base ne donne pas de code valide.
    """

    utilisateur = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="codes_reinitialisation"
    )
    code_hash = models.CharField(max_length=64, unique=True)
    date_creation = models.DateTimeField(default=timezone.now)
    date_expiration = models.DateTimeField()
    utilise = models.BooleanField(default=False)

    class Meta:
        verbose_name = "code de réinitialisation"
        verbose_name_plural = "codes de réinitialisation"
