# Spécification de l'API — Application de suivi du cycle menstruel et SOPK

Dec 2, 2026 · @Jojo Mana

## Introduction et conventions

Ce document décrit les routes de l'API REST (Django REST Framework), les champs envoyés et reçus, et les écrans de l'application qui les utilisent. Il s'appuie sur le document de conception (v2) et sur les user stories : chaque route renvoie à un module de développement.

### Conventions générales

| Sujet | Convention |
| --- | --- |
| URL de base | `/api/v1/` ; toutes les routes ci-dessous en sont relatives |
| Format | JSON en UTF-8, en entrée et en sortie |
| Noms des champs | camelCase, identiques à ceux du modèle de données (`dateDebut`, `dureeRegles`) |
| Identifiants | UUID, par exemple `3f2a9c1e-5b7d-4e8a-9c21-7d4e5f6a8b90` |
| Dates | `YYYY-MM-DD` (par exemple `2026-11-10`) ; date et heure en ISO 8601 UTC (`2026-12-02T18:09:00Z`) |
| Authentification | JWT : en-tête `Authorization: Bearer <jeton d'accès>` ; les routes publiques sont signalées « Public » |
| Méthodes | GET : lire ; POST : créer ; PATCH : modifier certains champs ; DELETE : supprimer |
| Champs en lecture seule | Reçus dans les réponses, ignorés s'ils sont envoyés (`id`, `dateFin`, `finRegles`, `dateCreation`…) |
| Valeurs vides | Un champ facultatif sans valeur est renvoyé à `null` |

### Accès

La colonne « Accès » des tableaux utilise quatre valeurs.

| Valeur | Signification |
| --- | --- |
| Public | Aucun jeton requis |
| Connectée | Jeton requis ; l'utilisatrice ne voit et ne modifie que ses propres données |
| Connectée (lecture) | Lecture pour toute utilisatrice ; l'écriture est réservée aux super admins |
| Super admin | Réservé au rôle SUPER\_ADMIN |

Une donnée appartenant à une autre utilisatrice renvoie 404, comme si elle n'existait pas.

### Pagination

Les listes sont paginées avec `?page=1&pageSize=20` (20 par défaut, 100 au maximum). La réponse a toujours la même forme :

```json
{
  "count": 42,
  "next": "/api/v1/menstruations/?page=2",
  "previous": null,
  "results": [ ]
}
```

### Format des erreurs

Toute erreur renvoie un code HTTP et un corps JSON identique, pour que l'application affiche le bon message.

```json
{
  "code": "MENSTRUATION_CHEVAUCHEMENT",
  "message": "Cette menstruation chevauche une menstruation existante.",
  "details": { "dateDebut": ["Chevauche la menstruation du 2026-11-10."] }
}
```

| HTTP | Signification | Cas typiques |
| --- | --- | --- |
| 400 | Données invalides | Champ obligatoire manquant, intensité hors 1 à 5, date dans le futur |
| 401 | Non authentifiée | Jeton absent, expiré ou invalide |
| 403 | Accès refusé | Route réservée aux super admins, suivi SOPK non activé |
| 404 | Introuvable | Identifiant inconnu ou donnée d'une autre utilisatrice |
| 409 | Conflit | Menstruation en double ou qui se chevauche, email déjà utilisé |
| 429 | Trop de requêtes | Trop de tentatives de connexion |
| 500 | Erreur serveur | Erreur inattendue |

Les codes métier (champ `code`) sont listés à la fin du document.

### Dates dans le futur

Les champs qui ne peuvent pas être dans le futur (début de menstruation, date d'observation, date de naissance) sont comparés à la date du serveur avec une tolérance d'un jour. L'application envoie la date locale de l'utilisatrice. Pourquoi : le fuseau du Cameroun (UTC+1) peut placer la date locale dans le futur pour un serveur en UTC ; la tolérance évite des refus injustifiés.

## Plan de développement et répartition entre les deux développeurs backend

Le backend est développé module par module, dans l'ordre ci-dessous : chaque module s'appuie sur les précédents. L'équipe backend compte deux développeurs, appelés **A** et **B** dans ce document. A prend le cœur du cycle (la chaîne de dépendances), B prend les modules indépendants. Chaque section de module indique son développeur responsable.

### Ordre des modules

| Ordre | Module | Tables | Routes | Dépend de | Priorité |
| --- | --- | --- | --- | --- | --- |
| 1 | Socle et comptes | Utilisateur | 7 | Rien | P1 |
| 2 | Profil | Profil | 3 | Module 1 | P1 |
| 3 | Menstruations | Menstruation | 6 | Modules 1 et 2 | P1 |
| 4 | Flux | Flux | 4 | Module 3 | P1 |
| 5 | Calculs et prédictions | CyclePrediction | 2 | Module 3 | P1 |
| 6 | Symptômes et humeurs | Symptome, Humeur, EnregistrementSymptome, EnregistrementHumeur | 16 | Module 1 | P1 |
| 7 | Contenus éducatifs | Categorie, ContenuEducatif | 9 | Module 1 | P1 |
| 8 | Suivi SOPK | SuiviSOPK, ManifestationSOPK, SuiviManifestationSOPK | 12 | Module 1 | P2 |
| 9 | Statistiques | À définir | 5 | Modules 3, 5, 6 et 8 | P2 |
| 10 | Assistant intelligent | Conversation, Message | 6 | Module 1 | P2 |

La première version utilisable regroupe les modules 1 à 7. Le suivi SOPK, les statistiques et l'assistant arrivent ensuite.

### Qui fait quoi

| Développeur | Modules | Applications Django | Routes |
| --- | --- | --- | --- |
| Les deux (début du projet) | 1. Socle et comptes | `config`, `accounts` | 7 |
| A : cœur du cycle | 2. Profil, 3. Menstruations, 4. Flux, 5. Prédictions, puis 9. Statistiques | `accounts` (profil), `menstrual_tracking`, `statistics` | 20 |
| B : modules indépendants | 6. Symptômes et humeurs, 7. Contenus éducatifs, puis 8. Suivi SOPK et 10. Assistant | `symptoms`, `education`, `pcos_tracking`, `assistant` | 43 |

**Pourquoi ce découpage**

- Les modules de A forment une chaîne de dépendances (menstruation, puis flux et prédiction) : une seule personne évite les blocages.
- Les modules de B ne dépendent que du compte utilisateur : B avance en parallèle dès que le socle existe.
- Les deux parcours touchent des applications Django différentes, donc très peu de conflits Git.
- B a plus de routes mais plus simples (CRUD sur des catalogues et des enregistrements) ; A a la logique de calcul la plus délicate.

### Phases

| Phase | Développeur A | Développeur B | Résultat attendu |
| --- | --- | --- | --- |
| 0. Socle commun (1 à 2 jours, ensemble) | Projet Django REST, JWT, modèle Utilisateur avec `role`, classes de permission (propriétaire, super admin), format des erreurs, pagination | Même travail, réparti entre les deux | Inscription simplifiée, connexion, jetons, conventions de ce document en place |
| 1. Cœur et modules indépendants | Profil, puis Menstruations, puis Flux | Contenus éducatifs, puis Symptômes et humeurs | Chaque développeur livre ses modules testés |
| 2. Prédictions et première version | Prédictions, puis finalisation de la route d'inscription | Fin des modules 6 et 7, tests croisés | Première version utilisable (modules 1 à 7) |
| 3. Modules P2 | Statistiques | Suivi SOPK | Suivi spécialisé et statistiques de base |
| 4. Assistant et stabilisation | Tests des cas particuliers, corrections | Assistant intelligent | Application complète |

### Points d'intégration à surveiller

- **Route d'inscription** : elle touche trois modules. Elle est livrée en deux temps : d'abord compte et profil (phase 0 et 1), puis création de la première menstruation et de la première prédiction une fois les modules 3 et 5 prêts (phase 2). A est responsable de la route finale.
- **Statistiques (A)** : elles lisent les enregistrements de B (symptômes, humeurs, manifestations SOPK). B doit stabiliser ces modèles avant que A commence, et exposer une fonction de lecture plutôt que de laisser A écrire des requêtes sur ses tables.
- **Permissions** : les classes de permission (propriétaire, super admin) sont écrites une seule fois dans le socle et réutilisées par tous.
- **Catalogues** : le modèle commun des catalogues (`nom`, `description`, `actif`) est défini par B pour les symptômes, les humeurs et les manifestations SOPK, avec la même logique de désactivation.

### Règles de collaboration

- **Une branche par module** (`feature/menstruations`, `feature/contenus-educatifs`…), fusionnée vers `develop` par pull request relue par l'autre développeur.
- **Migrations Django** : c'est le point sensible. Fusionner `develop` dans sa branche souvent, ne jamais modifier le modèle de l'autre sans en parler, une migration par changement de modèle.
- **Contrat d'API** : ce document en est la référence. Toute modification de route ou de champ passe par une mise à jour du document, validée par les deux développeurs et par l'équipe qui consomme l'API, avant d'écrire la vue.
- **Point de synchronisation** court chaque jour : ce qui est terminé, ce qui bloque, ce qui touche le travail de l'autre.
- **Définition de « terminé »** pour un module : routes conformes à ce document, validations et codes d'erreur métier en place, permissions testées (une utilisatrice ne voit pas les données d'une autre), tests de succès, de validation et d'accès refusé, document à jour.

