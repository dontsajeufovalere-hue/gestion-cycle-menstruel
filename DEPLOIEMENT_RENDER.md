# Déploiement sur Render (plan gratuit)

1. Pousser le projet sur GitHub **avec les dossiers `migrations/`** (ils sont maintenant générés).
2. Render > New > PostgreSQL (plan Free) > copier l'*Internal Database URL*.
3. Render > New > Web Service > dépôt GitHub. Réglages :
   - Runtime : Python 3 — Build Command : `./build.sh` — Start Command : `gunicorn config.wsgi:application`
   - Instance Type : Free
4. Variables d'environnement :

| Variable | Valeur |
| --- | --- |
| `PYTHON_VERSION` | `3.12.3` |
| `DJANGO_DEBUG` | `0` |
| `DJANGO_SECRET_KEY` | longue chaîne aléatoire |
| `DATABASE_URL` | Internal Database URL de Render |
| `DJANGO_CORS_ALLOWED_ORIGINS` | URL du frontend (ex. `https://mon-front.com`) |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | `https://<service>.onrender.com` |
| `DJANGO_SUPERUSER_EMAIL` / `DJANGO_SUPERUSER_PASSWORD` | compte admin (créé au build) |

5. API : `https://<service>.onrender.com/api/v1/` — admin : `/admin/`
