# Document de conception — Application de suivi du cycle menstruel et SOPK (v2)

Dec 2, 2026 · @Jojo Mana

## 1. Présentation du projet et objet du document

Ce document décrit la version 2 du modèle de données de l'application de suivi du cycle menstruel et d'accompagnement du SOPK. Il remplace le diagramme de classes de la version 1 et sert de référence à l'équipe de développement pour créer les modèles Django.

L'application permet à une utilisatrice d'enregistrer ses menstruations, d'observer ses symptômes et son humeur, d'obtenir des prédictions simples et de consulter des contenus éducatifs. Un suivi complémentaire est prévu pour les utilisatrices qui déclarent un diagnostic de SOPK (syndrome des ovaires polykystiques). L'application ne pose aucun diagnostic médical.

### 1.1 Ce qui change par rapport à la version 1

L'objectif de cette version est d'avoir moins de tables, toutes utiles et compréhensibles.

- **Tables supprimées** : PreferenceCycle, EnregistrementFlux, SuiviPoids, ActivitePhysique, PhasePrediction.
- **Champs supprimés** : dates approximatives et énumération de précision sur Menstruation, fiabilité et variabilité sur CyclePrediction.
- **Tables ajoutées** : Flux (abondance journalière), Humeur et ManifestationSOPK (catalogues), Conversation, Message, Categorie, ContenuEducatif.
- **Table renommée** : ProfilSOPK devient SuiviSOPK.
- **Fusions** : les préférences de cycle sont intégrées au Profil.

### 1.2 Principes de conception

- Aucune durée de cycle universelle n'est supposée : les calculs partent des données réelles de chaque utilisatrice.
- Une menstruation enregistrée est une donnée réelle ; une prédiction est une estimation et reste dans une table à part.
- Les informations du cycle demandées à l'inscription sont facultatives.
- Le suivi du SOPK est réservé aux utilisatrices qui déclarent un diagnostic ; l'application ne le pose jamais.
- Les statistiques sont calculées à partir des enregistrements existants, sans copie stockée.

## 2. Comment lire le diagramme de classes

Chaque rectangle du diagramme est une **classe**, c'est-à-dire un type d'information que l'application retient. Dans Django, une classe devient en général une table de la base de données. Chaque ligne du rectangle est un **attribut**, une information précise sur cet élément, écrite sous la forme « type nom ».

| Terme | Signification | Exemple |
| --- | --- | --- |
| UUID | Identifiant unique généré automatiquement, sans signification métier | `id` de chaque table |
| String | Texte | `nom`, `email` |
| Integer | Nombre entier | `dureeRegles` = 5 |
| Boolean | Vrai ou faux | `actif` |
| Date | Un jour du calendrier | `dateDebut` |
| DateTime | Un jour avec une heure | `dateCreation` |
| Facultatif / nullable | L'attribut peut rester vide | `dureeCycleHabituelle` |
| Calculé | La valeur n'est pas saisie, elle est déduite d'autres champs | `Menstruation.dateFin` |

### Les liens entre classes

Un trait entre deux classes signifie qu'elles sont reliées. Les nombres aux extrémités indiquent combien d'éléments peuvent être associés.

- **1** : exactement un.
- **0..1** : zéro ou un.
- **0..\*** : zéro, un ou plusieurs.
- **1..\*** : au moins un.

Exemple : « Utilisateur 1 — 0..\* Menstruation » signifie qu'un compte peut enregistrer autant de menstruations qu'il veut, et que chaque menstruation appartient à un seul compte.

## 3. Vue d'ensemble du modèle de données

Le modèle compte 16 tables, regroupées en six domaines. Le code Mermaid complet du diagramme est donné en annexe ; il peut être collé dans Mermaid Live Editor pour générer le schéma.

| Domaine | Tables | À quoi sert le domaine |
| --- | --- | --- |
| Comptes et profils | Utilisateur, Profil | Connexion, identité, informations de départ pour les prédictions |
| Menstruations | Menstruation, Flux | Source des données réelles du cycle |
| Prédictions | CyclePrediction | Estimation de la prochaine menstruation |
| Symptômes et humeur | Symptome, Humeur, EnregistrementSymptome, EnregistrementHumeur | Observations au quotidien, avec intensité de 1 à 5 étoiles |
| Suivi du SOPK | SuiviSOPK, ManifestationSOPK, SuiviManifestationSOPK | Suivi spécialisé pour les utilisatrices qui déclarent un diagnostic |
| Assistant et éducation | Conversation, Message, Categorie, ContenuEducatif | Chatbot et contenus publiés par les super admins |

### Comment fonctionne le diagramme