### Rééquilibrage

Si B termine avant A, il prend les Statistiques ou les tests des cas particuliers du calcul : règles en cours, correction d'une ancienne date, historique insuffisant, inscription sans date de dernières règles, inscription avec ou sans durée de cycle habituelle. Si A prend du retard sur les prédictions, B peut reprendre le module Flux, qui ne dépend que du modèle Menstruation.

## Module 1 — Authentification

Développeurs : A et B ensemble. User stories : M1-01 à M1-08. Table concernée : Utilisateur.

| Méthode | Route | Accès | Rôle de la route |
| --- | --- | --- | --- |
| POST | `/auth/inscription/` | Public | Créer le compte, le profil et, si les informations sont fournies, la première menstruation |
| POST | `/auth/connexion/` | Public | Se connecter et obtenir les jetons |
| POST | `/auth/rafraichir/` | Public | Obtenir un nouveau jeton d'accès avec le jeton de rafraîchissement |
| POST | `/auth/deconnexion/` | Connectée | Invalider le jeton de rafraîchissement |
| POST | `/auth/mot-de-passe/oublie/` | Public | Demander un email de réinitialisation |
| POST | `/auth/mot-de-passe/reinitialiser/` | Public | Choisir un nouveau mot de passe avec le code reçu |
| POST | `/auth/mot-de-passe/changer/` | Connectée | Changer son mot de passe |

### POST /auth/inscription/

Crée en une seule transaction le compte, le profil, puis, si `dateDebutDernieresMenstruations` est fournie, la première menstruation et la première prédiction. Tous les champs, sauf `email` et `motDePasse`, sont facultatifs.

| Champ envoyé | Type | Obligatoire | Règle |
| --- | --- | --- | --- |
| email | String | Oui | Unique, format email valide |
| motDePasse | String | Oui | 8 caractères minimum ; stocké haché, jamais renvoyé |
| nom, prenom | String | Non | Identité réelle |
| pseudonyme | String | Non | Nom affiché dans les espaces partagés |
| dateNaissance | Date | Non | Ne peut pas être dans le futur |
| langue | String | Non | Par exemple `fr` ou `en` ; `fr` par défaut |
| dureeCycleHabituelle | Integer | Non | Jours ; entre 15 et 90 (à valider) |
| dureeReglesHabituelle | Integer | Non | Jours ; entre 1 et 15 (à valider) ; obligatoire si dateDebutDernieresMenstruations est renseignée, sinon 400 VALIDATION\_ERROR (une menstruation ne peut pas exister sans durée) |
| dateDebutDernieresMenstruations | Date | Non | Ne peut pas être dans le futur ; déclenche la création de la première menstruation ; non modifiable ensuite |

Réponse 201. Les blocs `menstruation` et `prediction` valent `null` quand les informations de cycle n'ont pas été fournies.

```json
{
  "utilisateur": { "id": "3f2a9c1e-5b7d-4e8a-9c21-7d4e5f6a8b90", "email": "awa@exemple.com", "role": "UTILISATEUR", "dateInscription": "2026-12-02T18:09:00Z" },
  "profil": { "nom": "Ngono", "prenom": "Awa", "langue": "fr", "dureeCycleHabituelle": 30, "dureeReglesHabituelle": 5, "dateDebutDernieresMenstruations": "2026-11-10" },
  "menstruation": { "id": "b1c2…", "dateDebut": "2026-11-10", "dureeRegles": 5, "finRegles": "2026-11-14", "dateFin": "2026-12-09" },
  "prediction": { "predictionPossible": true, "type": "COMPLETE", "dateDebutEstimee": "2026-12-10" },
  "jetons": { "acces": "eyJ…", "rafraichissement": "eyJ…" }
}
```

Erreurs : 400 `VALIDATION_ERROR` ; 409 `EMAIL_DEJA_UTILISE`.

### POST /auth/connexion/

