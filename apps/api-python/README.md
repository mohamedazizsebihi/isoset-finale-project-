# api-python

API de la boutique SecureShop, en FastAPI. Ce dossier contient pour l'instant l'authentification des clients (APP-001) ; le catalogue et les commandes viendront avec APP-002.

## Endpoints

| Méthode et chemin | Rôle | Réponses |
|---|---|---|
| `POST /auth/register` | Crée un compte (`email`, `password` de 12 à 128 caractères) | 202, 422 |
| `POST /auth/login` | Renvoie un jeton d'accès valable 15 minutes au plus | 200, 401, 422, 429 |
| `POST /auth/logout` | Révoque tous les jetons de l'utilisateur | 204, 401 |
| `GET /auth/me` | Identité de l'utilisateur du jeton | 200, 401 |

Toutes les réponses de `/auth/*` portent `Cache-Control: no-store`.

## Choix de sécurité

Ils répondent aux menaces M1 à M5 du [modèle de menaces](../../docs/security/threat-model.md).

- **Mots de passe :** hachés avec argon2id (profil RFC 9106 d'argon2-cffi), jamais journalisés ni renvoyés. Les erreurs 422 ne reprennent pas la valeur saisie.
- **Jetons :** JWT HS256 signé par `SECURESHOP_JWT_SECRET` (32 octets au moins). L'algorithme est imposé par le serveur (`none` et les autres sont refusés). Signature, émetteur, audience, expiration et présence de chaque claim sont vérifiés.
- **Révocation :** le jeton contient `token_version`, comparé à la colonne `users.token_version` à chaque requête. `/auth/logout` et un changement de mot de passe l'incrémentent. Elle ne dépend pas de Redis (ADR-21) : l'API n'a même pas de client Redis.
- **Énumération des comptes :** une connexion qui échoue répond toujours 401 `Invalid credentials`. Pour un e-mail inconnu, l'API vérifie quand même un hachage factice, pour que le temps de réponse ne trahisse rien. L'inscription répond 202 avec le même message, que l'adresse soit libre ou déjà prise, et ne modifie jamais un compte existant.
- **Ralentissement progressif (constat 1) :** compteurs d'échecs par e-mail et par IP dans la table `login_throttle` (décision D7), partagée par tous les replicas. Après 5 échecs pour un e-mail, ou 20 pour une IP, chaque nouvel échec bloque la clé pendant 1 s, puis 2 s, 4 s, jusqu'à 15 minutes. Pendant le blocage, l'API répond 429 avec `Retry-After`, même avec le bon mot de passe. Les e-mails inconnus sont ralentis de la même façon. Une connexion réussie remet à zéro le compteur de l'e-mail, pas celui de l'IP. Les compteurs repartent de zéro une heure après le dernier échec. Les clés sont des HMAC : la table ne contient ni e-mail ni IP en clair.
- **Événements :** `LoginSucceeded` et `LoginFailed` sont écrits en JSON dans le journal `secureshop.events`, au format du collecteur (`type`, `occurred_at`), sans donnée personnelle. L'envoi HTTP au collecteur viendra avec APP-005 (décision D8).
- **Changement de mot de passe :** méthode `AuthService.change_password`, testée, sans endpoint pour l'instant (décision D9).

## Configuration

Variables d'environnement, fournies par un Secret Kubernetes (K8S-002). Aucune valeur réelle dans le dépôt.

| Variable | Obligatoire | Défaut | Rôle |
|---|---|---|---|
| `SECURESHOP_DATABASE_URL` | oui | — | `postgresql+psycopg://<utilisateur>:<mot de passe>@<hôte>:5432/<base>` |
| `SECURESHOP_JWT_SECRET` | oui | — | Clé de signature, 32 octets au moins (`openssl rand -base64 48`) |
| `SECURESHOP_JWT_ISSUER` | non | `secureshop-api` | Claim `iss` |
| `SECURESHOP_JWT_AUDIENCE` | non | `secureshop-clients` | Claim `aud` |
| `SECURESHOP_ACCESS_TOKEN_TTL_SECONDS` | non | `900` | Durée de vie des jetons, 900 au plus |
| `SECURESHOP_THROTTLE_*` | non | voir `app/config.py` | Seuils et délais du ralentissement |

**Adresse IP du client :** derrière Nginx et Traefik, uvicorn doit lire `X-Forwarded-For` des seuls proxys de confiance. Sinon, toutes les requêtes semblent venir de Traefik et le ralentissement par IP bloque tout le monde à la fois. Lancement prévu dans le cluster (K8S-001) :

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --proxy-headers --forwarded-allow-ips <CIDR des pods Traefik>
```

## Développement

Sous Ubuntu (WSL2), dans ce dossier. [uv](https://docs.astral.sh/uv/) installe Python 3.12 et les versions exactes de `uv.lock`.

```bash
export UV_PROJECT_ENVIRONMENT=$HOME/.venvs/secureshop-api   # environnement hors de /mnt/c, plus rapide
uv sync --locked
uv run ruff check . && uv run ruff format --check .
uv run pytest --cov --cov-fail-under=70     # démarre un PostgreSQL en conteneur (Docker requis)
uv run bandit -c pyproject.toml -r .
```

Les tests tournent sur un vrai PostgreSQL (`postgres:18.7-alpine3.25`), démarré par testcontainers. Pour en utiliser un autre (service du CI), définir `TEST_DATABASE_URL`. Le schéma est créé par les migrations Alembic, et un test vérifie `downgrade` puis `upgrade`.

```bash
uv run alembic upgrade head      # avec SECURESHOP_DATABASE_URL défini
```

## Limites connues

- Pas de vérification de l'adresse e-mail à l'inscription : c'est hors périmètre du projet.
- Une rafale répartie sur de nombreuses IP et de nombreux comptes reste possible. La défense en profondeur passe par le rate limiting de Nginx et de Cloudflare (ANS-007, TF-007) et par l'alerte sur un pic de `LoginFailed` (K8S-006).
- La table `login_throttle` n'est pas purgée automatiquement : une tâche de nettoyage des lignes de plus d'une heure est à prévoir avec K8S-001.