1. **Tout part de l'Utilisateur.** Menstruations, prédictions, enregistrements d'humeur et de symptômes, suivi SOPK et conversations lui sont rattachés.
2. **Les menstruations sont la base des calculs.** Chaque nouvelle date de début ouvre un nouveau cycle ; la durée d'un cycle est l'écart entre deux dates de début.
3. **Les prédictions sont dérivées.** CyclePrediction ne contient que des estimations calculées à partir des menstruations, jamais des données saisies.
4. **Les catalogues sont prédéfinis.** Symptome, Humeur et ManifestationSOPK sont des listes dans lesquelles l'utilisatrice choisit ; elle ne les crée pas.
5. **Les enregistrements relient une utilisatrice à un élément d'un catalogue**, à une date, avec une intensité.
6. **Les statistiques ne sont pas encore des tables** : elles seront calculées à partir des enregistrements existants (section 9).

## 4. Description détaillée des tables

L'attribut `id` (UUID) est présent dans toutes les tables et n'est pas répété ci-dessous. Un UUID plutôt qu'un simple numéro évite de révéler le nombre d'utilisatrices ou l'ordre d'inscription.

### 4.1 Comptes et profils

**Utilisateur** : le compte qui permet de se connecter. Il ne contient que ce qui sert à l'accès. Le mot de passe est géré par Django, haché, et n'apparaît pas dans le diagramme.

| Attribut | Type | Rôle |
| --- | --- | --- |
| email | String | Adresse de connexion, unique ; sert aussi à récupérer un mot de passe oublié |
| actif | Boolean | Compte utilisable ou désactivé |
| role | Énumération | UTILISATEUR ou SUPER\_ADMIN ; le super admin publie les contenus éducatifs et gère les catalogues |
| dateInscription | DateTime | Moment de création du compte |

**Profil** : les informations personnelles et les informations de départ du cycle. Chaque compte a exactement un profil. Les informations du cycle sont **facultatives** : l'utilisatrice peut les laisser vides et enregistrer plus tard ses menstruations.

| Attribut | Type | Rôle |
| --- | --- | --- |
| nom, prenom | String | Identité réelle, non affichée dans les espaces partagés |
| pseudonyme | String | Nom affiché là où l'anonymat compte |
| dateNaissance | Date | Calcul de l'âge, adaptation des contenus |
| langue | String | Langue de l'interface |
| dureeCycleHabituelle | Integer, facultatif | Durée habituelle du cycle en jours, déclarée ; sert à calculer la dateFin de la menstruation la plus récente tant qu'elle n'a pas de suivante |
| dureeReglesHabituelle | Integer, facultatif | Durée habituelle des règles en jours, déclarée ; obligatoire si la date des dernières règles est renseignée |
| dateDebutDernieresMenstruations | Date, facultatif | Début des dernières règles, saisi à l'inscription ; non modifiable ensuite, la première menstruation prend le relais |
| dateModification | DateTime | Dernière modification du profil |

La date de début des dernières règles sert de point de départ : à l'inscription, elle donne lieu à la création d'une première Menstruation. Les menstruations suivantes sont enregistrées normalement dans la table Menstruation.

### 4.2 Menstruations et flux

**Menstruation** : un cycle menstruel réellement vécu : il commence au premier jour des règles et se termine la veille des règles suivantes. C'est la table centrale : tous les calculs partent d'elle. Le début d'une menstruation marque le début d'un nouveau cycle. L'utilisatrice peut en ajouter, consulter l'ensemble, en modifier dans l'intervalle de temps autorisé (voir 6.2) et supprimer la plus récente.

| Attribut | Type | Rôle |
| --- | --- | --- |
| dateDebut | Date | Premier jour des règles, obligatoire ; début de la menstruation et d'un nouveau cycle |
| dureeRegles | Integer | Nombre de jours de saignement |
| finRegles | Date, calculée | dateDebut + dureeRegles − 1 : dernier jour de saignement ; jamais saisie |
| dateFin | Date, calculée, vide tant que la menstruation est en cours | Veille du début de la menstruation suivante ; renseignée automatiquement quand la suivante est enregistrée ; pour la menstruation la plus récente (sans suivante), calculée (dateDebut + durée du cycle − 1) avec la durée de cycle habituelle du profil tant qu'aucun cycle réel n'existe, puis avec la moyenne des cycles réels, et remplacée par la valeur réelle à l'arrivée de la suivante |
| dateCreation, dateModification | DateTime | Traçabilité ; la modification déclenche le recalcul des prédictions |

**Flux** : l'abondance des règles pour un jour donné. Le flux varie au cours d'une même menstruation, d'où une ligne par jour, rattachée à une Menstruation.

| Attribut | Type | Rôle |
| --- | --- | --- |
| dateObservation | Date | Jour concerné, compris entre dateDebut et finRegles |
| abondance | String | Peu abondante, modérée ou très abondante |
| dateCreation | DateTime | Moment de la saisie |

### 4.3 Prédictions