Envoie `email` et `motDePasse`. Réponse 200 : `jetons` (acces, rafraichissement) et `utilisateur` (id, email, role). Le jeton d'accès est valable 30 minutes et celui de rafraîchissement 7 jours (à valider).

Erreurs : 401 `IDENTIFIANTS_INVALIDES` (sans préciser si c'est l'email ou le mot de passe) ; 403 `COMPTE_INACTIF` ; 429 après trop d'échecs.

### Autres routes

- **`/auth/rafraichir/`** : envoie `rafraichissement`, reçoit un nouveau `acces`. 401 `TOKEN_INVALIDE` si le jeton est expiré ou révoqué.
- **`/auth/deconnexion/`** : envoie `rafraichissement`. Réponse 204 sans corps.
- **`/auth/mot-de-passe/oublie/`** : envoie `email`. Réponse 200 identique que l'email existe ou non, pour ne pas révéler les comptes.
- **`/auth/mot-de-passe/reinitialiser/`** : envoie `code` et `nouveauMotDePasse`. Le code est à usage unique et expire (à valider : 1 heure). 400 `CODE_INVALIDE` sinon.
- **`/auth/mot-de-passe/changer/`** : envoie `ancienMotDePasse` et `nouveauMotDePasse`. 400 `MOT_DE_PASSE_INCORRECT` si l'ancien est faux.

## Module 2 — Profil et compte

Développeur : A. User stories : M2-01 à M2-08. Table concernée : Profil.

| Méthode | Route | Accès | Rôle de la route |
| --- | --- | --- | --- |
| GET | `/profil/` | Connectée | Consulter son profil |
| PATCH | `/profil/` | Connectée | Modifier un ou plusieurs champs du profil |
| DELETE | `/compte/` | Connectée | Supprimer son compte et toutes ses données |

Il n'y a pas d'identifiant dans l'URL : la route agit toujours sur le profil de l'utilisatrice connectée.

### Champs du profil

| Champ | Type | Modifiable | Description |
| --- | --- | --- | --- |
| id | UUID | Non | Identifiant du profil |
| email | String | Non | Rappel de l'email du compte (lecture seule) |
| nom, prenom | String | Oui | Identité réelle, non affichée dans les espaces partagés |
| pseudonyme | String | Oui | Nom affiché là où l'anonymat compte |
| dateNaissance | Date | Oui | Ne peut pas être dans le futur |
| langue | String | Oui | Langue de l'interface |
| dureeCycleHabituelle | Integer, nullable | Oui | Durée habituelle du cycle en jours |
| dureeReglesHabituelle | Integer, nullable | Oui | Durée habituelle des règles en jours ; obligatoire à l'inscription si la date des dernières règles est renseignée |
| dateDebutDernieresMenstruations | Date, nullable | Non | Début des dernières règles déclarées à l'inscription. Non modifiable ensuite (400 VALIDATION\_ERROR si elle est envoyée) : la première menstruation, que l'on peut corriger, prend le relais |
| dateModification | DateTime | Non | Dernière modification |

