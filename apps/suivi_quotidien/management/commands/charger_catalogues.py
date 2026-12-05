"""Charge les catalogues de départ : symptômes, humeurs et manifestations SOPK.

    python manage.py charger_catalogues

Sans danger à relancer : un élément existant n'est jamais modifié (ni sa description, ni son
état actif) et rien n'est supprimé. Les listes ci-dessous sont une proposition de départ à
faire valider par l'équipe ; on les ajuste ensuite depuis l'administration ou l'API.
"""
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.sopk.models import ManifestationSOPK
from apps.suivi_quotidien.models import Humeur, Symptome

SYMPTOMES = [
    ("Douleurs abdominales", "Crampes dans le bas du ventre"),
    ("Douleurs pelviennes", "Douleur ou lourdeur dans le bassin"),
    ("Maux de tête", "Maux de tête, y compris migraineux"),
    ("Douleurs dorsales", "Douleurs dans le bas du dos"),
    ("Ballonnements", "Ventre gonflé ou tendu"),
    ("Nausées", "Envie de vomir ou mal au cœur"),
    ("Fatigue", "Manque d'énergie inhabituel"),
    ("Seins sensibles", "Tension ou douleur dans les seins"),
    ("Acné", "Boutons sur le visage ou le corps"),
    ("Envies de sucre", "Envie marquée d'aliments sucrés"),
    ("Troubles du sommeil", "Difficulté à s'endormir ou réveils fréquents"),
    ("Vertiges", "Étourdissements ou sensation de malaise"),
    ("Troubles digestifs", "Diarrhée ou constipation"),
    ("Saignements entre les règles", "Saignements légers en dehors des règles"),
]

HUMEURS = [
    "Joyeuse",
    "Calme",
    "Énergique",
    "Motivée",
    "Sensible",
    "Triste",
    "Anxieuse",
    "Irritable",
    "Stressée",
    "Découragée",
]

MANIFESTATIONS_SOPK = [
    ("Acné", "Boutons persistants sur le visage, le dos ou la poitrine"),
    ("Pilosité excessive", "Poils épais sur le visage, le ventre ou la poitrine"),
    ("Chute de cheveux", "Cheveux qui s'éclaircissent ou tombent davantage"),
    ("Peau grasse", "Peau ou cheveux gras de façon inhabituelle"),
    ("Prise de poids", "Prise de poids, notamment autour du ventre"),
    ("Difficulté à perdre du poids", "Poids qui reste stable malgré les efforts"),
    ("Fatigue", "Fatigue durable"),
    ("Envies de sucre", "Envie fréquente d'aliments sucrés"),
    ("Taches sombres sur la peau", "Zones plus foncées, souvent au cou ou dans les plis"),
    ("Douleurs pelviennes", "Douleur ou lourdeur dans le bassin"),
    ("Troubles du sommeil", "Difficulté à s'endormir ou sommeil de mauvaise qualité"),
    ("Humeur changeante", "Anxiété, tristesse ou irritabilité"),
]


class Command(BaseCommand):
    help = "Charge les symptômes, humeurs et manifestations SOPK de départ (sans doublon)."

    @transaction.atomic
    def handle(self, *args, **options):
        crees = {
            "symptômes": sum(
                Symptome.objects.get_or_create(nom=nom, defaults={"description": d})[1]
                for nom, d in SYMPTOMES
            ),
            "humeurs": sum(Humeur.objects.get_or_create(nom=nom)[1] for nom in HUMEURS),
            "manifestations SOPK": sum(
                ManifestationSOPK.objects.get_or_create(nom=nom, defaults={"description": d})[1]
                for nom, d in MANIFESTATIONS_SOPK
            ),
        }
        for libelle, nombre in crees.items():
            self.stdout.write(f"{nombre} {libelle} ajouté(s)")
        self.stdout.write(self.style.SUCCESS("Catalogues à jour."))