**CyclePrediction** : l'estimation de la prochaine menstruation, calculée par l'application. Elle est séparée de Menstruation pour ne jamais confondre une donnée réelle et une estimation. Chaque champ d'estimation peut rester vide : on produit alors une **prédiction partielle**.

| Attribut | Type | Rôle |
| --- | --- | --- |
| dateDebutEstimee | Date, nullable | Début estimé de la prochaine menstruation |
| dateFinEstimee | Date, nullable | Fin estimée de la prochaine menstruation : veille du début estimé de la suivante |
| finReglesEstimee | Date, nullable | Dernier jour de saignement estimé |
| dureeReglesEstimee | Integer, nullable | Durée estimée des règles |
| dateCalcul | DateTime | Moment où le calcul a été fait ; repère les prédictions anciennes |
| messageExplicatif | String | Phrase affichée pour expliquer l'origine de l'estimation |

### 4.4 Symptômes et humeur

**Symptome** et **Humeur** sont des catalogues prédéfinis, communs à toutes les utilisatrices. L'utilisatrice choisit dedans, elle n'y ajoute rien. L'attribut `actif` permet de retirer un élément du catalogue sans perdre les anciens enregistrements. Symptome a en plus un `nom` et une `description` ; Humeur a un `nom`.

**EnregistrementSymptome** et **EnregistrementHumeur** relient une utilisatrice à un élément du catalogue, à une date. L'utilisatrice peut les créer, lire, modifier et supprimer.

| Attribut | Type | Rôle |
| --- | --- | --- |
| dateObservation | Date | Jour concerné |
| intensite | Integer 1 à 5 | Nombre d'étoiles ; c'est une valeur, pas une table |
| dateCreation | DateTime | Moment de la saisie |

### 4.5 Suivi du SOPK

**SuiviSOPK** : indique que l'utilisatrice a déclaré un diagnostic de SOPK et souhaite le suivi spécialisé. Sa création vaut déclaration : il n'y a donc pas de champ séparé « diagnostic déclaré ». Il n'est jamais créé automatiquement à partir de symptômes ou de cycles irréguliers. Une utilisatrice a zéro ou un SuiviSOPK ; elle peut le mettre en pause (`actif`) ou le supprimer avec ses observations. Attributs : `dateDeclaration` (Date), `actif` (Boolean, désactivation sans perte d'historique).

**ManifestationSOPK** : catalogue prédéfini des manifestations suivies (acné, pilosité excessive, perte de cheveux, etc.). Attributs : `nom`, `description`, `actif`.

**SuiviManifestationSOPK** : une observation datée d'une manifestation. Attributs : `dateObservation` (Date), `intensite` (Integer 1 à 5 étoiles), `zonesConcernees` (String, parties du corps touchées). Elle est reliée à un SuiviSOPK et à une ManifestationSOPK.

### 4.6 Assistant et éducation

**Conversation** : un échange entre une utilisatrice et le chatbot. Attributs : `titre` (String), `dateCreation` (DateTime).

**Message** : un message appartenant à une conversation. Attributs : `contenu` (String), `auteur` (UTILISATEUR ou IA, à gérer par une énumération), `dateEnvoi` (DateTime).

**Categorie** : regroupe les contenus éducatifs. Attribut : `nom` (String).

**ContenuEducatif** : un article publié par un super admin, rattaché à une catégorie.

| Attribut | Type | Rôle |
| --- | --- | --- |
| titre, sousTitre | String | Titres affichés |
| contenu | String | Corps du contenu |
| motsCles | String | Mots-clés utilisés par la recherche |
| auteur | String | Saisi par le super admin à la publication |
| datePublication, dateModification | Date | Suivi des versions |

## 5. Relations entre les tables

La colonne « Traduction Django » indique le type de champ à utiliser dans les modèles.

| Relation | Cardinalité | Signification | Traduction Django |
| --- | --- | --- | --- |
| Utilisateur — Profil | 1 à 1 | Un compte, un profil | OneToOneField |
| Utilisateur — Menstruation | 1 à 0..\* | Une utilisatrice enregistre autant de menstruations qu'elle veut | ForeignKey |
| Menstruation — Flux | 1 à 0..\* | Une menstruation comporte un flux par jour | ForeignKey |
| Utilisateur — CyclePrediction | 1 à 0..\* | Une utilisatrice reçoit des prédictions successives | ForeignKey |
| Utilisateur — EnregistrementSymptome | 1 à 0..\* | Plusieurs symptômes notés à différentes dates | ForeignKey |
| Symptome — EnregistrementSymptome | 1 à 0..\* | Un symptôme du catalogue apparaît dans de nombreux enregistrements | ForeignKey |
| Utilisateur — EnregistrementHumeur | 1 à 0..\* | Plusieurs humeurs notées à différentes dates | ForeignKey |
| Humeur — EnregistrementHumeur | 1 à 0..\* | Une humeur du catalogue apparaît dans de nombreux enregistrements | ForeignKey |
| Utilisateur — SuiviSOPK | 1 à 0..1 | Le suivi SOPK est facultatif | OneToOneField |
| SuiviSOPK — SuiviManifestationSOPK | 1 à 0..\* | Un suivi contient plusieurs observations | ForeignKey |
| ManifestationSOPK — SuiviManifestationSOPK | 1 à 0..\* | Une manifestation du catalogue apparaît dans de nombreuses observations | ForeignKey |
| Utilisateur — Conversation | 1 à 0..\* | Une utilisatrice peut avoir plusieurs conversations | ForeignKey |
| Conversation — Message | 1 à 1..\* | Une conversation contient plusieurs messages | ForeignKey |
| Categorie — ContenuEducatif | 1 à 0..\* | Une catégorie regroupe plusieurs contenus | ForeignKey |

