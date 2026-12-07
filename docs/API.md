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
9. [Symptômes et humeurs](#symptômes-et-humeurs)
10. [Suivi SOPK](#suivi-sopk)
11. [Assistant](#assistant)
12. [Contenus éducatifs](#contenus-éducatifs)
13. [Écarts connus avec la spécification](#écarts-connus-avec-la-spécification)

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
| `ELEMENT_CATALOGUE_INACTIF` | 400 | Symptôme, humeur ou manifestation désactivé *(prévu, pas encore appliqué)* |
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
| `CATEGORIE_NON_VIDE` | 409 | Suppression d'une catégorie qui contient des contenus *(prévu, pas encore appliqué)* |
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
| GET | `/menstruations/` | Connectée | Lister (de la plus récente à la plus ancienne) |
| POST | `/menstruations/` | Connectée | Enregistrer une menstruation |
| GET | `/menstruations/{id}/` | Connectée | Détail |
| PATCH / PUT | `/menstruations/{id}/` | Connectée | Corriger début ou durée |
| DELETE | `/menstruations/{id}/` | Connectée | Supprimer la plus récente (**204**) |

Tri : `?ordering=date_debut` ou `-date_debut`.

### Champs

| Champ | Type | Envoyé | Description |
| --- | --- | --- | --- |
| `id` | UUID | Non | Identifiant |
| `dateDebut` | Date | **Oui** | Premier jour des règles ; pas dans le futur |
| `dureeRegles` | Integer | **Oui** | Jours de saignement, de 1 à 15 |
| `finRegles` | Date | Non, calculée | `dateDebut + dureeRegles − 1` : dernier jour de saignement |
| `dateFin` | Date, nullable | Non, calculée | Veille du début de la menstruation suivante. Pour la plus récente : `dateDebut + durée du cycle − 1`, avec la durée du profil tant qu'aucun cycle réel n'existe, puis la moyenne des cycles réels ; `null` si aucune durée n'est connue |
| `dateCreation`, `dateModification` | DateTime | Non | Traçabilité |

### Règles

| Opération | Règle | Erreur |
| --- | --- | --- |
| Ajout | Après la plus récente (début postérieur à sa `finRegles`) ou avant la première. Jamais entre deux | 409 `MENSTRUATION_AJOUT_INTERDIT` |
| Ajout | Pas de doublon de date de début | 409 `MENSTRUATION_EN_DOUBLE` |
| Ajout avant la première | Les jours de règles ne doivent pas atteindre la première menstruation | 409 `MENSTRUATION_CHEVAUCHEMENT` |
| Modification | Les jours de règles ne chevauchent aucune menstruation voisine | 409 `MENSTRUATION_HORS_INTERVALLE` |
| Modification | Réduire la durée est refusé si des flux sortiraient de la période (dates listées dans `details.fluxHorsPeriode`) | 409 `DUREE_INCOMPATIBLE_FLUX` |
| Suppression | Seule la plus récente | 409 `MENSTRUATION_NON_DERNIERE` |

Chaque ajout, modification ou suppression **recalcule** les `dateFin` concernées et la prédiction.

### Exemple : POST /menstruations/

```json
{ "dateDebut": "2026-12-10", "dureeRegles": 4 }
```

**201 Created** — la menstruation créée (la `dateFin` de la précédente est mise à jour côté serveur ; relire la liste ou la prédiction pour la voir) :

```json
{
  "id": "d4e5…", "dateDebut": "2026-12-10", "dureeRegles": 4,
  "finRegles": "2026-12-13", "dateFin": "2027-01-08",
  "dateCreation": "2026-12-10T08:00:00Z", "dateModification": "2026-12-10T08:00:00Z"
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

L'abondance des règles pour un jour de saignement, rattachée à une menstruation.

| Méthode | Route | Accès | Rôle |
| --- | --- | --- | --- |
| GET | `/flux/` | Connectée | Lister ses flux |
| POST | `/flux/` | Connectée | Enregistrer l'abondance d'un jour |
| GET / PATCH / PUT / DELETE | `/flux/{id}/` | Connectée | Lire, corriger, supprimer |

Filtres : `?menstruation=<uuid>`, `?abondance=MODEREE`. Tri : `?ordering=date_observation`.

| Champ | Type | Envoyé | Description |
| --- | --- | --- | --- |
| `id` | UUID | Non | Identifiant |
| `menstruation` | UUID | Oui | Une de **vos** menstruations (sinon 400, comme un identifiant inexistant) |
| `dateObservation` | Date | Oui | Entre `dateDebut` et `finRegles` de la menstruation |
| `abondance` | String | Oui | `PEU_ABONDANTE`, `MODEREE` ou `TRES_ABONDANTE` |
| `dateCreation` | DateTime | Non | Moment de la saisie |

```json
{ "menstruation": "d4e5…", "dateObservation": "2026-12-11", "abondance": "TRES_ABONDANTE" }
```

**Erreurs** : 400 `FLUX_HORS_PERIODE` · 409 `FLUX_EN_DOUBLE` (un seul flux par jour et par menstruation).

---

## Prédictions

Calculées **par le serveur** à partir des menstruations ; l'application ne les envoie jamais (lecture seule : `POST` répond 405).

| Méthode | Route | Accès | Rôle |
| --- | --- | --- | --- |
| GET | `/predictions/actuelle/` | Connectée | La prédiction à afficher (la plus récente) |
| GET | `/predictions/` | Connectée | Historique : une ligne seulement quand le résultat change |
| GET | `/predictions/{id}/` | Connectée | Détail d'une ligne de l'historique |

### Les trois situations

| Situation | Prédiction |
| --- | --- |
| Aucune menstruation | Aucune : `/predictions/actuelle/` répond **404** |
| Une menstruation, sans durée de cycle connue (profil vide) | **Partielle** : `dureeReglesEstimee` seulement |
| Au moins un cycle (réel, ou durée du profil) | **Complète** : les quatre champs d'estimation |

### Formules (prédiction complète)

- `dateDebutEstimee` = début de la menstruation la plus récente + durée moyenne des cycles
- `dureeReglesEstimee` = durée moyenne des règles
- `finReglesEstimee` = `dateDebutEstimee` + `dureeReglesEstimee` − 1 jour
- `dateFinEstimee` = `dateDebutEstimee` + durée moyenne des cycles − 1 jour

Les moyennes portent sur les **cycles réels** et sont arrondies à l'entier le plus proche, la moitié vers le haut (4,5 → 5). La durée du profil ne sert qu'avant le premier cycle réel.

**Exemple** : menstruations du 10 novembre (5 jours) et du 10 décembre 2026 (4 jours) → cycle de 30 jours ; début estimé le **9 janvier 2027**, fin des règles le **13 janvier**, fin de la menstruation le **7 février**.

### GET /predictions/actuelle/

```json
{
  "id": "…", "utilisateur": "3f2a9c1e-…",
  "dateDebutEstimee": "2027-01-09", "dateFinEstimee": "2027-02-07",
  "finReglesEstimee": "2027-01-13", "dureeReglesEstimee": 5,
  "dateCalcul": "2026-12-10T09:30:00Z",
  "messageExplicatif": "Estimation basée sur la moyenne de 1 cycle.",
  "retardJours": null
}
```

- `retardJours` : nombre de jours de retard si la date estimée est dépassée sans nouvelle menstruation, sinon `null`. **L'estimation n'est jamais décalée automatiquement** : l'application affiche le retard et invite à enregistrer les règles.
- Si les cycles varient de plus de 7 jours entre le plus court et le plus long, le `messageExplicatif` le signale.
- Sans prédiction : **404** avec le corps `{"detail": "Aucune prédiction : enregistrez vos règles pour en obtenir une."}` *(ce corps n'a pas encore le format d'erreur standard)*.

---

## Symptômes et humeurs

L'utilisatrice **choisit** dans un catalogue prédéfini (gérés par les super admins) ; elle y enregistre ses observations avec une **intensité de 1 à 5** (étoiles).

### Catalogues

| Méthode | Route | Accès |
| --- | --- | --- |
| GET | `/symptomes/`, `/humeurs/` | Connectée (lecture) |
| POST | `/symptomes/`, `/humeurs/` | Super admin |
| GET / PATCH / PUT / DELETE | `/symptomes/{id}/`, `/humeurs/{id}/` | Lecture : connectée ; écriture : super admin |

Champs : `id`, `nom`, `actif` ; les symptômes ont aussi `description`. Un élément retiré se **désactive** (`actif = false`) pour conserver les anciens enregistrements. Filtre `?actif=`, recherche `?search=`.

```json
{ "id": "8a7b…", "nom": "Douleurs abdominales", "description": "Crampes dans le bas du ventre", "actif": true }
```

### Enregistrements

| Méthode | Route | Accès |
| --- | --- | --- |
| GET, POST | `/enregistrements-symptomes/`, `/enregistrements-humeurs/` | Connectée |
| GET, PATCH, PUT, DELETE | `/enregistrements-symptomes/{id}/`, `/enregistrements-humeurs/{id}/` | Connectée |

| Champ | Type | Envoyé | Description |
| --- | --- | --- | --- |
| `id` | UUID | Non | Identifiant |
| `symptome` ou `humeur` | UUID | Oui | Élément du catalogue |
| `dateObservation` | Date | Oui | Jour concerné |
| `intensite` | Integer | Oui | De 1 à 5 |
| `dateCreation` | DateTime | Non | Moment de la saisie |

Filtres : `?symptome=` (ou `?humeur=`), `?dateObservation=`. Tri : `?ordering=-date_observation` ou `intensite`.

```json
{ "symptome": "8a7b…", "dateObservation": "2026-12-11", "intensite": 4 }
```

Un enregistrement par jour et par élément : un second enregistrement du même élément le même jour répond aujourd'hui **400** `VALIDATION_ERROR` (la mise à jour automatique de l'intensité est prévue).

---

## Suivi SOPK

Le suivi est **réservé aux utilisatrices qui déclarent un diagnostic déjà posé**. Il n'est jamais créé automatiquement et l'application ne déduit jamais un SOPK de symptômes ou de cycles irréguliers.

| Méthode | Route | Accès | Rôle |
| --- | --- | --- | --- |
| POST | `/suivis-sopk/` | Connectée | Déclarer le diagnostic et activer le suivi (corps vide `{}`) |
| GET | `/suivis-sopk/` | Connectée | Consulter son suivi (liste de 0 ou 1 élément) |
| PATCH | `/suivis-sopk/{id}/` | Connectée | Mettre en pause ou réactiver (`{"actif": false}`) |
| DELETE | `/suivis-sopk/{id}/` | Connectée | Supprimer le suivi **et toutes ses observations** |
| GET | `/manifestations-sopk/` | Connectée (lecture) | Catalogue des manifestations actives |
| POST / PATCH / DELETE | `/manifestations-sopk/…` | Super admin | Gérer le catalogue |
| GET, POST | `/observations-sopk/` | Connectée, suivi actif | Lister, enregistrer |
| GET, PATCH, PUT, DELETE | `/observations-sopk/{id}/` | Connectée, suivi actif | Lire, corriger, supprimer |

**Suivi** : `id`, `dateDeclaration` (jour de création, automatique), `actif`.
**Erreurs** : 409 `SOPK_DEJA_DECLARE` · 403 `SOPK_NON_ACTIVE` sur les routes d'observation sans suivi actif.

**Observation d'une manifestation** :

| Champ | Type | Envoyé | Description |
| --- | --- | --- | --- |
| `id` | UUID | Non | Identifiant |
| `manifestation` | UUID | Oui | Élément du catalogue |
| `dateObservation` | Date | Oui | Jour concerné |
| `intensite` | Integer | Oui | De 1 à 5 |
| `zonesConcernees` | String | Non | Parties du corps touchées (« visage, dos ») |

Le suivi est rattaché automatiquement à votre suivi actif. Filtres : `?manifestation=`, `?dateObservation=`.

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

| Méthode | Route | Accès |
| --- | --- | --- |
| GET | `/categories/`, `/contenus-educatifs/` | Connectée (lecture) |
| POST | `/categories/`, `/contenus-educatifs/` | Super admin |
| GET | `/categories/{id}/`, `/contenus-educatifs/{id}/` | Connectée (lecture) |
| PATCH / PUT / DELETE | `/categories/{id}/`, `/contenus-educatifs/{id}/` | Super admin |

**Catégorie** : `id`, `nom`.

**Contenu** :

| Champ | Type | Envoyé | Description |
| --- | --- | --- | --- |
| `id` | UUID | Non | Identifiant |
| `categorie` | UUID | Oui | Catégorie du contenu |
| `titre` | String | Oui | Titre affiché |
| `sousTitre` | String | Non | Sous-titre |
| `contenu` | String | Oui | Texte complet |
| `motsCles` | String | Non | Mots-clés séparés par des virgules |
| `auteur` | String | Oui | Saisi par le super admin |
| `datePublication` | Date | Non | Jour de publication (automatique) |
| `dateModification` | Date | Non | Mise à jour automatique |

**Recherche et filtre** : `?search=ovulation` (porte sur le titre, le sous-titre, les mots-clés et le contenu) ; `?categorie=<uuid>` ; tri `?ordering=-date_publication`. Sans résultat : **200** avec `count: 0`.

---

## Écarts connus avec la spécification

La [spécification](specification-api.md) décrit l'API cible. Le code expose les mêmes ressources avec des routes plus génériques. Écarts à lever dans la prochaine étape :

| Sujet | Spécification | Implémentation actuelle |
| --- | --- | --- |
| Flux | `/menstruations/{id}/flux/` et `/flux/{id}/` | `/flux/` avec `menstruation` dans le corps |
| Prédiction courante | `GET /predictions/courante/`, **200** dans les 3 cas, avec `predictionPossible`, `type`, `enRetardDeJours` | `GET /predictions/actuelle/` ; 404 sans prédiction ; champ `retardJours`. Le bloc `prediction` de l'inscription a déjà la forme de la spécification |
| Réponse de `POST`/`PATCH /menstruations/` | `{ menstruation, menstruationPrecedente, prediction }` | La menstruation seule |
| Détail d'une menstruation | Avec la liste `flux` | Sans les flux (utiliser `/flux/?menstruation=`) |
| Catalogues | `/catalogues/symptomes/`, `/catalogues/humeurs/`, `/catalogues/manifestations-sopk/` | `/symptomes/`, `/humeurs/`, `/manifestations-sopk/` |
| Contenus | `/contenus/` avec paramètre `recherche` | `/contenus-educatifs/` avec `search` |
| Suivi SOPK | `/sopk/` et `/sopk/observations/` (sans identifiant) | `/suivis-sopk/{id}/` et `/observations-sopk/` |
| Messages | `POST /conversations/{id}/messages/` avec réponse de l'IA | `/messages/` ; pas de réponse de l'IA |
| Enregistrements du même jour | Mise à jour de l'intensité (200) | 400 `VALIDATION_ERROR` |
| Éléments de catalogue inactifs | 400 `ELEMENT_CATALOGUE_INACTIF` | Acceptés |
| Suppression d'une catégorie utilisée | 409 `CATEGORIE_NON_VIDE` | Erreur serveur |
| Calendrier, statistiques | `/calendrier/`, `/statistiques/…` | Non implémentés |
| Format d'erreur du 404 de prédiction | `{code, message, details}` | `{detail}` |
