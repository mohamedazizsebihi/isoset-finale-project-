# api-python

API de la boutique SecureShop, en FastAPI : authentification des clients (APP-001), catalogue et commandes (APP-002).

## Endpoints

| Méthode et chemin | Rôle | Réponses |
|---|---|---|
| `POST /auth/register` | Crée un compte (`email`, `password` de 12 à 128 caractères) | 202, 422 |
| `POST /auth/login` | Renvoie un jeton d'accès valable 15 minutes au plus | 200, 401, 422, 429 |
| `POST /auth/logout` | Révoque tous les jetons de l'utilisateur | 204, 401 |
| `GET /auth/me` | Identité de l'utilisateur du jeton | 200, 401 |
| `GET /products` | Catalogue public, paginé (`limit` de 1 à 100, `offset`) | 200, 422 |
| `GET /products/{id}` | Fiche d'un produit | 200, 404, 422 |
| `POST /products` | Crée un produit : rôles `catalog-manager` ou `admin` (refusé à tous jusqu'à ID-008) | 201, 401, 403, 422 |
| `PUT /products/{id}` | Remplace un produit : mêmes rôles | 200, 401, 403, 404, 422 |
| `POST /orders` | Passe une commande (`items` : `product_id` et `quantity`) | 201, 401, 404, 409, 422 |
| `GET /orders` | Commandes de l'utilisateur, les plus récentes d'abord | 200, 401, 422 |
| `GET /orders/{id}` | Une commande de l'utilisateur | 200, 401, 404, 422 |

`/auth/*`, `/orders*` et toute requête qui porte un en-tête `Authorization` répondent avec `Cache-Control: no-store`. Le catalogue public répond avec `Cache-Control: public, max-age=60`. Les montants sont des chaînes décimales (`"19.90"`), jamais des nombres à virgule flottante.

## Choix de sécurité

Ils répondent aux menaces M1 à M5 du [modèle de menaces](../../docs/security/threat-model.md).

- **Mots de passe :** hachés avec argon2id (profil RFC 9106 d'argon2-cffi), jamais journalisés ni renvoyés. Les erreurs 422 ne reprennent pas la valeur saisie.
- **Jetons :** JWT HS256 signé par `SECURESHOP_JWT_SECRET` (32 octets au moins). L'algorithme est imposé par le serveur (`none` et les autres sont refusés). Signature, émetteur, audience, expiration et présence de chaque claim sont vérifiés.
- **Révocation :** le jeton contient `token_version`, comparé à la colonne `users.token_version` à chaque requête. `/auth/logout` et un changement de mot de passe l'incrémentent. Elle ne dépend pas de Redis (ADR-21) : l'API n'a même pas de client Redis.
- **Énumération des comptes :** une connexion qui échoue répond toujours 401 `Invalid credentials`. Pour un e-mail inconnu, l'API vérifie quand même un hachage factice, pour que le temps de réponse ne trahisse rien. L'inscription répond 202 avec le même message, que l'adresse soit libre ou déjà prise, et ne modifie jamais un compte existant.
- **Ralentissement progressif (constat 1) :** compteurs d'échecs par e-mail et par IP dans la table `login_throttle` (décision D7), partagée par tous les replicas. Après 5 échecs pour un e-mail, ou 20 pour une IP, chaque nouvel échec bloque la clé pendant 1 s, puis 2 s, 4 s, jusqu'à 15 minutes. Pendant le blocage, l'API répond 429 avec `Retry-After`, même avec le bon mot de passe. Les e-mails inconnus sont ralentis de la même façon. Une connexion réussie remet à zéro le compteur de l'e-mail, pas celui de l'IP. Les compteurs repartent de zéro une heure après le dernier échec. Les clés sont des HMAC : la table ne contient ni e-mail ni IP en clair.
- **Événements :** `LoginSucceeded` et `LoginFailed` sont écrits en JSON dans le journal `secureshop.events`, au format du collecteur (`type`, `occurred_at`), sans donnée personnelle. L'envoi HTTP au collecteur viendra avec APP-005 (décision D8).
- **Changement de mot de passe :** méthode `AuthService.change_password`, testée, sans endpoint pour l'instant (décision D9).

Catalogue et commandes (APP-002), menaces M6 à M8 :

- **Commandes d'autrui (M7) :** le propriétaire fait partie de chaque requête SQL (`WHERE id = … AND user_id = …`). La commande d'un autre client répond 404, comme une commande inexistante : l'API ne confirme même pas qu'elle existe.
- **Injection SQL (M6) :** toutes les requêtes passent par l'ORM de SQLAlchemy, avec des paramètres liés. ruff (règle S608) et Bandit (B608) refusent une requête construite par concaténation. Les identifiants sont validés comme UUID avant toute requête.
- **Prix et total :** le client n'envoie que des produits et des quantités ; tout autre champ est refusé (422). Le prix unitaire est lu en base et figé dans la ligne de commande, et le total est calculé par le serveur.
- **Stock :** chaque ligne réserve son stock par un seul ordre `UPDATE … SET stock = stock - q WHERE stock >= q`, donc sans survente entre deux commandes simultanées. Les lignes sont traitées dans l'ordre des identifiants (pas d'interblocage) et la commande est annulée en entier si une ligne échoue : 409 pour un stock insuffisant, 404 pour un produit inconnu.
- **Limites :** 50 lignes par commande, 100 exemplaires par produit, un produit par ligne ; pagination limitée à 100 éléments.
- **Écriture du catalogue (décision D10) :** réservée aux rôles applicatifs `catalog-manager` et `admin` d'Entra ID. Tant qu'ID-008 n'a pas branché la validation de ces jetons (`app/staff.py`), toute écriture est refusée (401), y compris avec un jeton client. Les tests simulent les rôles pour vérifier le contrôle (403 pour `support`).
- **Cycle de vie :** `Order.transition_to` applique les transitions de la figure 15 de l'architecture (`PENDING` → `PAID` ou `CANCELLED`, `PAID` → `SHIPPED` ou `CANCELLED`). Aucun endpoint ne change encore le statut : le paiement est hors périmètre.
- **Événements :** `OrderCreated` est émis après la validation de la commande, sans donnée personnelle.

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
uv run python -m app.seed        # catalogue de démonstration fictif (10 produits), rejouable sans doublon
```

Les migrations : `0001` crée `users` et `login_throttle`, `0002` crée `products`, `orders` et `order_items`, avec des contraintes `CHECK` (prix positif, stock et total non négatifs, quantité positive, statut connu). Les tests vérifient `downgrade` puis `upgrade` des deux.

## Limites connues

- Pas de vérification de l'adresse e-mail à l'inscription : c'est hors périmètre du projet.
- Une rafale répartie sur de nombreuses IP et de nombreux comptes reste possible. La défense en profondeur passe par le rate limiting de Nginx et de Cloudflare (ANS-007, TF-007) et par l'alerte sur un pic de `LoginFailed` (K8S-006).
- La table `login_throttle` n'est pas purgée automatiquement : une tâche de nettoyage des lignes de plus d'une heure est à prévoir avec K8S-001.
- Le support et les administrateurs ne lisent pas encore les commandes des clients : il leur faut le jeton Entra ID d'ID-008.
- Le catalogue public peut être servi avec 60 secondes de retard par un cache partagé, stock compris. Le stock réel est toujours vérifié à la commande. Le cache Redis (cache-aside) viendra avec APP-008.
- Une commande `PENDING` jamais payée garde son stock réservé : l'expiration des commandes (figure 15) est à prévoir avec le paiement simulé.
