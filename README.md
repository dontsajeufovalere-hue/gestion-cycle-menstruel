# gestion-cycle-menstruel — API de suivi du cycle menstruel et du SOPK

API REST (Django + Django REST Framework) d'une application de suivi du cycle menstruel et d'accompagnement du **SOPK** (syndrome des ovaires polykystiques).

L'utilisatrice enregistre ses menstruations, note ses symptômes et son humeur, obtient une **prédiction de ses prochaines règles** calculée à partir de ses propres cycles, et consulte des contenus éducatifs. Un suivi spécialisé est réservé aux utilisatrices qui déclarent un diagnostic de SOPK. **L'application ne pose aucun diagnostic médical.**

> 📘 **Référence complète des routes : [docs/API.md](docs/API.md)**

## Sommaire

- [Fonctionnalités et état d'avancement](#fonctionnalités-et-état-davancement)
- [Démarrage rapide](#démarrage-rapide)
- [Premier appel en 3 requêtes](#premier-appel-en-3-requêtes)
- [Documentation](#documentation)
- [Principes de l'API](#principes-de-lapi)
- [Règles métier importantes](#règles-métier-importantes)
- [Structure du projet](#structure-du-projet)
- [Configuration](#configuration)
- [Tests](#tests)
- [Feuille de route](#feuille-de-route)

## Fonctionnalités et état d'avancement

| Domaine | Contenu | État |
| --- | --- | --- |
| Comptes | Inscription, connexion JWT, déconnexion, mot de passe oublié/changé, profil, suppression du compte | ✅ |
| Menstruations | Ajout, modification, suppression avec règles de cohérence ; flux journalier | ✅ |
| Prédictions | Prochaine menstruation estimée (complète ou partielle), retard conservé | ✅ |
| Symptômes et humeurs | Catalogues + enregistrements avec intensité de 1 à 5 | 🟡 CRUD (règles fines à venir) |
| Suivi SOPK | Déclaration, manifestations, observations | 🟡 CRUD + contrôle d'accès |
| Contenus éducatifs | Catégories, articles, recherche par mot-clé | 🟡 CRUD |
| Assistant | Conversations et messages | 🟡 CRUD (réponse de l'IA à venir) |
| Statistiques, calendrier | — | ⏳ à venir |

✅ terminé · 🟡 partiel · ⏳ non commencé. Détail dans la [feuille de route](#feuille-de-route).

## Démarrage rapide

Prérequis : Python 3.10 ou plus.

```bash
git clone https://github.com/dontsajeufovalere-hue/gestion-cycle-menstruel.git
cd gestion-cycle-menstruel
python -m venv .venv && source .venv/bin/activate     # Windows : .venv\Scripts\activate
pip install -r requirements.txt

python manage.py migrate                               # les migrations sont déjà versionnées dans le dépôt
python manage.py createsuperuser                       # crée un compte SUPER_ADMIN (email + mot de passe)
python manage.py runserver
```

- API : <http://127.0.0.1:8000/api/v1/>
- Administration Django (catalogues, contenus, comptes) : <http://127.0.0.1:8000/admin/>

> Les emails (mot de passe oublié) s'affichent dans la **console du serveur** en développement.

> Aucune variable d'environnement n'est nécessaire en local : les valeurs par défaut (SQLite, mode debug) conviennent. Si vous modifiez un modèle, générez la migration avec `python manage.py makemigrations` et **versionnez-la**.

## Premier appel en 3 requêtes

**1. Créer un compte** (le cycle est facultatif ; ici avec dernières règles et durée de cycle) :

```bash
curl -X POST http://127.0.0.1:8000/api/v1/auth/inscription/ \
  -H "Content-Type: application/json" \
  -d '{
        "email": "awa@exemple.cm", "motDePasse": "motdepasse1",
        "pseudonyme": "Awa",
        "dureeCycleHabituelle": 30, "dureeReglesHabituelle": 5,
        "dateDebutDernieresMenstruations": "2026-11-10"
      }'
```

La réponse contient `jetons.acces` (jeton d'accès) et déjà une `prediction`.

**2. Enregistrer de nouvelles règles** :

```bash
curl -X POST http://127.0.0.1:8000/api/v1/menstruations/ \
  -H "Authorization: Bearer <jetons.acces>" -H "Content-Type: application/json" \
  -d '{"dateDebut": "2026-12-10", "dureeRegles": 4}'
```

**3. Lire la prédiction** :

```bash
curl http://127.0.0.1:8000/api/v1/predictions/actuelle/ \
  -H "Authorization: Bearer <jetons.acces>"
```

## Documentation

| Document | Contenu |
| --- | --- |
| [docs/API.md](docs/API.md) | **Référence de l'API telle qu'implémentée** : conventions, authentification, chaque route avec champs, exemples et erreurs |
| [docs/conception.md](docs/conception.md) | Document de conception v2 : modèle de données (16 tables), règles de gestion, règles de calcul, décisions et leurs raisons |
| [docs/specification-api.md](docs/specification-api.md) | Spécification cible de l'API (70 routes, répartition entre développeurs). Certaines routes ne sont pas encore alignées : voir [les écarts](docs/API.md#écarts-connus-avec-la-spécification) |

## Principes de l'API

| Sujet | Convention |
| --- | --- |
| URL de base | `/api/v1/` |
| Format | JSON UTF-8, **camelCase** en entrée et en sortie (`dateDebut`, `dureeRegles`) ; le code Python reste en snake_case |
| Authentification | JWT : en-tête `Authorization: Bearer <jeton d'accès>` (accès 30 min, rafraîchissement 7 jours) |
| Identifiants | UUID |
| Dates | `YYYY-MM-DD` ; date-heure en ISO 8601 UTC (`2026-12-02T18:09:00Z`) |
| Pagination | `?page=1&pageSize=20` (20 par défaut, 100 maximum) → `{count, next, previous, results}` |
| Erreurs | toujours `{code, message, details}` avec un code métier stable (voir [codes d'erreur](docs/API.md#codes-derreur)) |
| Isolation | une utilisatrice ne voit que ses données ; celles d'une autre répondent **404** |
| Rôles | `UTILISATEUR` et `SUPER_ADMIN` (écriture des catalogues et contenus) |

## Règles métier importantes

Elles sont décrites en détail dans [docs/conception.md](docs/conception.md) ; voici l'essentiel pour utiliser l'API.

- **Une menstruation = un cycle** : du premier jour des règles à la veille des règles suivantes. `finRegles` (dernier jour de saignement) et `dateFin` (fin de la menstruation) sont **calculées**, jamais envoyées.
- **Ajout** : seulement après la plus récente ou avant la première. **Suppression** : seulement la plus récente. **Modification** : sans chevauchement avec les voisines.
- **Aucune durée de cycle universelle** : les prédictions partent des cycles réels de l'utilisatrice (moyenne arrondie, 4,5 → 5). La durée déclarée dans le profil ne sert qu'avant le premier cycle réel.
- **Prédiction** : complète dès un cycle connu, partielle (durée des règles seulement) sinon, absente sans menstruation. Si la date estimée est dépassée, elle **n'est pas décalée** : l'API renvoie le retard.
- **Suivi SOPK** : jamais créé automatiquement ; sa création vaut déclaration d'un diagnostic déjà posé.

## Structure du projet

```
gestion-cycle-menstruel/
├── config/                  # réglages, urls racine
├── common/                  # briques partagées
│   ├── exceptions.py        #   format d'erreur {code, message, details} et codes métier
│   ├── permissions.py       #   rôles (lecture pour tous / écriture super admin)
│   ├── views.py             #   ProprietaireMixin, CatalogueMixin
│   ├── serializers.py       #   utilisateur_courant(), RelationDuProprietaire
│   ├── pagination.py, validators.py
├── apps/
│   ├── comptes/             # Utilisateur, Profil, authentification JWT, inscription
│   ├── menstruations/       # Menstruation, Flux, CyclePrediction + services de calcul
│   │   ├── calculs.py       #   calculs purs (sans base de données)
│   │   └── services.py      #   règles métier : ajout, modification, suppression, prédiction
│   ├── suivi_quotidien/     # Symptômes et humeurs
│   ├── sopk/                # Suivi SOPK
│   ├── assistant/           # Conversations et messages
│   └── education/           # Catégories et contenus éducatifs
└── docs/                    # documentation (API, conception, spécification)
```

Les règles métier vivent dans les **services** ; les vues et serializers ne font que les appeler.

## Configuration

Variables d'environnement (valeurs de développement par défaut) :

| Variable | Rôle | Défaut |
| --- | --- | --- |
| `DJANGO_SECRET_KEY` | Clé secrète | `dev-only-change-me` — **à changer en production** |
| `DJANGO_DEBUG` | `1` = mode debug | `1` |
| `DJANGO_ALLOWED_HOSTS` | Hôtes autorisés, séparés par des virgules | `localhost,127.0.0.1` |
| `DJANGO_EMAIL_BACKEND` | Backend d'envoi d'emails | affichage en console |
| `DJANGO_DEFAULT_FROM_EMAIL` | Expéditeur des emails | `no-reply@sopk-cycle.local` |
| `DATABASE_URL` | URL PostgreSQL (production) | SQLite locale `db.sqlite3` |
| `DJANGO_CORS_ALLOWED_ORIGINS` | Origines du frontend autorisées, séparées par des virgules | aucune |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Origines HTTPS de confiance pour le CSRF (ex. `https://mon-api.onrender.com`) | aucune |
| `DJANGO_EMAIL_HOST`, `DJANGO_EMAIL_PORT`, `DJANGO_EMAIL_HOST_USER`, `DJANGO_EMAIL_HOST_PASSWORD`, `DJANGO_EMAIL_USE_TLS` | Serveur SMTP (avec `DJANGO_EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend`) | vide, port 587, TLS actif |
| `DJANGO_SUPERUSER_EMAIL`, `DJANGO_SUPERUSER_PASSWORD` | Compte super admin créé au déploiement par `build.sh` | aucun |

Autres réglages dans `config/settings.py` : durée de vie des jetons (`SIMPLE_JWT`), du code de réinitialisation (`CODE_REINITIALISATION_DUREE`), limites de tentatives (`DEFAULT_THROTTLE_RATES`). La base est SQLite en développement et PostgreSQL dès que `DATABASE_URL` est défini.

> ⚠️ Avant une mise en production : `DEBUG=0`, vraie clé secrète, base PostgreSQL, serveur d'emails réel, HTTPS.

### Déploiement sur Render

Le dépôt contient `build.sh` et `render.yaml`. Le guide pas à pas (base PostgreSQL, Web Service, variables d'environnement, limites du plan gratuit) est dans **[DEPLOIEMENT_RENDER.md](DEPLOIEMENT_RENDER.md)**.

## Tests

```bash
python manage.py test                 # tout
python manage.py test apps.menstruations
python manage.py test apps.comptes
```

Les tests couvrent les calculs et la prédiction (dont l'exemple chiffré du document de conception), les règles des menstruations, l'authentification, l'isolation des données entre utilisatrices et les droits par rôle.

## Feuille de route

**Prochaines étapes**

1. Aligner les routes et réponses sur la [spécification](docs/specification-api.md) (`/menstruations/{id}/flux/`, `/predictions/courante/`, `/catalogues/...`, `/contenus/`, `/sopk/`…).
2. Enregistrements quotidiens : un seul par jour et par élément (mise à jour de l'intensité), refus des éléments de catalogue inactifs, dates non futures.
3. Contenus : recherche par `ContenuSearchService`, `CATEGORIE_NON_VIDE`.
4. Statistiques, calendrier, réponse de l'IA dans l'assistant.
5. Contenu initial des catalogues (symptômes, humeurs, manifestations SOPK).

**Limite connue** : l'administration Django écrit directement en base et contourne les services ; l'utiliser en lecture pour les menstruations.
