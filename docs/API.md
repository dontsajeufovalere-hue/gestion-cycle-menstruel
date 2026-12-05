# Référence de l'API

Cette page décrit l'API **telle qu'elle est implémentée aujourd'hui**. La cible fonctionnelle (70 routes) est dans [specification-api.md](specification-api.md) ; les différences sont listées dans [Écarts connus avec la spécification](#écarts-connus-avec-la-spécification).

## Sommaire

1. [Conventions](#conventions)
2. [Codes d'erreur](#codes-derreur)
3. [Droits d'accès](#droits-daccès)
4. [Authentification](#authentification)
5. [Profil et compte](#profil-et-compte)
6. [Menstruations](#menstruations)
7. [Flux journalier](#flux-journalier)
8. [Prédictions](#prédictions)
9. [Calendrier](#calendrier)
10. [Symptômes et humeurs](#symptômes-et-humeurs)
11. [Suivi SOPK](#suivi-sopk)
12. [Statistiques](#statistiques)
13. [Assistant](#assistant)
14. [Contenus éducatifs](#contenus-éducatifs)
15. [Écarts connus avec la spécification](#écarts-connus-avec-la-spécification)

---

## Conventions

| Sujet | Convention |
| --- | --- |
| URL de base | `/api/v1/` ; toutes les routes ci-dessous en sont relatives |
| Format | JSON UTF-8 en entrée et en sortie (`Content-Type: application/json`) |
| Noms des champs | **camelCase** (`dateDebut`, `dureeRegles`). Les paramètres d'URL aussi (`pageSize`, `dateObservation`) |
| Identifiants | UUID, ex. `3f2a9c1e-5b7d-4e8a-9c21-7d4e5f6a8b90` |
| Dates | `YYYY-MM-DD` ; date-heure en ISO 8601 UTC : `2026-12-02T18:09:00Z` |
| Dates « pas dans le futur » | Comparées à la date du serveur avec **un jour de tolérance** : l'application envoie la date locale (le fuseau du Cameroun, UTC+1, peut sinon la placer « dans le futur ») |
| Valeurs vides | Un champ facultatif sans valeur est renvoyé à `null` |
| Champs en lecture seule | Présents dans les réponses, ignorés s'ils sont envoyés (`id`, `finRegles`, `dateFin`, `dateCreation`…) |
| Méthodes | `GET` lire · `POST` créer · `PATCH` modifier certains champs · `PUT` remplacer · `DELETE` supprimer |

### Authentification des requêtes

Toute route exige un jeton d'accès, sauf celles marquées **Public** :

```
Authorization: Bearer <jeton d'accès>
```

Sans jeton, ou avec un jeton expiré ou invalide : **401** `TOKEN_INVALIDE`. Le jeton d'accès dure 30 minutes ; utiliser [`/auth/rafraichir/`](#post-authrafraichir) pour en obtenir un nouveau.

### Pagination

Les listes sont paginées : `?page=1&pageSize=20` (20 par défaut, 100 au maximum).

```json
{
  "count": 42,
  "next": "/api/v1/menstruations/?page=2",
  "previous": null,
  "results": []
}
```

### Filtres, recherche et tri

Disponibles sur les listes, selon la route (indiqué pour chacune) :

- filtre exact : `?<champ>=<valeur>` (ex. `?dateObservation=2026-12-11`) ;
- recherche : `?search=mot` ;
- tri : `?ordering=champ` ou `?ordering=-champ` pour l'ordre décroissant. **Les noms de champs du tri s'écrivent en snake_case** (`?ordering=-date_debut`).

### Format des erreurs

Toute erreur a le même corps :

```json
{
  "code": "MENSTRUATION_AJOUT_INTERDIT",
  "message": "Le début doit suivre la fin des règles de la menstruation la plus récente (2026-12-13).",
  "details": { "dateDebut": ["Le début doit suivre la fin des règles de la menstruation la plus récente (2026-12-13)."] }
}
```

- `code` : identifiant stable, à utiliser côté application pour choisir le message à afficher ;
- `message` : phrase lisible en français ;
- `details` : erreurs par champ (clés en camelCase), vide si non pertinent.

---

## Codes d'erreur

| Code | HTTP | Cas |
| --- | --- | --- |
| `VALIDATION_ERROR` | 400 | Champ manquant ou invalide ; le détail est dans `details` |
| `FLUX_HORS_PERIODE` | 400 | Date de flux hors des jours de règles de la menstruation |
| `ELEMENT_CATALOGUE_INACTIF` | 400 | Symptôme, humeur ou manifestation SOPK désactivé |
| `CODE_INVALIDE` | 400 | Code de réinitialisation expiré, inconnu ou déjà utilisé |
| `MOT_DE_PASSE_INCORRECT` | 400 | Ancien mot de passe ou confirmation faux |
| `IDENTIFIANTS_INVALIDES` | 401 | Email ou mot de passe incorrect (sans préciser lequel) |
| `TOKEN_INVALIDE` | 401 | Jeton absent, expiré ou révoqué |
| `COMPTE_INACTIF` | 403 | Compte désactivé |
| `ACCES_REFUSE` | 403 | Route réservée aux super admins |
| `SOPK_NON_ACTIVE` | 403 | Suivi SOPK non déclaré ou en pause |
| `INTROUVABLE` | 404 | Identifiant inconnu **ou donnée d'une autre utilisatrice** |
| `EMAIL_DEJA_UTILISE` | 409 | Un compte existe déjà avec cet email |
| `MENSTRUATION_EN_DOUBLE` | 409 | Même date de début qu'une menstruation existante |
| `MENSTRUATION_CHEVAUCHEMENT` | 409 | Période qui recouvre une menstruation existante |
| `MENSTRUATION_AJOUT_INTERDIT` | 409 | Ajout entre deux menstruations, ou début qui ne suit pas la fin des règles de la plus récente |
| `MENSTRUATION_HORS_INTERVALLE` | 409 | Modification dont les jours de règles chevauchent une menstruation voisine |
| `MENSTRUATION_NON_DERNIERE` | 409 | Suppression d'une menstruation qui a une suivante |
| `DUREE_INCOMPATIBLE_FLUX` | 409 | Durée réduite alors que des flux tomberaient hors de la nouvelle période |
| `FLUX_EN_DOUBLE` | 409 | Un flux existe déjà pour ce jour |
| `SOPK_DEJA_DECLARE` | 409 | Suivi SOPK déjà créé |
| `CATEGORIE_NON_VIDE` | 409 | Suppression d'une catégorie qui contient des contenus |
| `TROP_DE_REQUETES` | 429 | Limite de tentatives dépassée |
| `REQUETE_INVALIDE` | 400/405/415 | Méthode non autorisée, JSON mal formé… |
| `ERREUR_SERVEUR` | 500 | Erreur inattendue |

---

## Droits d'accès

| Valeur | Signification |
| --- | --- |
| **Public** | Aucun jeton requis |
| **Connectée** | Jeton requis ; l'utilisatrice ne voit et ne modifie que **ses propres données** (une donnée d'une autre répond 404) |
| **Connectée (lecture)** | Lecture pour toute utilisatrice connectée ; écriture réservée aux `SUPER_ADMIN` (403 `ACCES_REFUSE` sinon). Les non-admins ne voient que les éléments `actif = true` des catalogues |
| **Connectée, suivi actif** | Comme « Connectée », et le suivi SOPK doit être déclaré et actif (sinon 403 `SOPK_NON_ACTIVE`) |

Le champ `utilisateur` n'est **jamais envoyé** : le serveur le déduit du jeton.

---

## Authentification

| Méthode | Route | Accès | Rôle |
| --- | --- | --- | --- |
| POST | `/auth/inscription/` | Public | Créer le compte, le profil et, si fournies, la première menstruation et la première prédiction |
| POST | `/auth/connexion/` | Public | Se connecter et obtenir les jetons |
| POST | `/auth/rafraichir/` | Public | Nouveau jeton d'accès à partir du jeton de rafraîchissement |
| POST | `/auth/deconnexion/` | Connectée | Invalider le jeton de rafraîchissement |
| POST | `/auth/mot-de-passe/oublie/` | Public | Demander un code de réinitialisation par email |
| POST | `/auth/mot-de-passe/reinitialiser/` | Public | Choisir un nouveau mot de passe avec le code reçu |
| POST | `/auth/mot-de-passe/changer/` | Connectée | Changer son mot de passe |

### POST /auth/inscription/

Crée en **une seule transaction** le compte, le profil et, si `dateDebutDernieresMenstruations` est fournie, la première menstruation et la première prédiction. Si l'une des étapes échoue, rien n'est créé.

| Champ | Type | Obligatoire | Règle |
| --- | --- | --- | --- |
| `email` | String | Oui | Format email, unique (insensible à la casse) |
| `motDePasse` | String | Oui | 8 caractères minimum ; stocké haché, jamais renvoyé |
| `nom`, `prenom`, `pseudonyme` | String | Non | 100 caractères max |
| `dateNaissance` | Date | Non | Pas dans le futur |
| `langue` | String | Non | `fr` par défaut |
| `dureeCycleHabituelle` | Integer | Non | Jours, de 15 à 90 |
| `dureeReglesHabituelle` | Integer | Non | Jours, de 1 à 15 ; **obligatoire si** `dateDebutDernieresMenstruations` est renseignée |
| `dateDebutDernieresMenstruations` | Date | Non | Pas dans le futur ; crée la première menstruation ; **non modifiable ensuite** |

**201 Created** — `menstruation` et `prediction` valent `null` si les informations de cycle n'ont pas été fournies :

```json
{
  "utilisateur": { "id": "3f2a9c1e-5b7d-4e8a-9c21-7d4e5f6a8b90", "email": "awa@exemple.cm", "role": "UTILISATEUR", "dateInscription": "2026-12-03T09:12:00Z" },
  "profil": {
    "id": "7c1d0b2e-…", "email": "awa@exemple.cm", "nom": "", "prenom": "", "pseudonyme": "Awa",
    "dateNaissance": null, "langue": "fr",
    "dureeCycleHabituelle": 30, "dureeReglesHabituelle": 5,
    "dateDebutDernieresMenstruations": "2026-11-10", "dateModification": "2026-12-03T09:12:00Z"
  },
  "menstruation": {
    "id": "b1c2…", "dateDebut": "2026-11-10", "dureeRegles": 5,
    "finRegles": "2026-11-14", "dateFin": "2026-12-09",
    "dateCreation": "2026-12-03T09:12:00Z", "dateModification": "2026-12-03T09:12:00Z"
  },
  "prediction": {
    "predictionPossible": true, "type": "COMPLETE",
    "dateDebutEstimee": "2026-12-10", "dateFinEstimee": "2027-01-08",
    "finReglesEstimee": "2026-12-14", "dureeReglesEstimee": 5,
    "dateCalcul": "2026-12-03T09:12:00Z",
    "messageExplicatif": "Estimation basée sur la durée de cycle habituelle de votre profil (30 jours).",
    "enRetardDeJours": null
  },
  "jetons": { "acces": "eyJ…", "rafraichissement": "eyJ…" }
}
```

**Erreurs** : 400 `VALIDATION_ERROR` · 409 `EMAIL_DEJA_UTILISE`.

### POST /auth/connexion/

Corps : `{ "email": "…", "motDePasse": "…" }`.

**200 OK** : `{ "jetons": { "acces", "rafraichissement" }, "utilisateur": { "id", "email", "role" } }`

**Erreurs** : 401 `IDENTIFIANTS_INVALIDES` (même réponse si l'email ou le mot de passe est faux) · 403 `COMPTE_INACTIF` · 429 `TROP_DE_REQUETES` (au-delà de 10 tentatives par minute).

### POST /auth/rafraichir/

Corps : `{ "rafraichissement": "eyJ…" }` → **200** `{ "acces": "eyJ…" }`.
**Erreur** : 401 `TOKEN_INVALIDE` (jeton expiré, révoqué, ou qui n'est pas un jeton de rafraîchissement).

### POST /auth/deconnexion/

Corps : `{ "rafraichissement": "eyJ…" }` → **204** sans corps. Le jeton ne peut plus être rafraîchi.
**Erreur** : 401 `TOKEN_INVALIDE` (jeton invalide ou appartenant à un autre compte).

### POST /auth/mot-de-passe/oublie/

Corps : `{ "email": "awa@exemple.cm" }` → **200** avec **le même message que l'email existe ou non** (on ne révèle pas les comptes). Si le compte existe, un code est envoyé par email ; un nouveau code annule les précédents. Limité à 5 demandes par heure.

### POST /auth/mot-de-passe/reinitialiser/

Corps : `{ "code": "…", "nouveauMotDePasse": "…" }` → **200**. Le code est à **usage unique** et valable **1 heure**. Toutes les sessions existantes du compte sont révoquées.
**Erreur** : 400 `CODE_INVALIDE`.

### POST /auth/mot-de-passe/changer/

Corps : `{ "ancienMotDePasse": "…", "nouveauMotDePasse": "…" }` → **200**.
**Erreur** : 400 `MOT_DE_PASSE_INCORRECT`.

### Exemple de session

```bash
# connexion
curl -X POST /api/v1/auth/connexion/ -H "Content-Type: application/json" \
     -d '{"email":"awa@exemple.cm","motDePasse":"motdepasse1"}'

# appel authentifié
curl /api/v1/profil/ -H "Authorization: Bearer <acces>"

# jeton d'accès expiré (401) → rafraîchir
curl -X POST /api/v1/auth/rafraichir/ -H "Content-Type: application/json" \
     -d '{"rafraichissement":"<rafraichissement>"}'
```

---

## Profil et compte

| Méthode | Route | Accès | Rôle |
| --- | --- | --- | --- |
| GET | `/profil/` | Connectée | Consulter son profil |
| PATCH | `/profil/` | Connectée | Modifier un ou plusieurs champs |
| DELETE | `/compte/` | Connectée | Supprimer son compte et **toutes** ses données |

Il n'y a pas d'identifiant dans l'URL : la route agit toujours sur la personne connectée.

| Champ | Type | Modifiable | Description |
| --- | --- | --- | --- |
| `id` | UUID | Non | Identifiant du profil |
| `email` | String | Non | Rappel de l'email du compte |
| `nom`, `prenom`, `pseudonyme` | String | Oui | Identité |
| `dateNaissance` | Date, nullable | Oui | Pas dans le futur |
| `langue` | String | Oui | Langue de l'interface |
| `dureeCycleHabituelle` | Integer, nullable | Oui | 15 à 90 jours |
| `dureeReglesHabituelle` | Integer, nullable | Oui | 1 à 15 jours |
| `dateDebutDernieresMenstruations` | Date, nullable | **Non** | Fixée à l'inscription ; la modifier répond 400 `VALIDATION_ERROR` (corriger la première menstruation à la place) |
| `dateModification` | DateTime | Non | Dernière modification |

Modifier `dureeCycleHabituelle` recalcule la `dateFin` de la menstruation la plus récente et les prédictions.

**DELETE /compte/** — corps `{ "motDePasse": "…" }` → **204**. Suppression **définitive** : compte, profil, menstruations, flux, enregistrements, suivi SOPK, conversations. Erreur : 400 `MOT_DE_PASSE_INCORRECT`.

---

## Menstruations

Une **menstruation correspond à un cycle** : elle commence au premier jour des règles et se termine la veille des règles suivantes.

| Méthode | Route | Accès | Rôle |
| --- | --- | --- | --- |
| GET | `/menstruations/` | Connectée | Lister (de la plus récente à la plus ancienne), sans le flux |
| POST | `/menstruations/` | Connectée | Enregistrer une menstruation |
| GET | `/menstruations/{id}/` | Connectée | Détail **avec son flux journalier** |
| PATCH | `/menstruations/{id}/` | Connectée | Corriger la date de début et/ou la durée |
| DELETE | `/menstruations/{id}/` | Connectée | Supprimer la plus récente (**204**) |

`PUT` n'est pas prévu (405) : on corrige avec `PATCH`.

**Filtres** : `?dateDebutMin=2026-09-01` et `?dateDebutMax=2026-09-30` (bornes incluses). Tri : `?ordering=date_debut` ou `-date_debut`. Pagination : voir [conventions](#pagination).

### Champs d'une menstruation

| Champ | Type | Envoyé | Description |
| --- | --- | --- | --- |
| `id` | UUID | Non | Identifiant |
| `dateDebut` | Date | **Oui** | Premier jour des règles ; pas dans le futur |
| `dureeRegles` | Integer | **Oui** | Jours de saignement, de 1 à 15 |
| `finRegles` | Date | Non, calculée | `dateDebut + dureeRegles − 1` : dernier jour de saignement |
| `dateFin` | Date, nullable | Non, calculée | Veille du début de la menstruation suivante. Pour la plus récente : `dateDebut + durée du cycle − 1`, avec la durée du profil tant qu'aucun cycle réel n'existe, puis la moyenne des cycles réels ; `null` si aucune durée n'est connue |
| `dateCreation`, `dateModification` | DateTime | Non | Traçabilité |

Le **détail** (`GET /menstruations/{id}/`) ajoute `flux` : la liste des flux triés par date, chacun avec `id`, `dateObservation`, `abondance` (et `dateCreation`).

### Règles

| Opération | Règle | Erreur |
| --- | --- | --- |
| Ajout | Après la plus récente (début postérieur à sa `finRegles`) ou avant la première. Jamais entre deux | 409 `MENSTRUATION_AJOUT_INTERDIT` |
| Ajout | Pas de doublon de date de début | 409 `MENSTRUATION_EN_DOUBLE` |
| Ajout avant la première | Les jours de règles ne doivent pas atteindre la première menstruation | 409 `MENSTRUATION_CHEVAUCHEMENT` |
| Modification | Les jours de règles ne chevauchent aucune menstruation voisine | 409 `MENSTRUATION_HORS_INTERVALLE` |
| Modification | Réduire la durée est refusé si des flux sortiraient de la période (dates listées dans `details.fluxHorsPeriode`) | 409 `DUREE_INCOMPATIBLE_FLUX` |
| Suppression | Seule la plus récente ; ses flux sont supprimés avec elle | 409 `MENSTRUATION_NON_DERNIERE` |

Chaque ajout, modification ou suppression **recalcule** les `dateFin` concernées et la prédiction.

### Réponse du POST et du PATCH

`POST /menstruations/` (**201**) et `PATCH /menstruations/{id}/` (**200**) renvoient la **même forme** : la menstruation, la menstruation précédente dont la `dateFin` vient d'être recalculée, et la prédiction à jour. L'application n'a donc pas à relire ces deux informations.

| Clé | Contenu |
| --- | --- |
| `menstruation` | Les champs de la menstruation créée ou modifiée (sans le flux) |
| `menstruationPrecedente` | `{ id, dateDebut, dateFin }` de la menstruation juste avant ; `null` s'il n'y en a pas (première menstruation, ou ajout avant la première) |
| `prediction` | Même forme que [`GET /predictions/courante/`](#get-predictionscourante) |

Requête :

```json
{ "dateDebut": "2026-12-10", "dureeRegles": 4 }
```

Réponse **201** (avec une menstruation du 10 novembre déjà enregistrée) :

```json
{
  "menstruation": {
    "id": "d4e5…", "dateDebut": "2026-12-10", "dureeRegles": 4,
    "finRegles": "2026-12-13", "dateFin": "2027-01-08",
    "dateCreation": "2026-12-10T08:00:00Z", "dateModification": "2026-12-10T08:00:00Z"
  },
  "menstruationPrecedente": { "id": "b1c2…", "dateDebut": "2026-11-10", "dateFin": "2026-12-09" },
  "prediction": {
    "predictionPossible": true, "type": "COMPLETE",
    "dateDebutEstimee": "2027-01-09", "dateFinEstimee": "2027-02-07",
    "finReglesEstimee": "2027-01-13", "dureeReglesEstimee": 5,
    "dateCalcul": "2026-12-10T08:00:00Z",
    "messageExplicatif": "Estimation basée sur la moyenne de 1 cycle.",
    "enRetardDeJours": null
  }
}
```

### Exemple d'erreur de modification

```json
{
  "code": "DUREE_INCOMPATIBLE_FLUX",
  "message": "Des flux enregistrés tomberaient hors de la nouvelle période de règles : supprimez-les d'abord.",
  "details": {
    "dureeRegles": ["Des flux enregistrés tomberaient hors de la nouvelle période de règles : supprimez-les d'abord."],
    "fluxHorsPeriode": ["2026-12-13"]
  }
}
```

---

## Flux journalier

L'abondance des règles pour un jour de saignement. Un flux est **toujours rattaché à une menstruation** : à la création elle est donnée par l'URL, ensuite par le flux lui-même. Elle n'est jamais envoyée dans le corps.

| Méthode | Route | Accès | Rôle |
| --- | --- | --- | --- |
| GET | `/menstruations/{id}/flux/` | Connectée | Lister le flux de la menstruation, trié par date (paginé) |
| POST | `/menstruations/{id}/flux/` | Connectée | Enregistrer l'abondance d'un jour (**201**) |
| PATCH | `/flux/{id}/` | Connectée | Corriger l'abondance ou la date |
| DELETE | `/flux/{id}/` | Connectée | Supprimer le flux d'un jour (**204**) |

Il n'existe pas de `GET /flux/` ni de `POST /flux/` (404). La menstruation d'une autre utilisatrice répond 404.

| Champ | Type | Envoyé | Description |
| --- | --- | --- | --- |
| `id` | UUID | Non | Identifiant |
| `dateObservation` | Date | Oui | Entre `dateDebut` et `finRegles` de la menstruation ; pas dans le futur |
| `abondance` | String | Oui | `PEU_ABONDANTE`, `MODEREE` ou `TRES_ABONDANTE` |
| `dateCreation` | DateTime | Non | Moment de la saisie |

```json
{ "dateObservation": "2026-12-11", "abondance": "TRES_ABONDANTE" }
```

**Erreurs** : 400 `FLUX_HORS_PERIODE` (date avant le début ou après la fin des règles) · 409 `FLUX_EN_DOUBLE` (un seul flux par jour et par menstruation).

---

## Prédictions

Calculées **par le serveur** à partir des menstruations ; l'application ne les envoie jamais (`POST` répond 405).

| Méthode | Route | Accès | Rôle |
| --- | --- | --- | --- |
| GET | `/predictions/courante/` | Connectée | La prédiction à afficher (la plus récente), ou son absence |
| GET | `/predictions/` | Connectée | Historique : une ligne seulement quand le résultat change |

### GET /predictions/courante/

Répond **toujours 200** : l'absence de prédiction n'est pas une erreur. Trois formes, distinguées par `predictionPossible` et `type` :

| Situation | `predictionPossible` | `type` |
| --- | --- | --- |
| Aucune menstruation | `false` | absent (le corps contient `message`) |
| Une menstruation, sans durée de cycle connue (profil vide) | `true` | `PARTIELLE` |
| Au moins un cycle (réel, ou durée du profil) | `true` | `COMPLETE` |

**Prédiction complète** :

```json
{
  "predictionPossible": true, "type": "COMPLETE",
  "dateDebutEstimee": "2027-01-09", "dateFinEstimee": "2027-02-07",
  "finReglesEstimee": "2027-01-13", "dureeReglesEstimee": 5,
  "dateCalcul": "2026-12-10T09:30:00Z",
  "messageExplicatif": "Estimation basée sur la moyenne de 1 cycle.",
  "enRetardDeJours": null
}
```

**Prédiction partielle** : seule la durée estimée des règles est renseignée, les trois dates valent `null`.

```json
{
  "predictionPossible": true, "type": "PARTIELLE",
  "dateDebutEstimee": null, "dateFinEstimee": null, "finReglesEstimee": null,
  "dureeReglesEstimee": 5, "dateCalcul": "2026-12-02T18:10:00Z",
  "messageExplicatif": "…", "enRetardDeJours": null
}
```

**Aucune prédiction** :

```json
{
  "predictionPossible": false,
  "message": "Indiquez la date de début de vos dernières règles pour obtenir une première estimation."
}
```

### Retard

`enRetardDeJours` vaut le nombre de jours de retard quand la date estimée est dépassée sans nouvelle menstruation, sinon `null`. **L'estimation n'est jamais décalée automatiquement** : `dateDebutEstimee` reste la même et l'application invite à enregistrer les règles. Si les cycles varient de plus de 7 jours entre le plus court et le plus long, le `messageExplicatif` le signale.

### Formules (prédiction complète)

- `dateDebutEstimee` = début de la menstruation la plus récente + durée moyenne des cycles
- `dureeReglesEstimee` = durée moyenne des règles
- `finReglesEstimee` = `dateDebutEstimee` + `dureeReglesEstimee` − 1 jour
- `dateFinEstimee` = `dateDebutEstimee` + durée moyenne des cycles − 1 jour

Les moyennes portent sur les **cycles réels** et sont arrondies à l'entier le plus proche, la moitié vers le haut (4,5 → 5). La durée du profil ne sert qu'avant le premier cycle réel.

**Exemple** : menstruations du 10 novembre (5 jours) et du 10 décembre 2026 (4 jours) → cycle de 30 jours ; début estimé le **9 janvier 2027**, fin des règles le **13 janvier**, fin de la menstruation le **7 février**.

### GET /predictions/

Historique paginé de toutes les prédictions calculées (lecture seule), de la plus récente à la plus ancienne. Tri : `?ordering=date_calcul`. Il n'y a pas de route de détail.

---

## Calendrier

Pour l'écran Calendrier : les règles **réelles** et les règles **estimées** d'un mois, toujours séparées.

| Méthode | Route | Accès | Rôle |
| --- | --- | --- | --- |
| GET | `/calendrier/?mois=2027-01` | Connectée | Règles réelles et estimées du mois demandé |

`mois` s'écrit `AAAA-MM` (année entre 1900 et 2100). **Sans paramètre, c'est le mois en cours.** Un format invalide répond 400 `VALIDATION_ERROR` (`details.mois`).

Exemple pour décembre 2026 (une menstruation du 10 au 13 décembre, prochaines règles estimées en janvier) :

```json
{
  "mois": "2026-12",
  "reglesReelles": [
    { "menstruationId": "d4e5…", "debut": "2026-12-10", "fin": "2026-12-13" }
  ],
  "reglesEstimees": null
}
```

Le mois suivant, `GET /calendrier/?mois=2027-01` renvoie les règles estimées :

```json
{
  "mois": "2027-01",
  "reglesReelles": [],
  "reglesEstimees": { "debut": "2027-01-09", "fin": "2027-01-13" }
}
```

| Champ | Contenu |
| --- | --- |
| `reglesReelles` | Les menstruations dont les **jours de saignement** (`debut` à `fin` = `finRegles`) touchent le mois, y compris celle qui commence le mois précédent et se prolonge. Liste vide s'il n'y en a pas. `menstruationId` permet d'ouvrir le [détail](#menstruations) |
| `reglesEstimees` | Les règles de la [prédiction courante](#get-predictionscourante), **seulement** si elle est complète **et** que ses jours de règles estimés tombent dans ce mois. Sinon `null` : prédiction partielle ou absente, ou règles estimées dans un autre mois |

Seules les **prochaines** règles sont estimées : les mois plus lointains n'ont pas de `reglesEstimees`. Seules les données de la personne connectée sont lues.

---

## Symptômes et humeurs

L'utilisatrice **choisit** dans un catalogue prédéfini, géré par les super admins ; elle y enregistre ses observations avec une **intensité de 1 à 5** (étoiles).

### Catalogues

| Méthode | Route | Accès | Rôle |
| --- | --- | --- | --- |
| GET | `/catalogues/symptomes/` | Connectée (lecture) | Lister les symptômes actifs |
| POST | `/catalogues/symptomes/` | Super admin | Ajouter un symptôme |
| PATCH | `/catalogues/symptomes/{id}/` | Super admin | Modifier ou désactiver un symptôme |
| GET | `/catalogues/humeurs/` | Connectée (lecture) | Lister les humeurs actives |
| POST | `/catalogues/humeurs/` | Super admin | Ajouter une humeur |
| PATCH | `/catalogues/humeurs/{id}/` | Super admin | Modifier ou désactiver une humeur |

Le catalogue des manifestations SOPK suit le même modèle sous `/catalogues/manifestations-sopk/` (voir [Suivi SOPK](#suivi-sopk)).

- **Pas de suppression** (`DELETE` répond 405) et pas de `GET` sur le détail : un élément retiré passe à `"actif": false`, ce qui conserve les anciens enregistrements qui y font référence.
- Un utilisateur non super admin ne reçoit que les éléments **actifs** ; un super admin voit tout.
- Filtre `?actif=true|false`, recherche `?search=`. Liste paginée (utiliser `?pageSize=100` pour tout charger d'un coup).
- Champs : `id`, `nom` (unique), `description` (symptômes et manifestations seulement), `actif`.

```json
{ "id": "8a7b…", "nom": "Douleurs abdominales", "description": "Crampes dans le bas du ventre", "actif": true }
```

> **Contenu de départ** : `python manage.py charger_catalogues` ajoute une proposition de symptômes, d'humeurs et de manifestations SOPK. La commande peut être relancée sans danger : elle n'écrase et ne supprime jamais rien. La liste est à faire valider par l'équipe.

### Enregistrements

| Méthode | Route | Accès | Rôle |
| --- | --- | --- | --- |
| GET | `/enregistrements-symptomes/` | Connectée | Lister ses symptômes enregistrés |
| POST | `/enregistrements-symptomes/` | Connectée | Enregistrer un symptôme (**201**, ou **200** si mis à jour) |
| GET, PATCH, DELETE | `/enregistrements-symptomes/{id}/` | Connectée | Lire, corriger, supprimer (**204**) |
| GET | `/enregistrements-humeurs/` | Connectée | Lister ses humeurs enregistrées |
| POST | `/enregistrements-humeurs/` | Connectée | Enregistrer une humeur (**201** ou **200**) |
| GET, PATCH, DELETE | `/enregistrements-humeurs/{id}/` | Connectée | Lire, corriger, supprimer |

Les deux familles ont les mêmes champs ; seul le nom du champ catalogue change (`symptome` ou `humeur`). `PUT` n'est pas prévu (405).

| Champ | Type | Envoyé | Description |
| --- | --- | --- | --- |
| `id` | UUID | Non | Identifiant |
| `symptome` / `humeur` | UUID | Oui | Élément du catalogue, **qui doit être actif**. En **sortie**, il est détaillé : `{ "id": "…", "nom": "…" }` |
| `dateObservation` | Date | Oui | Jour concerné ; pas dans le futur (un jour de tolérance) |
| `intensite` | Integer | Oui | De 1 à 5 étoiles |
| `dateCreation` | DateTime | Non | Moment de la saisie |

**Un seul enregistrement par jour et par élément.** Plusieurs enregistrements le même jour sont permis avec des éléments **différents**. Renvoyer le **même élément le même jour** ne crée pas de doublon : l'intensité est mise à jour et la réponse est **200** au lieu de 201 (l'`id` reste celui de l'enregistrement existant).

**Filtres** de la liste : `?dateMin=2026-12-01`, `?dateMax=2026-12-31` (bornes incluses), `?symptome=<uuid>` ou `?humeur=<uuid>`. Tri par défaut : du plus récent au plus ancien ; `?ordering=intensite` possible.

Requête :

```json
{ "symptome": "8a7b…", "dateObservation": "2026-12-11", "intensite": 4 }
```

Réponse **201** :

```json
{
  "id": "c9d8…",
  "symptome": { "id": "8a7b…", "nom": "Douleurs abdominales" },
  "dateObservation": "2026-12-11",
  "intensite": 4,
  "dateCreation": "2026-12-11T20:15:00Z"
}
```

**Erreurs** :

| Cas | Réponse |
| --- | --- |
| Intensité hors 1 à 5, date future, élément inexistant, champ manquant | 400 `VALIDATION_ERROR` |
| Élément du catalogue désactivé (à la création ou au renvoi du même jour) | 400 `ELEMENT_CATALOGUE_INACTIF` |
| `PATCH` qui déplacerait l'enregistrement sur un jour/élément déjà enregistré | 400 `VALIDATION_ERROR` |

Un enregistrement **déjà fait** avec un élément ensuite désactivé reste lisible, et son intensité reste corrigeable.

---

## Suivi SOPK

Le suivi est **réservé aux utilisatrices qui déclarent un diagnostic déjà posé par un professionnel de santé**. Il n'est jamais créé automatiquement, et l'application ne déduit jamais un SOPK de symptômes ou de cycles irréguliers.

| Méthode | Route | Accès | Rôle |
| --- | --- | --- | --- |
| GET | `/sopk/` | Connectée | Consulter son suivi (**404** si jamais déclaré) |
| POST | `/sopk/` | Connectée | Déclarer le diagnostic et activer le suivi (**201**, aucun corps) |
| PATCH | `/sopk/` | Connectée | Mettre en pause ou reprendre le suivi |
| DELETE | `/sopk/` | Connectée | Supprimer le suivi **et toutes ses observations** (**204**) |
| GET | `/catalogues/manifestations-sopk/` | Connectée (lecture) | Lister les manifestations actives |
| POST, PATCH | `/catalogues/manifestations-sopk/` et `/{id}/` | Super admin | Gérer le catalogue (même fonctionnement que [les autres catalogues](#catalogues) : pas de suppression, désactivation par `actif: false`) |
| GET | `/sopk/observations/` | Connectée, suivi actif | Lister ses observations |
| POST | `/sopk/observations/` | Connectée, suivi actif | Enregistrer une observation |
| GET, PATCH, DELETE | `/sopk/observations/{id}/` | Connectée, suivi actif | Lire, corriger, supprimer une observation |

Il n'y a pas d'identifiant dans l'URL du suivi : la route agit toujours sur la personne connectée.

### Le suivi

| Champ | Type | Envoyé | Description |
| --- | --- | --- | --- |
| `id` | UUID | Non | Identifiant |
| `dateDeclaration` | Date | Non | Jour de la création du suivi, qui vaut déclaration d'un diagnostic déjà posé |
| `actif` | Boolean | **Oui au PATCH** | Active ou met en pause le suivi, sans effacer l'historique |

- **`POST /sopk/`** : aucun corps. La création vaut déclaration ; l'application affiche d'abord un écran de confirmation. Tout corps envoyé est ignoré.
- **`PATCH /sopk/`** : `{ "actif": false }` met en pause (l'historique est conservé), `{ "actif": true }` reprend. `actif` est obligatoire (400 `VALIDATION_ERROR` sinon).
- **`DELETE /sopk/`** : supprime le suivi et ses observations (par exemple après une activation par erreur). On peut redéclarer ensuite. La mise en pause, elle, conserve l'historique.

```json
{ "id": "5d6e…", "dateDeclaration": "2026-12-05", "actif": true }
```

### Observation d'une manifestation

| Champ | Type | Envoyé | Description |
| --- | --- | --- | --- |
| `id` | UUID | Non | Identifiant |
| `manifestation` | UUID | Oui | Élément **actif** du catalogue (acné, pilosité excessive, chute de cheveux…). En **sortie**, détaillé : `{ "id": "…", "nom": "…" }` |
| `dateObservation` | Date | Oui | Jour concerné ; pas dans le futur (un jour de tolérance) |
| `intensite` | Integer | Oui | De 1 à 5 étoiles |
| `zonesConcernees` | String | Non | Parties du corps touchées (« visage, dos », « cuir chevelu »…) |

Requête :

```json
{ "manifestation": "f3a4…", "dateObservation": "2026-12-05", "intensite": 3, "zonesConcernees": "visage, dos" }
```

Réponse **201** :

```json
{
  "id": "9b8a…",
  "manifestation": { "id": "f3a4…", "nom": "Acné" },
  "dateObservation": "2026-12-05",
  "intensite": 3,
  "zonesConcernees": "visage, dos"
}
```

Les observations suivent les **mêmes règles que les [enregistrements de symptômes](#enregistrements)** :

- **un seul enregistrement par jour et par manifestation** : renvoyer la même manifestation le même jour met à jour l'intensité (et les `zonesConcernees` si elles sont envoyées) et répond **200** au lieu de 201 ; une autre manifestation le même jour est permise ;
- une manifestation désactivée est refusée à l'enregistrement, mais une observation déjà faite reste lisible et corrigeable ;
- un `PATCH` qui déplacerait l'observation sur un jour/manifestation déjà enregistré est refusé (400).

**Filtres** de la liste : `?dateMin=`, `?dateMax=` (bornes incluses), `?manifestation=<uuid>`. Tri par défaut : du plus récent au plus ancien ; `?ordering=intensite` possible. `PUT` n'est pas prévu (405).

**Erreurs** :

| Cas | Réponse |
| --- | --- |
| Route d'observation sans suivi déclaré, ou suivi en pause | 403 `SOPK_NON_ACTIVE` |
| `POST /sopk/` alors que le suivi existe | 409 `SOPK_DEJA_DECLARE` |
| `GET`, `PATCH`, `DELETE /sopk/` sans suivi déclaré | 404 `INTROUVABLE` |
| Intensité hors 1 à 5, date future, manifestation inconnue | 400 `VALIDATION_ERROR` |
| Manifestation désactivée | 400 `ELEMENT_CATALOGUE_INACTIF` |

---

## Statistiques

Calculées **à la demande** à partir des enregistrements existants : rien n'est stocké ni copié. Toutes ces routes sont en lecture seule et ne renvoient que les données de la personne connectée.

| Méthode | Route | Accès | Données retournées |
| --- | --- | --- | --- |
| GET | `/statistiques/tableau-de-bord/` | Connectée | Prochaine menstruation estimée, durées moyennes, dernière menstruation, dernières saisies |
| GET | `/statistiques/cycles/` | Connectée | Durée de chaque cycle et de chaque période de règles, avec les moyennes |
| GET | `/statistiques/symptomes/` | Connectée | Fréquence et intensité moyenne par symptôme |
| GET | `/statistiques/humeurs/` | Connectée | Évolution de l'intensité par humeur |
| GET | `/statistiques/sopk/` | Connectée, suivi actif | Évolution des manifestations SOPK (403 `SOPK_NON_ACTIVE` sinon) |

> La forme de ces réponses est **provisoire** (voir la spécification) : elle sera figée avec le modèle des statistiques.

### Paramètre commun : `periode`

| Valeur | Fenêtre |
| --- | --- |
| `1M` | le dernier mois |
| `3M` | les 3 derniers mois (**défaut**) |
| `6M` | les 6 derniers mois |
| `TOUT` | tout l'historique |

La casse est libre (`6m` marche). Toute autre valeur : 400 `VALIDATION_ERROR` (`details.periode`). La réponse rappelle la période dans `periode`. La fenêtre part du même jour il y a N mois (le 11 décembre, `3M` commence le 11 septembre). Pour les cycles, c'est la **date de début** de la menstruation qui compte ; pour les saisies, la **date d'observation**.

### Moyennes

Les moyennes des statistiques sont données **avec une décimale** (`29,5`), la moitié arrondie vers le haut. Ce sont d'autres chiffres que ceux des [prédictions](#prédictions), qui utilisent des moyennes arrondies à l'entier.

### GET /statistiques/cycles/

Seuls les **cycles réels** comptent : une menstruation **suivie d'une autre** (`dureeCycle` = écart entre les deux dates de début). Le **cycle en cours** n'y figure pas, car sa fin n'est qu'estimée. Les cycles sont triés du plus ancien au plus récent.

```json
{
  "periode": "6M",
  "cycles": [
    { "menstruationId": "b1c2…", "dateDebut": "2026-10-10", "dureeCycle": 31, "dureeRegles": 4 },
    { "menstruationId": "d4e5…", "dateDebut": "2026-11-10", "dureeCycle": 30, "dureeRegles": 5 }
  ],
  "moyennes": { "dureeCycle": 30.5, "dureeRegles": 4.5 }
}
```

Sans cycle réel sur la période : `cycles` est vide, `moyennes` vaut `null` et un `message` explique ce qui manque (« Enregistrez au moins deux menstruations… » ou « Aucun cycle complet sur cette période : essayez une période plus longue. »).

### GET /statistiques/symptomes/

Un élément par symptôme enregistré sur la période, **du plus fréquent au moins fréquent** (puis par nom). `frequence` est le nombre de jours enregistrés (un enregistrement par jour et par symptôme).

```json
{
  "periode": "3M",
  "symptomes": [
    { "symptome": { "id": "8a7b…", "nom": "Douleurs abdominales" }, "frequence": 3, "intensiteMoyenne": 4.0 },
    { "symptome": { "id": "9c1d…", "nom": "Migraine" }, "frequence": 1, "intensiteMoyenne": 2.0 }
  ]
}
```

Aucun enregistrement : `symptomes` vide et un `message`.

### GET /statistiques/humeurs/ et GET /statistiques/sopk/

Même principe, avec en plus `evolution` : la suite chronologique des intensités (du plus ancien au plus récent), pour tracer une courbe. La clé de l'élément est `humeur` ou `manifestation`, et la liste s'appelle `humeurs` ou `manifestations`.

```json
{
  "periode": "3M",
  "humeurs": [
    {
      "humeur": { "id": "a1b2…", "nom": "Joyeuse" },
      "frequence": 2,
      "intensiteMoyenne": 3.0,
      "evolution": [
        { "date": "2026-12-02", "intensite": 2 },
        { "date": "2026-12-08", "intensite": 4 }
      ]
    }
  ]
}
```

### GET /statistiques/tableau-de-bord/

L'essentiel pour l'écran d'accueil, en un seul appel :

```json
{
  "periode": "3M",
  "prediction": { "predictionPossible": true, "type": "COMPLETE", "dateDebutEstimee": "2027-01-09", "…": "…" },
  "derniereMenstruation": { "id": "d4e5…", "dateDebut": "2026-12-10", "dureeRegles": 4, "finRegles": "2026-12-13", "dateFin": "2027-01-08", "…": "…" },
  "moyennes": { "dureeCycle": 30.5, "dureeRegles": 4.5 },
  "derniersSymptomes": [ { "id": "…", "symptome": { "id": "…", "nom": "…" }, "dateObservation": "2026-12-07", "intensite": 3, "dateCreation": "…" } ],
  "dernieresHumeurs": []
}
```

- `prediction` : la même forme que [`/predictions/courante/`](#get-predictionscourante) (y compris « aucune prédiction »).
- `derniereMenstruation` : `null` s'il n'y en a pas.
- `moyennes` : celles de `/statistiques/cycles/` pour la même période, `null` sans cycle réel.
- `derniersSymptomes` et `dernieresHumeurs` : les **5 dernières saisies**, de la plus récente à la plus ancienne, indépendamment de la période.

---

## Assistant

| Méthode | Route | Accès | Rôle |
| --- | --- | --- | --- |
| GET, POST | `/conversations/` | Connectée | Lister, démarrer une conversation |
| GET, PATCH, PUT, DELETE | `/conversations/{id}/` | Connectée | Lire, renommer, supprimer (avec ses messages) |
| GET, POST | `/messages/` | Connectée | Lister, écrire un message |
| GET, PATCH, PUT, DELETE | `/messages/{id}/` | Connectée | Lire, modifier, supprimer |

- Conversation : `id`, `titre`, `dateCreation`. Recherche `?search=` sur le titre.
- Message : `id`, `conversation` (UUID d'une de **vos** conversations), `contenu`, `auteur`, `dateEnvoi`. Filtre `?conversation=`.
- `auteur` est **toujours `UTILISATEUR`** pour un message envoyé par l'API (champ en lecture seule). La réponse de l'IA n'est pas encore générée.

---

## Contenus éducatifs

Publiés par les super admins ; lisibles par toute utilisatrice connectée.

| Méthode | Route | Accès | Rôle |
| --- | --- | --- | --- |
| GET | `/categories/` | Connectée (lecture) | Lister les catégories |
| POST | `/categories/` | Super admin | Créer une catégorie |
| PATCH | `/categories/{id}/` | Super admin | Renommer une catégorie |
| DELETE | `/categories/{id}/` | Super admin | Supprimer une catégorie **vide** (**204**) |
| GET | `/contenus/` | Connectée (lecture) | Lister ou rechercher des contenus |
| GET | `/contenus/{id}/` | Connectée (lecture) | Lire un contenu complet |
| POST | `/contenus/` | Super admin | Publier un contenu (**201**) |
| PATCH | `/contenus/{id}/` | Super admin | Modifier un contenu |
| DELETE | `/contenus/{id}/` | Super admin | Supprimer un contenu (**204**) |

`PUT` n'est pas prévu (405). Les catégories n'ont pas de `GET` sur le détail.

**Catégorie** : `id`, `nom` (unique). Une catégorie qui contient des contenus **ne peut pas être supprimée** : 409 `CATEGORIE_NON_VIDE`, avec `details.nombreContenus`.

### Champs d'un contenu

| Champ | Type | Envoyé | Description |
| --- | --- | --- | --- |
| `id` | UUID | Non | Identifiant |
| `titre` | String | **Oui** | Titre affiché (200 caractères max) |
| `sousTitre` | String | Non | Sous-titre |
| `contenu` | String | **Oui** | Texte complet ; **absent de la liste**, présent dans le détail |
| `motsCles` | String | Non | Mots-clés séparés par des virgules, utilisés par la recherche |
| `auteur` | String | **Oui** | Saisi par le super admin à la publication |
| `categorie` | UUID | **Oui** | À l'envoi un identifiant ; **renvoyée sous la forme `{ id, nom }`** |
| `datePublication` | Date | Non | Remplie automatiquement à la publication (ignorée si envoyée) |
| `dateModification` | Date | Non | Mise à jour à chaque modification ; absente de la liste |

### GET /contenus/

Liste paginée, **du plus récent au plus ancien**, **sans le texte complet** pour rester légère.

| Paramètre | Rôle |
| --- | --- |
| `categorie` | Identifiant de catégorie : ne garder que ses contenus |
| `recherche` | Mot-clé tapé dans la barre de recherche |

```json
{
  "count": 1,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": "e7f8…",
      "titre": "Comprendre son cycle menstruel",
      "sousTitre": "Les quatre grandes étapes",
      "motsCles": "cycle, règles, ovulation",
      "auteur": "Équipe 404 Digital Agency",
      "categorie": { "id": "a1b2…", "nom": "Cycle menstruel" },
      "datePublication": "2026-12-01"
    }
  ]
}
```

#### Recherche (`?recherche=`)

- porte sur le **titre, le sous-titre, le contenu et les mots-clés** ;
- **insensible à la casse et aux accents** : `regles`, `RÈGLES` et `règles` donnent le même résultat ;
- **plusieurs mots** : chacun doit apparaître quelque part dans le contenu (`?recherche=cycle ovulation`) ;
- se combine avec `categorie` et la pagination ;
- une recherche vide renvoie tous les contenus ;
- rien ne correspond : **200** avec `count: 0` et `results: []` (l'application affiche « Aucun résultat »).

> La comparaison se fait côté serveur, en Python, pour fonctionner pareil sur SQLite et PostgreSQL : c'est adapté à quelques centaines d'articles. Au-delà, passer à la recherche plein texte de PostgreSQL (voir `apps/education/services.py`).

### GET /contenus/{id}/

Les mêmes champs que la liste, plus `contenu` et `dateModification`. `POST` et `PATCH` renvoient aussi cette forme complète.

### Exemple : POST /contenus/ (super admin)

```json
{
  "titre": "Les phases du cycle",
  "sousTitre": "De la menstruation à la phase lutéale",
  "contenu": "Texte complet de l'article.",
  "motsCles": "cycle, phases",
  "auteur": "Équipe 404 Digital Agency",
  "categorie": "a1b2…"
}
```

**Erreurs** : 400 `VALIDATION_ERROR` (champ obligatoire manquant, catégorie inconnue) · 403 `ACCES_REFUSE` (non super admin).

---

## Écarts connus avec la spécification

La [spécification](specification-api.md) décrit l'API cible. Les modules des versions 1 et 2 (comptes, menstruations, flux, prédictions, calendrier, catalogues, symptômes, humeurs, contenus éducatifs, suivi SOPK, statistiques) suivent ses routes. Il reste :

| Sujet | Spécification | Implémentation actuelle |
| --- | --- | --- |
| Messages | `POST /conversations/{id}/messages/` avec réponse de l'IA | `/messages/` ; pas de réponse de l'IA |

Précisions sur la façon dont la spécification a été interprétée :

| Sujet | Choix retenu |
| --- | --- |
| Exemple de `GET /calendrier/?mois=2027-01` | L'exemple de la spécification place des règles de décembre dans le mois de janvier. L'API ne renvoie que les règles qui **touchent le mois demandé** |
| « Cycle complet » des statistiques | La spécification parle d'« une menstruation avec une `dateFin` ». Or la `dateFin` de la plus récente n'est qu'une estimation : seules comptent les menstruations **suivies d'une autre**. Un exemple de la spécification montre un cycle en cours dans la liste ; il n'y figure pas ici |
| Prédiction dans la réponse de `POST`/`PATCH /menstruations/` | Retenue, comme proposé dans les points à valider |
| Observations SOPK du même jour | Mises à jour (200), comme les symptômes et les humeurs (décision de conception 14) |