## 6. Règles de gestion

### 6.1 Inscription et profil

- À l'inscription, le profil peut être rempli, mais les informations du cycle sont facultatives.
- Si l'utilisatrice renseigne la date de ses dernières règles, le système crée une première Menstruation à partir de cette date et de la durée habituelle des règles, dans la même transaction que le compte et le profil. Si la durée de cycle habituelle est aussi connue, la dateFin de cette menstruation est calculée (dateDebut + durée du cycle − 1) ; sinon elle reste vide.
- Si elle ne connaît pas ces informations, elle peut simplement attendre ses prochaines règles et les enregistrer plus tard pour obtenir des prédictions.
- Le profil conserve `dateDebutDernieresMenstruations` comme information de départ ; les menstruations suivantes sont enregistrées dans la table Menstruation. Elle n'est pas modifiable après l'inscription. Si elle est renseignée, la durée habituelle des règles l'est aussi, car une menstruation ne peut pas exister sans durée.

### 6.2 Menstruations

- Chaque menstruation appartient à une seule utilisatrice.
- Une menstruation commence au premier jour des règles et se termine la veille des règles suivantes : elle correspond à un cycle.
- dateDebut et dureeRegles sont obligatoires ; dureeRegles doit être un entier positif.
- finRegles (dernier jour de saignement) est calculée automatiquement : dateDebut + dureeRegles − 1. Elle n'est jamais saisie.
- dateFin est renseignée automatiquement quand la menstruation suivante est enregistrée (veille de son début). Pour la menstruation la plus récente, elle est calculée : dateDebut + durée du cycle − 1, avec la durée de cycle habituelle du profil tant qu'aucun cycle réel n'existe, puis avec la moyenne des cycles réels. Elle reste vide si aucune de ces durées n'est connue.
- Ajout : une menstruation ne peut être ajoutée qu'après la plus récente (son début doit suivre la finRegles de la plus récente) ou avant la première. Jamais entre deux menstruations existantes.
- Modification : les jours de règles ne doivent chevaucher ceux d'aucune menstruation voisine. La nouvelle dateDebut vient après la finRegles de la précédente, et la nouvelle finRegles précède le début de la suivante (si elles existent). Réduire dureeRegles est refusé si des flux tomberaient hors de la nouvelle période : il faut d'abord les supprimer.
- Suppression : seule la menstruation la plus récente peut être supprimée. La précédente devient alors la plus récente et sa dateFin est recalculée (moyenne des cycles réels, sinon durée de cycle du profil, sinon vide).
- L'utilisatrice peut consulter toutes ses menstruations.
- Les doublons et les chevauchements entre menstruations sont refusés.
- Tout ajout, modification ou suppression recalcule les dateFin concernées et les prédictions.

### 6.3 Flux

- Une ligne de Flux correspond à un jour de saignement d'une menstruation.
- dateObservation doit se situer entre dateDebut et finRegles de la menstruation.
- Un seul flux par jour et par menstruation.

### 6.4 Symptômes, humeurs et manifestations SOPK

- Les catalogues (Symptome, Humeur, ManifestationSOPK) sont prédéfinis et gérés par les super admins.
- L'utilisatrice **choisit** un élément du catalogue ; elle n'en crée pas.
- Elle peut créer, lire, modifier et supprimer **ses enregistrements** (EnregistrementSymptome, EnregistrementHumeur, SuiviManifestationSOPK).
- L'intensité est un entier de 1 à 5, affiché sous forme d'étoiles. Le même principe vaut pour les symptômes, les humeurs et les manifestations SOPK.
- Un élément de catalogue retiré passe à `actif = false` ; les anciens enregistrements sont conservés. Un seul enregistrement par jour et par élément de catalogue : une nouvelle saisie du même élément le même jour met à jour l'intensité au lieu de créer un doublon (même règle pour les manifestations SOPK).

