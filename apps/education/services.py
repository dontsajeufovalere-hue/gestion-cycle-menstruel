"""Recherche dans les contenus éducatifs."""
import unicodedata


def normaliser(texte):
    """Minuscules sans accents : « Règles » et « regles » donnent la même chose."""
    decompose = unicodedata.normalize("NFD", texte.casefold())
    return "".join(c for c in decompose if unicodedata.category(c) != "Mn")


class ContenuSearchService:
    """Recherche par mots dans le titre, le sous-titre, le contenu et les mots-clés.

    - insensible à la casse et aux accents (on tape souvent « regles » sur un téléphone) ;
    - plusieurs mots : chacun doit apparaître quelque part dans le contenu (ET) ;
    - la comparaison se fait en Python pour fonctionner à l'identique sur SQLite et
      PostgreSQL. C'est adapté à un catalogue de quelques centaines d'articles ; au-delà,
      passer à la recherche plein texte de PostgreSQL (SearchVector, extension unaccent).
    """

    @staticmethod
    def rechercher(queryset, texte):
        mots = [normaliser(mot) for mot in (texte or "").split()]
        if not mots:
            return queryset
        identifiants = []
        lignes = queryset.values_list("pk", "titre", "sous_titre", "contenu", "mots_cles")
        for pk, *champs in lignes:
            champs = [normaliser(champ) for champ in champs]
            if all(any(mot in champ for champ in champs) for mot in mots):
                identifiants.append(pk)
        return queryset.filter(pk__in=identifiants)