Modifier la durée de cycle habituelle recalcule la dateFin de la menstruation la plus récente (si elle n'a pas de suivante) et les prédictions ; les autres menstruations ne changent pas. La date de départ n'est plus modifiable après l'inscription, car elle ferait doublon avec la première menstruation, qui se corrige à sa place.

### Exemple : PATCH /profil/

```json
{ "pseudonyme": "Awa_K", "dureeReglesHabituelle": 4 }
```

Réponse 200 : le profil complet mis à jour, avec une nouvelle `dateModification`.

### DELETE /compte/

Envoie `motDePasse` pour confirmer. La suppression est définitive : compte, profil, menstruations, flux, enregistrements, suivi SOPK et conversations. Réponse 204 sans corps. Erreur 400 `MOT_DE_PASSE_INCORRECT` si la confirmation échoue.

## Module 3 — Menstruations et calendrier

Développeur : A. User stories : M3-01 à M3-08. Table concernée : Menstruation. Une menstruation correspond à un cycle : elle commence au premier jour des règles et se termine la veille des règles suivantes.

| Méthode | Route | Accès | Rôle de la route |
| --- | --- | --- | --- |
| GET | `/menstruations/` | Connectée | Lister l'historique, de la plus récente à la plus ancienne |
| POST | `/menstruations/` | Connectée | Enregistrer une nouvelle menstruation (après la plus récente, ou avant la première) |
| GET | `/menstruations/{id}/` | Connectée | Détail d'une menstruation avec son flux journalier |
| PATCH | `/menstruations/{id}/` | Connectée | Corriger la date de début ou la durée, dans l'intervalle de temps autorisé |
| DELETE | `/menstruations/{id}/` | Connectée | Supprimer la menstruation la plus récente (refusé sinon) |
| GET | `/calendrier/` | Connectée | Menstruations réelles et dates estimées d'un mois (version ultérieure) |

### Champs d'une menstruation

| Champ | Type | Envoyé | Description |
| --- | --- | --- | --- |
| id | UUID | Non | Identifiant |
| dateDebut | Date | Oui, obligatoire | Premier jour des règles ; pas dans le futur |
| dureeRegles | Integer | Oui, obligatoire | Nombre de jours de saignement ; entre 1 et 15 (à valider) |
| finRegles | Date | Non, calculée | `dateDebut + dureeRegles − 1` : dernier jour de saignement |
| dateFin | Date, nullable | Non, calculée | Veille du début de la menstruation suivante ; `null` pour la menstruation la plus récente si aucune durée n'est connue (voir règle ci-dessous) |
| dateCreation, dateModification | DateTime | Non | Traçabilité |

Règle de `dateFin` : elle est renseignée automatiquement quand la menstruation suivante est enregistrée. Pour la menstruation la plus récente (sans suivante), elle est calculée (dateDebut + durée du cycle − 1) : avec la durée de cycle habituelle du profil tant qu'aucun cycle réel n'existe, puis avec la moyenne des cycles réels. Elle est donc toujours la veille du début estimé de la prochaine menstruation. Elle est remplacée par la valeur réelle à l'arrivée de la suivante. Pourquoi : une seule source de vérité, sans trou ni chevauchement entre deux cycles.

### POST /menstruations/

```json
{ "dateDebut": "2026-12-10", "dureeRegles": 4 }
```

Réponse 201 : la menstruation créée, la menstruation précédente dont la `dateFin` vient d'être renseignée, et la nouvelle prédiction.

```json
{
  "menstruation": { "id": "d4e5…", "dateDebut": "2026-12-10", "dureeRegles": 4, "finRegles": "2026-12-13", "dateFin": null },
  "menstruationPrecedente": { "id": "b1c2…", "dateDebut": "2026-11-10", "dateFin": "2026-12-09" },
  "prediction": { "predictionPossible": true, "type": "COMPLETE", "dateDebutEstimee": "2027-01-09" }
}
```

Erreurs : 400 `VALIDATION_ERROR` ; 409 `MENSTRUATION_EN_DOUBLE` (même date de début) ; 409 `MENSTRUATION_CHEVAUCHEMENT` ; 409 `MENSTRUATION_AJOUT_INTERDIT` (ajout entre deux menstruations existantes, ou début qui ne suit pas la fin des règles de la plus récente). Pourquoi cette dernière règle : ajouter au milieu de l'historique couperait un cycle existant en deux et fausserait les moyennes ; on ajoute donc après la plus récente, ou avant la première pour rattraper l'historique passé.

### GET /menstruations/

Liste paginée. Filtres facultatifs : `dateDebutMin` et `dateDebutMax` (dates). Chaque élément contient les champs du tableau ci-dessus, sans le flux.

### GET /menstruations/{id}/

Renvoie les mêmes champs plus la liste `flux` : les lignes de flux triées par date, chacune avec `id`, `dateObservation` et `abondance`.

### PATCH /menstruations/{id}/

Envoie `dateDebut` et/ou `dureeRegles`. Le serveur recalcule `finRegles`, la `dateFin` de la menstruation précédente et les prédictions, puis renvoie la même forme que le POST. Les jours de règles ne doivent chevaucher ceux d'aucune menstruation voisine : la nouvelle dateDebut doit venir après la finRegles de la précédente, et la nouvelle finRegles avant la dateDebut de la suivante (si elles existent), sinon 409 MENSTRUATION\_HORS\_INTERVALLE. Pourquoi : la dateFin de chaque menstruation est la veille du début de la suivante ; une modification qui fait se chevaucher deux périodes de règles produirait des cycles faux. Si une durée plus courte laisserait des flux hors de la nouvelle période, la modification est refusée (409 DUREE\_INCOMPATIBLE\_FLUX) pour ne pas laisser de données incohérentes ; l'utilisatrice supprime d'abord ces flux, dont les dates sont listées dans `fluxHorsPeriode`.

### DELETE /menstruations/{id}/

Supprime la menstruation et ses flux, recalcule la `dateFin` de la menstruation précédente, qui devient la plus récente, avec la moyenne des cycles réels ou, à défaut, la durée de cycle habituelle (ou la vide si aucune durée n'est connue), puis les prédictions. Seule la menstruation la plus récente peut être supprimée, sinon 409 MENSTRUATION\_NON\_DERNIERE. Pourquoi : supprimer une menstruation au milieu relierait deux menstruations éloignées et fabriquerait un cycle très long, qui déformerait les moyennes. Réponse 204 sans corps.

### GET /calendrier/?mois=2027-01

Pour l'écran Calendrier. La réponse distingue clairement le réel de l'estimé.

```json
{
  "mois": "2027-01",
  "reglesReelles": [ { "menstruationId": "d4e5…", "debut": "2026-12-10", "fin": "2026-12-13" } ],
  "reglesEstimees": { "debut": "2027-01-09", "fin": "2027-01-13" }
}
```

`reglesEstimees` vaut `null` quand la prédiction est partielle ou absente.

## Module 4 — Flux journalier

Développeur : A. User stories : M4-01 à M4-05. Table concernée : Flux. Un flux est l'abondance des règles pour un jour de saignement ; il est toujours rattaché à une menstruation.

| Méthode | Route | Accès | Rôle de la route |
| --- | --- | --- | --- |
| GET | `/menstruations/{id}/flux/` | Connectée | Lister le flux de la menstruation, trié par date |
| POST | `/menstruations/{id}/flux/` | Connectée | Enregistrer l'abondance d'un jour |
| PATCH | `/flux/{id}/` | Connectée | Corriger l'abondance ou la date |
| DELETE | `/flux/{id}/` | Connectée | Supprimer le flux d'un jour |

### Champs d'un flux

| Champ | Type | Envoyé | Description |
| --- | --- | --- | --- |
| id | UUID | Non | Identifiant |
| dateObservation | Date | Oui | Doit être comprise entre `dateDebut` et `finRegles` de la menstruation |
| abondance | String | Oui | `PEU_ABONDANTE`, `MODEREE` ou `TRES_ABONDANTE` (valeurs à valider) |
| dateCreation | DateTime | Non | Moment de la saisie |

### Exemple : POST /menstruations/d4e5…/flux/

```json
{ "dateObservation": "2026-12-11", "abondance": "TRES_ABONDANTE" }
```

Réponse 201 : le flux créé.

Erreurs : 400 `FLUX_HORS_PERIODE` (date avant le début ou après la fin des règles) ; 409 `FLUX_EN_DOUBLE` (un seul flux par jour et par menstruation).

## Module 5 — Prédictions

Développeur : A. User stories : M5-01 à M5-08. Table concernée : CyclePrediction. Les prédictions sont toujours calculées par le serveur ; l'application ne les envoie jamais. Elles sont recalculées à chaque ajout, modification ou suppression de menstruation.

| Méthode | Route | Accès | Rôle de la route |
| --- | --- | --- | --- |
| GET | `/predictions/courante/` | Connectée | Prédiction la plus récente, ou son absence |
| GET | `/predictions/` | Connectée | Historique des prédictions, une ligne seulement quand le résultat change (version ultérieure) |

### Champs d'une prédiction

| Champ | Type | Description |
| --- | --- | --- |
| predictionPossible | Boolean | `false` s'il n'existe aucune menstruation |
| type | String | `COMPLETE` (début estimé disponible) ou `PARTIELLE` ; champ déduit, non stocké |
| dateDebutEstimee | Date, nullable | Début estimé de la prochaine menstruation |
| dateFinEstimee | Date, nullable | Fin estimée de la prochaine menstruation (veille du début estimé de la suivante) |
| finReglesEstimee | Date, nullable | Dernier jour de saignement estimé |
| dureeReglesEstimee | Integer, nullable | Durée estimée des règles |
| dateCalcul | DateTime | Moment du calcul |
| messageExplicatif | String | Phrase affichée à l'utilisatrice pour expliquer l'estimation |
| enRetardDeJours | Integer, nullable | Nombre de jours de retard quand la date de début estimée est dépassée sans nouvelle menstruation ; calculé, non stocké. L'estimation n'est pas décalée automatiquement. |

### Trois réponses possibles de GET /predictions/courante/

**Prédiction complète** : au moins une menstruation a une `dateFin`.

```json
{
  "predictionPossible": true,
  "type": "COMPLETE",
  "dateDebutEstimee": "2027-01-09",
  "dateFinEstimee": "2027-02-07",
  "finReglesEstimee": "2027-01-13",
  "dureeReglesEstimee": 5,
  "dateCalcul": "2026-12-10T09:30:00Z",
  "messageExplicatif": "Estimation basée sur la moyenne de 1 cycle. Elle sera affinée au fil de vos menstruations."
}
```

**Prédiction partielle** : une seule menstruation, sans `dateFin`. Seule la durée estimée des règles est renseignée.

```json
{
  "predictionPossible": true,
  "type": "PARTIELLE",
  "dateDebutEstimee": null,
  "dateFinEstimee": null,
  "finReglesEstimee": null,
  "dureeReglesEstimee": 5,
  "dateCalcul": "2026-12-02T18:10:00Z",
  "messageExplicatif": "Enregistrez vos prochaines règles pour obtenir une estimation complète."
}
```

**Aucune prédiction** : aucune menstruation enregistrée.

```json
{
  "predictionPossible": false,
  "message": "Indiquez la date de début de vos dernières règles pour obtenir une première estimation."
}
```

La réponse reste un 200 dans les trois cas : l'absence de prédiction n'est pas une erreur. Si la date de début estimée est dépassée, l'estimation reste la même et le champ enRetardDeJours indique le retard ; l'application invite alors à enregistrer les règles. Une nouvelle prédiction n'est enregistrée que si le résultat du calcul change. Les moyennes sont arrondies à l'entier le plus proche, la moitié vers le haut (4,5 devient 5). Pourquoi : décaler automatiquement masquerait un retard qui peut être important.

## Module 6 — Catalogues, symptômes et humeurs

Développeur : B. User stories : M6-01 à M6-08. Tables concernées : Symptome, Humeur (catalogues), EnregistrementSymptome, EnregistrementHumeur. L'utilisatrice choisit dans un catalogue, elle n'en crée pas. L'intensité est un entier de 1 à 5, affiché sous forme d'étoiles.

### Catalogues

| Méthode | Route | Accès | Rôle de la route |
| --- | --- | --- | --- |
| GET | `/catalogues/symptomes/` | Connectée (lecture) | Lister les symptômes actifs |
| POST | `/catalogues/symptomes/` | Super admin | Ajouter un symptôme |
| PATCH | `/catalogues/symptomes/{id}/` | Super admin | Modifier ou désactiver un symptôme |
| GET | `/catalogues/humeurs/` | Connectée (lecture) | Lister les humeurs actives |
| POST | `/catalogues/humeurs/` | Super admin | Ajouter une humeur |
| PATCH | `/catalogues/humeurs/{id}/` | Super admin | Modifier ou désactiver une humeur |

Le catalogue des manifestations SOPK suit le même modèle sous `/catalogues/manifestations-sopk/` (voir module 8).

Champs d'un élément de catalogue : `id` (UUID), `nom` (String), `description` (String, symptômes et manifestations seulement), `actif` (Boolean). Il n'y a pas de DELETE : un élément retiré passe à `actif = false` pour conserver les anciens enregistrements. Un utilisateur non super admin ne reçoit que les éléments actifs.

```json
{ "id": "8a7b…", "nom": "Douleurs abdominales", "description": "Crampes dans le bas du ventre", "actif": true }
```

### Enregistrements de symptômes et d'humeurs

| Méthode | Route | Accès | Rôle de la route |
| --- | --- | --- | --- |
| GET | `/enregistrements-symptomes/` | Connectée | Lister ses symptômes enregistrés |
| POST | `/enregistrements-symptomes/` | Connectée | Enregistrer un symptôme |
| GET, PATCH, DELETE | `/enregistrements-symptomes/{id}/` | Connectée | Lire, corriger ou supprimer un enregistrement |
| GET | `/enregistrements-humeurs/` | Connectée | Lister ses humeurs enregistrées |
| POST | `/enregistrements-humeurs/` | Connectée | Enregistrer une humeur |
| GET, PATCH, DELETE | `/enregistrements-humeurs/{id}/` | Connectée | Lire, corriger ou supprimer un enregistrement |

Les deux familles de routes ont les mêmes champs ; seul le nom du champ catalogue change (`symptome` ou `humeur`).

| Champ | Type | Envoyé | Description |
| --- | --- | --- | --- |
| id | UUID | Non | Identifiant |
| symptome ou humeur | UUID | Oui | Identifiant de l'élément du catalogue (doit être actif) |
| dateObservation | Date | Oui | Jour concerné ; pas dans le futur |
| intensite | Integer | Oui | De 1 à 5 étoiles |
| dateCreation | DateTime | Non | Moment de la saisie |

Plusieurs enregistrements le même jour sont autorisés avec des éléments différents, mais un seul par jour et par élément : renvoyer le même élément le même jour met à jour l'intensité et répond 200 au lieu de 201. Pourquoi : éviter les doublons et des statistiques faussées. Filtres de la liste : `dateMin`, `dateMax`, `symptome` ou `humeur`.

### Exemple : POST /enregistrements-symptomes/

```json
{ "symptome": "8a7b…", "dateObservation": "2026-12-11", "intensite": 4 }
```

Réponse 201 : l'enregistrement, avec le symptôme détaillé pour l'affichage.

```json
{ "id": "c9d8…", "symptome": { "id": "8a7b…", "nom": "Douleurs abdominales" }, "dateObservation": "2026-12-11", "intensite": 4, "dateCreation": "2026-12-11T20:15:00Z" }
```

Erreurs : 400 `VALIDATION_ERROR` (intensité hors 1 à 5, date future) ; 400 `ELEMENT_CATALOGUE_INACTIF`.

## Module 7 — Contenus éducatifs et recherche

Développeur : B. User stories : M7-01 à M7-07. Tables concernées : Categorie, ContenuEducatif. Les contenus sont publiés par les super admins.

| Méthode | Route | Accès | Rôle de la route |
| --- | --- | --- | --- |
| GET | `/categories/` | Connectée (lecture) | Lister les catégories |
| POST | `/categories/` | Super admin | Créer une catégorie |
| PATCH, DELETE | `/categories/{id}/` | Super admin | Modifier ou supprimer une catégorie |
| GET | `/contenus/` | Connectée (lecture) | Lister ou rechercher des contenus |
| GET | `/contenus/{id}/` | Connectée (lecture) | Lire un contenu complet |
| POST | `/contenus/` | Super admin | Publier un contenu |
| PATCH, DELETE | `/contenus/{id}/` | Super admin | Modifier ou supprimer un contenu |

Une catégorie qui contient des contenus ne peut pas être supprimée : erreur 409 `CATEGORIE_NON_VIDE`.

### Champs d'un contenu

| Champ | Type | Envoyé | Description |
| --- | --- | --- | --- |
| id | UUID | Non | Identifiant |
| titre | String | Oui | Titre affiché |
| sousTitre | String | Non | Sous-titre |
| contenu | String | Oui | Texte complet ; absent de la liste, présent dans le détail |
| motsCles | String | Non | Mots-clés séparés par des virgules, utilisés par la recherche |
| auteur | String | Oui | Saisi par le super admin à la publication |
| categorie | UUID | Oui | Catégorie du contenu ; renvoyée sous la forme `{ id, nom }` |
| datePublication | Date | Non | Remplie automatiquement à la publication |
| dateModification | Date | Non | Mise à jour à chaque modification |

### GET /contenus/

Liste paginée, du plus récent au plus ancien. Paramètres :

| Paramètre | Rôle |
| --- | --- |
| `categorie` | Identifiant de catégorie : ne garder que ses contenus |
| `recherche` | Mot-clé tapé dans la barre de recherche ; la recherche porte sur le titre, le sous-titre, le contenu et les mots-clés |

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

Quand rien ne correspond, la réponse est un 200 avec `count` à 0 et `results` vide ; l'application affiche alors un message « Aucun résultat ».

### GET /contenus/{id}/

Mêmes champs que la liste, plus `contenu` et `dateModification`.

## Module 8 — Suivi SOPK

Développeur : B. User stories : M8-01 à M8-07. Tables concernées : SuiviSOPK, ManifestationSOPK (catalogue), SuiviManifestationSOPK. Le suivi n'est jamais créé automatiquement à partir de symptômes ou de cycles irréguliers : il exige la déclaration d'un diagnostic déjà posé.

| Méthode | Route | Accès | Rôle de la route |
| --- | --- | --- | --- |
| GET | `/sopk/` | Connectée | Consulter son suivi SOPK (404 si jamais déclaré) |
| POST | `/sopk/` | Connectée | Déclarer le diagnostic et activer le suivi |
| PATCH | `/sopk/` | Connectée | Désactiver ou réactiver le suivi |
| GET | `/catalogues/manifestations-sopk/` | Connectée (lecture) | Lister les manifestations actives |
| POST, PATCH | `/catalogues/manifestations-sopk/` et `/{id}/` | Super admin | Gérer le catalogue (désactivation par `actif = false`) |
| GET | `/sopk/observations/` | Connectée, suivi actif | Lister ses observations |
| POST | `/sopk/observations/` | Connectée, suivi actif | Enregistrer une observation |
| GET, PATCH, DELETE | `/sopk/observations/{id}/` | Connectée, suivi actif | Lire, corriger ou supprimer une observation |
| DELETE | /sopk/ | Connectée | Supprimer le suivi et toutes ses observations (réponse 204) |

### Suivi SOPK

| Champ | Type | Envoyé | Description |
| --- | --- | --- | --- |
| id | UUID | Non | Identifiant |
| dateDeclaration | Date | Non | Remplie automatiquement avec le jour de la création du suivi, qui vaut déclaration d'un diagnostic déjà posé par un professionnel de santé |
| actif | Boolean | Oui au PATCH | Active ou met en pause le suivi, sans effacer l'historique |

POST /sopk/ n'envoie aucun corps : la création du suivi vaut déclaration d'un diagnostic déjà posé, et l'application affiche d'abord un écran de confirmation. Pourquoi : un champ « diagnostic déclaré » toujours vrai n'apporterait rien. DELETE /sopk/ supprime le suivi et ses observations, par exemple après une activation par erreur ; la mise en pause (`actif = false`) conserve au contraire l'historique.

### Observation d'une manifestation

| Champ | Type | Envoyé | Description |
| --- | --- | --- | --- |
| id | UUID | Non | Identifiant |
| manifestation | UUID | Oui | Élément actif du catalogue (acné, pilosité excessive, perte de cheveux…) |
| dateObservation | Date | Oui | Jour concerné ; pas dans le futur |
| intensite | Integer | Oui | De 1 à 5 étoiles |
| zonesConcernees | String | Non | Parties du corps touchées (visage, dos, cuir chevelu…) |

```json
{ "manifestation": "f3a4…", "dateObservation": "2026-12-05", "intensite": 3, "zonesConcernees": "visage, dos" }
```

Erreurs : 403 `SOPK_NON_ACTIVE` quand une route d'observation est appelée sans suivi actif ; 409 `SOPK_DEJA_DECLARE` si la déclaration existe déjà.

## Module 9 — Statistiques (version ultérieure)

Développeur : A (B en renfort si besoin). User stories : M9-01 à M9-06. Les statistiques sont calculées à la demande à partir des enregistrements existants ; aucune table n'est encore définie. Les réponses ci-dessous sont **provisoires** et seront figées avec le modèle des statistiques.

| Méthode | Route | Accès | Données retournées |
| --- | --- | --- | --- |
| GET | `/statistiques/tableau-de-bord/` | Connectée | Prochaine menstruation estimée, durées moyennes, derniers enregistrements |
| GET | `/statistiques/cycles/` | Connectée | Durée de chaque cycle et de chaque période de règles, avec les moyennes |
| GET | `/statistiques/symptomes/` | Connectée | Fréquence et intensité moyenne par symptôme |
| GET | `/statistiques/humeurs/` | Connectée | Évolution de l'intensité par humeur |
| GET | `/statistiques/sopk/` | Connectée, suivi actif | Évolution des manifestations SOPK |

Paramètre commun : `periode`, valeurs `1M`, `3M`, `6M` ou `TOUT` (défaut `3M`).

### Exemple : GET /statistiques/cycles/?periode=6M

```json
{
  "periode": "6M",
  "cycles": [
    { "menstruationId": "b1c2…", "dateDebut": "2026-11-10", "dureeCycle": 30, "dureeRegles": 5 },
    { "menstruationId": "d4e5…", "dateDebut": "2026-12-10", "dureeCycle": 29, "dureeRegles": 4 }
  ],
  "moyennes": { "dureeCycle": 29.5, "dureeRegles": 4.5 }
}
```

Il faut au moins un cycle complet (une menstruation avec une `dateFin`). Sinon `cycles` est vide, `moyennes` vaut `null` et un champ `message` explique ce qui manque.

## Module 10 — Assistant intelligent (version ultérieure)

Développeur : B. User stories : M10-01 à M10-07. Tables concernées : Conversation, Message. Une conversation appartient à une seule utilisatrice et contient plusieurs messages.

| Méthode | Route | Accès | Rôle de la route |
| --- | --- | --- | --- |
| GET | `/conversations/` | Connectée | Lister ses conversations, de la plus récente à la plus ancienne |
| POST | `/conversations/` | Connectée | Démarrer une conversation |
| GET | `/conversations/{id}/` | Connectée | Détail d'une conversation avec ses messages |
| PATCH | `/conversations/{id}/` | Connectée | Renommer une conversation |
| DELETE | `/conversations/{id}/` | Connectée | Supprimer la conversation et ses messages |
| POST | `/conversations/{id}/messages/` | Connectée | Envoyer un message et recevoir la réponse de l'IA |

### Champs

| Objet | Champ | Type | Description |
| --- | --- | --- | --- |
| Conversation | id | UUID | Identifiant |
| Conversation | titre | String | Non vide ; modifiable |
| Conversation | dateCreation | DateTime | Création |
| Message | id | UUID | Identifiant |
| Message | contenu | String | Texte du message |
| Message | auteur | String | `UTILISATEUR` ou `IA` |
| Message | dateEnvoi | DateTime | Moment de l'envoi |

### Exemple : POST /conversations/{id}/messages/

```json
{ "contenu": "Mes règles sont irrégulières, est-ce normal ?" }
```

Réponse 201 : le message de l'utilisatrice et la réponse de l'IA.

```json
{
  "messageUtilisateur": { "id": "1a2b…", "auteur": "UTILISATEUR", "contenu": "Mes règles sont irrégulières, est-ce normal ?", "dateEnvoi": "2026-12-02T20:00:00Z" },
  "messageIA": { "id": "3c4d…", "auteur": "IA", "contenu": "Les cycles varient d'une personne à l'autre… Si cela vous inquiète, parlez-en à un professionnel de santé.", "dateEnvoi": "2026-12-02T20:00:02Z" }
}
```

L'assistant ne pose jamais de diagnostic ni ne prescrit de traitement ; il oriente vers un professionnel de santé en cas de signal préoccupant. Il n'utilise que les données auxquelles l'utilisatrice a donné accès.

## Pages de l'application et données retournées

Cette section relie chaque écran de l'application aux routes qu'il appelle et aux informations que l'équipe mobile ou web peut afficher. Elle aide à vérifier qu'aucun écran ne manque d'une donnée.

### Écrans de compte

| Page | Ce que l'utilisatrice fait | Routes appelées | Informations disponibles |
| --- | --- | --- | --- |
| Inscription | Crée son compte ; peut renseigner sa date de dernières règles et ses durées habituelles | `POST /auth/inscription/` | Compte, profil, première menstruation et prédiction (ou `null`), jetons |
| Connexion | Se connecte | `POST /auth/connexion/` | Jetons, email, rôle |
| Mot de passe oublié | Demande puis saisit un code | `POST /auth/mot-de-passe/oublie/` puis `/reinitialiser/` | Confirmation uniquement |
| Profil | Consulte et modifie ses informations, supprime son compte | `GET` et `PATCH /profil/`, `DELETE /compte/` | Tous les champs du profil, y compris ceux restés vides |

### Écrans du suivi du cycle

| Page | Ce que l'utilisatrice fait | Routes appelées | Informations disponibles |
| --- | --- | --- | --- |
| Accueil | Voit l'essentiel en un coup d'œil | `GET /predictions/courante/`, `GET /menstruations/?pageSize=1`, `GET /enregistrements-humeurs/?dateMin=…` | Prochaine menstruation estimée (début, fin des règles, fin), message explicatif, dernière menstruation, dernières saisies d'humeur |
| Historique des menstruations | Parcourt ses règles passées | `GET /menstruations/` | Pour chaque ligne : début, durée, fin des règles, fin de la menstruation (ou « en cours ») |
| Détail d'une menstruation | Voit le flux jour par jour | `GET /menstruations/{id}/`, `POST /menstruations/{id}/flux/`, `PATCH` et `DELETE /flux/{id}/` | Dates calculées, liste des flux avec leur abondance |
| Ajout ou correction d'une menstruation | Saisit un début et une durée | `POST /menstruations/`, `PATCH /menstruations/{id}/` | Menstruation enregistrée, menstruation précédente mise à jour, nouvelle prédiction |
| Calendrier | Repère règles réelles et dates estimées | `GET /calendrier/?mois=` | Règles réelles du mois, règles estimées, séparées clairement |
| Saisie du jour | Choisit des symptômes et une humeur avec des étoiles | `GET /catalogues/symptomes/`, `GET /catalogues/humeurs/`, `POST /enregistrements-symptomes/`, `POST /enregistrements-humeurs/` | Catalogues actifs, enregistrement créé avec l'élément détaillé |
| Historique des symptômes et humeurs | Revoit, corrige, supprime | `GET`, `PATCH`, `DELETE /enregistrements-…/` | Liste filtrable par date, intensité en étoiles |

### Écrans de contenu et de suivi spécialisé

| Page | Ce que l'utilisatrice fait | Routes appelées | Informations disponibles |
| --- | --- | --- | --- |
| Contenus éducatifs | Parcourt par catégorie, recherche par mot-clé | `GET /categories/`, `GET /contenus/?categorie=&recherche=` | Catégories, résumés de contenus (titre, sous-titre, auteur, date), message si aucun résultat |
| Lecture d'un contenu | Lit l'article | `GET /contenus/{id}/` | Texte complet, auteur, dates de publication et de modification |
| Suivi SOPK | Déclare le diagnostic, saisit et consulte ses manifestations | `/sopk/`, `/sopk/observations/`, `GET /catalogues/manifestations-sopk/` | État du suivi, observations avec intensité en étoiles et zones |
| Statistiques | Consulte graphiques et moyennes | `GET /statistiques/…` | Durées de cycles et de règles, moyennes, fréquence des symptômes, évolution de l'humeur |
| Assistant | Discute avec le chatbot | `/conversations/…` | Liste des conversations, messages avec auteur et date |

### Écrans réservés aux super admins

| Page | Routes appelées | Rôle |
| --- | --- | --- |
| Gestion des catalogues | `POST`, `PATCH /catalogues/symptomes/`, `/humeurs/`, `/manifestations-sopk/` | Ajouter, modifier ou désactiver un élément |
| Gestion des contenus | `POST`, `PATCH`, `DELETE /contenus/` et `/categories/` | Publier et organiser les contenus éducatifs |

### Scénario complet : de l'inscription à la première prédiction

1. La visiteuse ouvre **Inscription** et saisit un email, un mot de passe, sa date de dernières règles (10 novembre 2026) et sa durée de cycle habituelle (30 jours).
2. Le serveur crée le compte, le profil et la menstruation du 10 novembre ; sa `dateFin` est calculée au 9 décembre.
3. La réponse contient déjà la prédiction : début estimé le 10 décembre 2026.
4. L'application affiche l'**Accueil** avec la prochaine date estimée, clairement présentée comme une estimation.
5. Le 10 décembre, l'utilisatrice enregistre ses nouvelles règles depuis **Ajout d'une menstruation** : la `dateFin` de la menstruation du 10 novembre est remplacée par la valeur réelle et la prédiction est recalculée.

## Codes d'erreur métier, récapitulatif et points à valider

### Codes d'erreur métier

Le champ `code` de la réponse d'erreur permet à l'application d'afficher le bon message sans analyser le texte.

| Code | HTTP | Cas |
| --- | --- | --- |
| VALIDATION\_ERROR | 400 | Champ manquant ou invalide ; le détail est dans `details` |
| IDENTIFIANTS\_INVALIDES | 401 | Email ou mot de passe incorrect |
| TOKEN\_INVALIDE | 401 | Jeton absent, expiré ou révoqué |
| COMPTE\_INACTIF | 403 | Compte désactivé |
| ACCES\_REFUSE | 403 | Route réservée aux super admins |
| SOPK\_NON\_ACTIVE | 403 | Suivi SOPK non déclaré ou en pause |
| INTROUVABLE | 404 | Identifiant inconnu ou donnée d'une autre utilisatrice |
| EMAIL\_DEJA\_UTILISE | 409 | Un compte existe déjà avec cet email |
| MENSTRUATION\_EN\_DOUBLE | 409 | Même date de début qu'une menstruation existante |
| MENSTRUATION\_CHEVAUCHEMENT | 409 | Période qui recouvre une menstruation existante |
| MENSTRUATION\_AJOUT\_INTERDIT | 409 | Ajout entre deux menstruations existantes, ou début qui ne suit pas la fin des règles de la plus récente |
| MENSTRUATION\_HORS\_INTERVALLE | 409 | Modification dont les jours de règles chevauchent ceux d'une menstruation voisine |
| MENSTRUATION\_NON\_DERNIERE | 409 | Suppression d'une menstruation qui a une menstruation suivante |
| DUREE\_INCOMPATIBLE\_FLUX | 409 | Durée réduite alors que des flux tomberaient hors de la nouvelle période |
| FLUX\_EN\_DOUBLE | 409 | Un flux existe déjà pour ce jour |
| FLUX\_HORS\_PERIODE | 400 | Date de flux hors des jours de règles de la menstruation |
| ELEMENT\_CATALOGUE\_INACTIF | 400 | Symptôme, humeur ou manifestation désactivé |
| CATEGORIE\_NON\_VIDE | 409 | Suppression d'une catégorie qui contient des contenus |
| SOPK\_DEJA\_DECLARE | 409 | Suivi SOPK déjà créé |
| CODE\_INVALIDE | 400 | Code de réinitialisation expiré ou déjà utilisé |
| MOT\_DE\_PASSE\_INCORRECT | 400 | Ancien mot de passe ou confirmation faux |
| TROP\_DE\_REQUETES | 429 | Limite de tentatives dépassée |

### Récapitulatif par module

| Module | Routes | Priorité | Développeur |
| --- | --- | --- | --- |
| 1. Authentification | 7 | P1 | A et B |
| 2. Profil et compte | 3 | P1 | A |
| 3. Menstruations et calendrier | 6 | P1 (calendrier P2) | A |
| 4. Flux journalier | 4 | P1 | A |
| 5. Prédictions | 2 | P1 (historique P2) | A |
| 6. Catalogues, symptômes et humeurs | 16 | P1 | B |
| 7. Contenus éducatifs | 9 | P1 | B |
| 8. Suivi SOPK | 12 | P2 | B |
| 9. Statistiques | 5 | P2 | A |
| 10. Assistant intelligent | 6 | P2 | B |
| **Total** | **70** |  |  |

### Points à valider par l'équipe

- Bornes des durées : cycle de 15 à 90 jours, règles de 1 à 15 jours.
- Valeurs de `abondance` : `PEU_ABONDANTE`, `MODEREE`, `TRES_ABONDANTE`.
- Durée de vie des jetons (30 minutes pour l'accès, 7 jours pour le rafraîchissement) et du code de réinitialisation (1 heure).
- Choix entre une prédiction renvoyée dans la réponse de chaque écriture (solution retenue ici) et un appel séparé à `/predictions/courante/`.
- Seuil d'alerte quand les cycles varient beaucoup (par exemple plus de 7 jours entre le plus court et le plus long), pour le message explicatif.
- Forme exacte des réponses du module Statistiques, à figer avec le modèle de données correspondant.

### Décisions de conception qui touchent l'API

Les raisons complètes sont dans la section 9.4 du document de conception. Voici celles qui changent le comportement des routes.

| Décision | Effet sur l'API | Pourquoi |
| --- | --- | --- |
| `dateFin` n'est jamais saisie | Absente des corps de requête, renvoyée en lecture | Une seule source de vérité : la veille du début de la menstruation suivante |
| Ajout seulement après la plus récente ou avant la première | 409 `MENSTRUATION_AJOUT_INTERDIT` | Ne pas couper un cycle existant en deux |
| Modification sans chevauchement des jours de règles | 409 `MENSTRUATION_HORS_INTERVALLE` | Garder des cycles et des moyennes corrects |
| Réduction de la durée refusée si des flux sortiraient de la période | 409 `DUREE_INCOMPATIBLE_FLUX` avec la liste des flux | Pas de données incohérentes en base |
| Suppression de la menstruation la plus récente seulement | 409 `MENSTRUATION_NON_DERNIERE` | Ne pas fabriquer un cycle artificiellement long |
| Date estimée dépassée : estimation conservée | Champ `enRetardDeJours` dans la prédiction | Ne pas masquer un retard |
| Une nouvelle prédiction seulement si le résultat change | Moins de lignes dans l'historique | Éviter des lignes identiques |
| Un enregistrement par jour et par élément de catalogue | Un POST répété met à jour l'intensité, réponse 200 | Pas de doublons ni de statistiques faussées |
| Suivi SOPK sans champ « diagnostic déclaré » | `POST /sopk/` sans corps, `DELETE /sopk/` ajouté | La création vaut déclaration ; on peut corriger une erreur |
| Date des dernières règles non modifiable après l'inscription | 400 si elle est envoyée à `PATCH /profil/` | Elle ferait doublon avec la première menstruation |
| Tolérance d'un jour sur les dates « pas dans le futur » | L'application envoie la date locale | Le fuseau UTC+1 du Cameroun |