### 6.5 Suivi du SOPK

- Le suivi n'est activé que si l'utilisatrice déclare un diagnostic déjà posé.
- L'application ne déduit jamais un SOPK de symptômes ou de cycles irréguliers. L'utilisatrice peut supprimer son suivi et ses observations.

### 6.6 Rôles et contenus éducatifs

- Le champ `role` distingue UTILISATEUR et SUPER\_ADMIN.
- Seuls les super admins (l'équipe de développement dans un premier temps) publient, modifient et suppriment les contenus éducatifs.
- L'auteur du contenu est saisi par le super admin à la publication.
- Toute utilisatrice peut rechercher un contenu en tapant un mot-clé dans la barre de recherche ; la recherche porte sur le titre, le sous-titre, le contenu et les mots-clés.

### 6.7 Assistant

- Une conversation appartient à une seule utilisatrice et contient plusieurs messages.
- L'auteur d'un message est soit l'utilisatrice, soit l'IA.

## 7. Règles de calcul et de prédiction

Les calculs reposent uniquement sur les menstruations enregistrées. Aucune durée de cycle de 28 jours n'est supposée.

### 7.1 Durées et moyennes

- **Durée d'un cycle** : nombre de jours entre le dateDebut d'une menstruation et celui de la suivante. Pour une menstruation terminée, elle vaut dateFin − dateDebut + 1. Un cycle est donc complet dès qu'une menstruation a une dateFin : à l'enregistrement de la menstruation suivante (dateFin réelle), ou tout de suite pour la menstruation la plus récente si la durée de cycle habituelle est connue (dateFin calculée).
- **Durée des règles** : le champ dureeRegles, en jours de saignement.
- **Moyenne** : somme des durées ÷ nombre de durées. Dès un seul cycle enregistré, la moyenne vaut la durée de ce cycle. Chaque nouveau cycle s'ajoute à la somme et fait évoluer la moyenne. La moyenne porte sur les cycles réels, c'est-à-dire les menstruations dont la dateFin vient d'une menstruation suivante ; la dateFin calculée avec la durée du profil n'est utilisée que tant qu'aucun cycle réel n'existe. Les moyennes sont arrondies à l'entier le plus proche, la moitié vers le haut (4,5 devient 5).
- Exemple : un premier cycle de 30 jours donne une moyenne de 30 ; un deuxième cycle de 28 jours donne (30 + 28) ÷ 2 = 29.

### 7.2 Trois situations de prédiction

| Situation | Prédiction | Contenu de CyclePrediction |
| --- | --- | --- |
| Aucune menstruation enregistrée | Aucune | Pas d'enregistrement ; l'application invite à saisir des règles |
| Aucune menstruation avec dateFin : une seule menstruation et pas de durée de cycle habituelle dans le profil, donc aucun cycle complet | Partielle | `dureeReglesEstimee` seulement ; `dateDebutEstimee` et `dateFinEstimee` restent vides |
| Au moins un cycle : une menstruation avec une dateFin (réelle, ou calculée avec la durée de cycle habituelle du profil pour la plus récente) | Complète | Les quatre champs d'estimation sont remplis à partir des moyennes |

### 7.3 Formules de la prédiction complète

- dateDebutEstimee = dateDebut de la menstruation la plus récente + durée moyenne des cycles.
- dureeReglesEstimee = durée moyenne des règles.
- finReglesEstimee = dateDebutEstimee + dureeReglesEstimee − 1 jour.
- dateFinEstimee = dateDebutEstimee + durée moyenne des cycles − 1 jour (veille du début estimé de la menstruation suivante).
- dateCalcul = moment du calcul ; messageExplicatif = phrase décrivant la base du calcul (par exemple « Estimation basée sur la moyenne de 1 cycle »).

La durée de cycle déclarée dans le profil sert à calculer la dateFin de la menstruation la plus récente tant qu'elle n'a pas de suivante. Elle fournit le premier cycle de la moyenne quand aucun cycle réel n'existe encore ; dès qu'un cycle réel existe, seule la moyenne des cycles réels est utilisée. La dateFin calculée de la menstruation la plus récente utilise la même durée que la prédiction : elle est donc toujours la veille du début estimé de la menstruation suivante.

### 7.4 Exemple chiffré

| Menstruation | Début | Durée des règles | Fin des règles | Fin de la menstruation |
| --- | --- | --- | --- | --- |
| 1 (inscription) | 10 novembre 2026 | 5 jours | 14 novembre 2026 | 9 décembre 2026 |
| 2 (saisie) | 10 décembre 2026 | 4 jours | 13 décembre 2026 | 8 janvier 2027 (calculée avec la moyenne des cycles réels, soit 30 jours) |

Le cycle observé dure 30 jours (la menstruation 1 va du 10 novembre au 9 décembre inclus) : la moyenne des cycles est 30. La moyenne des règles est (5 + 4) ÷ 2 = 4,5 jours, arrondie à 5.

- Début estimé : 10 décembre 2026 + 30 jours = **9 janvier 2027**.
- Fin des règles estimée : 9 janvier 2027 + 5 − 1 = **13 janvier 2027**.
- Fin estimée de la menstruation : 9 janvier 2027 + 30 − 1 = **7 février 2027**.

À l'inscription, avec une durée de cycle habituelle de 30 jours, la menstruation 1 reçoit dès le départ la dateFin du 9 décembre 2026 : la prédiction est complète immédiatement (début estimé le 10 décembre 2026). Sans durée de cycle habituelle, la dateFin reste vide et le système ne produit que la durée estimée des règles (5 jours), avec un message indiquant qu'un deuxième enregistrement permettra une estimation complète.

### 7.5 Recalcul

La création, la modification ou la suppression d'une menstruation déclenche un nouveau calcul. Une nouvelle ligne de CyclePrediction n'est créée que si le résultat du calcul diffère de la prédiction précédente ; la plus récente (`dateCalcul`) est celle affichée. Si la date de début estimée est dépassée sans nouvelle saisie, l'estimation est conservée : l'application affiche le retard (aujourd'hui moins la date estimée) et invite à enregistrer les règles, sans décaler la prédiction.

## 8. Services métier, notes techniques et permissions

### 8.1 Services métier

Tous les composants ne sont pas des tables. Les calculs sont placés dans des services Python (par exemple `services.py`), appelés par les vues de l'API.

| Service | Rôle |
| --- | --- |
| MenstruationService | Crée la menstruation d'inscription, calcule finRegles, renseigne la dateFin de la menstruation précédente (et celle de la menstruation la plus récente à partir de la durée de cycle habituelle), contrôle doublons et chevauchements |
| CycleCalculationService | Calcule les durées de cycles et de règles, et leurs moyennes |
| CyclePredictionService | Applique les trois situations de prédiction et enregistre le résultat dans CyclePrediction |
| StatisticsService | Prépare les données pour les graphiques et indicateurs (version ultérieure) |
| ContenuSearchService | Recherche par mot-clé dans les contenus éducatifs |

### 8.2 Notes techniques Django

- Utilisateur s'appuie sur le modèle utilisateur personnalisé de Django ; le mot de passe est géré par Django, jamais stocké en clair.
- Utilisateur et Profil, ainsi qu'Utilisateur et SuiviSOPK, sont des relations OneToOne.
- `Menstruation.dateFin` est renseignée automatiquement quand la menstruation suivante est enregistrée (méthode `save()` ou service) ; finRegles (début + durée − 1) est calculée à l'enregistrement ; aucune des deux n'est exposée en écriture dans le serializer.
- `CyclePrediction.dateDebutEstimee`, `dateFinEstimee` et `dureeReglesEstimee` sont nullables.
- Les champs du cycle dans Profil sont nullables.
- `intensite` : entier validé entre 1 et 5 (validateurs Django).
- `role` : énumération (TextChoices) avec UTILISATEUR et SUPER\_ADMIN ; `Message.auteur` : énumération UTILISATEUR et IA.
- Contrainte d'unicité suggérée sur Flux : (menstruation, dateObservation).
- À l'inscription, la création du compte, du profil et de la première menstruation se fait dans une seule transaction, suivie du calcul de prédiction.

### 8.3 Permissions

- Une utilisatrice n'accède qu'à ses propres données (menstruations, flux, enregistrements, conversations, suivi SOPK).
- Les catalogues et les contenus éducatifs sont en lecture pour tous, en écriture pour les SUPER\_ADMIN uniquement.
- Les données de santé ne sont visibles que par l'utilisatrice concernée et les services explicitement habilités.

## 9. Périmètre, éléments retirés et évolutions

### 9.1 Éléments retirés pour l'instant

Ces éléments sont volontairement écartés de cette version pour garder un modèle simple. Ils pourront être réintroduits plus tard.

| Élément retiré | Remarque |
| --- | --- |
| PreferenceCycle | Fusionnée dans Profil, sans la régularité |
| EnregistrementFlux | Remplacé par la table Flux, rattachée à une menstruation |
| SuiviPoids, ActivitePhysique | Suivi facultatif retiré |
| PhasePrediction | Phases du cycle non prédites pour l'instant |
| Dates approximatives, énumération de précision | Les dates sont considérées comme exactes |
| Fiabilité, variabilité | CyclePrediction ne contient plus ces champs |
| Date de fin saisie | Remplacée par une date de fin calculée |

### 9.2 Statistiques (version ultérieure)

Une ou plusieurs tables de statistiques seront ajoutées plus tard pour représenter l'humeur, les règles, le cycle menstruel, les moyennes, etc. En attendant, les statistiques sont calculées à la demande à partir des enregistrements existants.

### 9.3 Points à valider par l'équipe

- Seuil d'alerte quand les cycles varient beaucoup (par exemple plus de 7 jours entre le plus court et le plus long), pour le message explicatif de la prédiction.
- Bornes des durées : cycle de 15 à 90 jours, règles de 1 à 15 jours.
- Valeurs exactes de l'abondance du flux (peu abondante, modérée, très abondante).
- Contenu initial des catalogues Symptome, Humeur et ManifestationSOPK.
- Gestion des catalogues par les super admins : interface d'administration Django ou écrans dédiés.

### 9.4 Décisions de conception et leurs raisons

Ces règles sont voulues. Les connaître évite de « corriger » dans le code un comportement qui est volontaire.

| N° | Décision | Pourquoi |
| --- | --- | --- |
| 1 | Une menstruation est un cycle complet (du premier jour des règles à la veille des règles suivantes), avec deux fins distinctes : `finRegles` (fin du saignement, calculée) et `dateFin` (fin de la menstruation) | Un cycle se mesure d'un début à l'autre. Garder la fin du saignement permet d'afficher et d'estimer les règles à part, sans confondre les deux notions. |
| 2 | `dateFin` est la veille du début de la menstruation suivante et n'est jamais saisie | Évite de stocker deux informations qui pourraient se contredire, et garantit qu'il n'y a ni trou ni chevauchement entre deux cycles. |
| 3 | Pour la menstruation la plus récente, `dateFin` est calculée : durée de cycle du profil tant qu'aucun cycle réel n'existe, puis moyenne des cycles réels | Donne une première estimation dès l'inscription et reste cohérente avec la prédiction : la `dateFin` est toujours la veille du début estimé de la suivante. |
| 4 | Les moyennes portent sur les cycles réels ; la durée du profil ne sert qu'en l'absence de cycle réel | Sinon la durée déclarée serait comptée deux fois et fausserait les moyennes. |
| 5 | Les moyennes sont arrondies à l'entier le plus proche, la moitié vers le haut (4,5 devient 5) | Les dates sont des jours entiers. Une règle fixe évite que deux développeurs arrondissent différemment. |
| 6 | Modification d'une menstruation : ses jours de règles ne doivent chevaucher ceux d'aucune menstruation voisine | La seule contrainte « entre les débuts » laisserait deux périodes de règles se recouvrir, et les cycles et les moyennes seraient faux. |
| 7 | Réduire la durée des règles est refusé si des flux tomberaient hors de la nouvelle période | Évite des données incohérentes en base. L'utilisatrice supprime d'abord ces flux en connaissance de cause. |
| 8 | Suppression : seule la menstruation la plus récente peut être supprimée | Supprimer au milieu relierait deux menstruations éloignées et fabriquerait un cycle très long, qui déformerait les moyennes. |
| 9 | Ajout : seulement après la plus récente, ou avant la première | Aucune menstruation existante n'est déformée, et l'utilisatrice peut quand même compléter son historique passé. |
| 10 | Date estimée dépassée : l'estimation est conservée et l'application affiche le retard | Décaler automatiquement masquerait un retard qui peut être important. L'application invite à enregistrer les règles. |
| 11 | Une nouvelle ligne de CyclePrediction n'est créée que si le résultat change | Évite un historique rempli de lignes identiques après des modifications sans effet. |
| 12 | Pas de champ de fiabilité : le message explicatif porte la prudence | Garde le modèle simple. L'utilisatrice sait si l'estimation vient de la durée déclarée ou de ses cycles observés. |
| 13 | La date des dernières règles exige la durée habituelle des règles, et elle n'est plus modifiable après l'inscription | Une menstruation ne peut pas exister sans durée. Après l'inscription, cette date ferait doublon avec la première menstruation, qui se corrige à sa place. |
| 14 | Un seul enregistrement par jour et par élément de catalogue (symptômes, humeurs, manifestations SOPK) | Évite les doublons et des statistiques faussées. Une nouvelle saisie met à jour l'intensité. |
| 15 | SuiviSOPK n'a pas de champ « diagnostic déclaré » et peut être supprimé | La création vaut déclaration : un champ toujours vrai n'apporterait rien. La suppression corrige une activation par erreur. |
| 16 | Dates : l'application envoie la date locale et le serveur accepte jusqu'à demain | Le fuseau (Cameroun, UTC+1) peut placer la date locale « dans le futur » pour le serveur. La tolérance évite des refus injustifiés. |

## 10. Glossaire

| Terme | Définition |
| --- | --- |
| Cycle menstruel | Intervalle entre le premier jour d'une menstruation et le premier jour de la suivante |
| Menstruation | Cycle réellement vécu et enregistré : du premier jour des règles à la veille des règles suivantes |
| Durée des règles | Nombre de jours de règles |
| Flux | Abondance des règles pour un jour donné |
| Prédiction complète | Estimation du début, de la fin et de la durée de la prochaine menstruation, possible dès un cycle enregistré |
| Prédiction partielle | Estimation de certaines informations seulement, quand les données ne permettent pas la prédiction complète |
| SOPK | Syndrome des ovaires polykystiques ; l'application accompagne le suivi mais ne pose pas le diagnostic |
| Catalogue | Liste prédéfinie dans laquelle l'utilisatrice choisit (symptômes, humeurs, manifestations SOPK) |
| Intensité | Valeur de 1 à 5 représentée par des étoiles |
| Super admin | Utilisateur au rôle SUPER\_ADMIN, qui publie les contenus et gère les catalogues |
| Classe, table | Modèle d'information du diagramme, devenant en général une table de base de données |
| Attribut | Information précise contenue dans une classe |
| Cardinalité | Nombre d'éléments pouvant être associés dans une relation (1, 0..1, 0..\*, 1..\*) |
| Service métier | Composant qui exécute une règle ou un calcul sans être une table |

## Annexe : code Mermaid du diagramme de classes

Ce code correspond exactement au modèle décrit dans ce document. Il peut être collé dans Mermaid Live Editor pour générer le schéma à jour.

```mermaid
classDiagram
class Utilisateur {
  +UUID id
  +String email
  +Boolean actif
  +Role role (UTILISATEUR, SUPER_ADMIN)
  +DateTime dateInscription
}
class Profil {
  +UUID id
  +String nom
  +String prenom
  +String pseudonyme
  +Date dateNaissance
  +String langue
  +Integer dureeCycleHabituelle (facultatif)
  +Integer dureeReglesHabituelle (facultatif)
  +Date dateDebutDernieresMenstruations (facultatif)
  +DateTime dateModification
}
class Menstruation {
  +UUID id
  +Date dateDebut
  +Integer dureeRegles
  +Date finRegles (calculée)
  +Date dateFin (calculée, vide si en cours)
  +DateTime dateCreation
  +DateTime dateModification
}
class Flux {
  +UUID id
  +Date dateObservation
  +String abondance
  +DateTime dateCreation
}
class CyclePrediction {
  +UUID id
  +Date dateDebutEstimee (nullable)
  +Date dateFinEstimee (nullable)
  +Date finReglesEstimee (nullable)
  +Integer dureeReglesEstimee (nullable)
  +DateTime dateCalcul
  +String messageExplicatif
}
class Symptome {
  +UUID id
  +String nom
  +String description
  +Boolean actif
}
class Humeur {
  +UUID id
  +String nom
  +Boolean actif
}
class ManifestationSOPK {
  +UUID id
  +String nom
  +String description
  +Boolean actif
}
class EnregistrementSymptome {
  +UUID id
  +Date dateObservation
  +Integer intensite (1-5)
  +DateTime dateCreation
}
class EnregistrementHumeur {
  +UUID id
  +Date dateObservation
  +Integer intensite (1-5)
  +DateTime dateCreation
}
class SuiviSOPK {
  +UUID id
  +Date dateDeclaration
  +Boolean actif
}
class SuiviManifestationSOPK {
  +UUID id
  +Date dateObservation
  +Integer intensite (1-5)
  +String zonesConcernees
}
class Conversation {
  +UUID id
  +String titre
  +DateTime dateCreation
}
class Message {
  +UUID id
  +String contenu
  +String auteur (UTILISATEUR ou IA)
  +DateTime dateEnvoi
}
class Categorie {
  +UUID id
  +String nom
}
class ContenuEducatif {
  +UUID id
  +String titre
  +String sousTitre
  +String contenu
  +String motsCles
  +String auteur
  +Date datePublication
  +Date dateModification
}
Utilisateur "1" -- "1" Profil : possede
Utilisateur "1" -- "0..*" Menstruation : enregistre
Menstruation "1" -- "0..*" Flux : comporte
Utilisateur "1" -- "0..*" CyclePrediction : recoit
Utilisateur "1" -- "0..*" EnregistrementSymptome : renseigne
Utilisateur "1" -- "0..*" EnregistrementHumeur : renseigne
Symptome "1" -- "0..*" EnregistrementSymptome : decrit
Humeur "1" -- "0..*" EnregistrementHumeur : decrit
Utilisateur "1" -- "0..1" SuiviSOPK : possede
SuiviSOPK "1" -- "0..*" SuiviManifestationSOPK : suit
ManifestationSOPK "1" -- "0..*" SuiviManifestationSOPK : decrit
Utilisateur "1" -- "0..*" Conversation : engage
Conversation "1" -- "1..*" Message : contient
Categorie "1" -- "0..*" ContenuEducatif : regroupe
```
