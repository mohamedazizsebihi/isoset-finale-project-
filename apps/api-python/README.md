# api-python

API de la boutique SecureShop, en FastAPI : authentification des clients (APP-001), catalogue et commandes (APP-002), sondes de santé et métriques (APP-003).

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
| `GET /healthz` | Sonde liveness : le processus répond | 200 |
| `GET /readyz` | Sonde readiness : démarrage terminé (ne dépend pas de la base) | 200, 503 |
| `GET /metrics` | Métriques Prometheus, **sur le port 9000 uniquement** | 200 |

`/auth/*`, `/orders*` et toute requête qui porte un en-tête `Authorization` répondent avec `Cache-Control: no-store`. Le catalogue public répond avec `Cache-Control: public, max-age=60`. Les montants sont des chaînes décimales (`"19.90"`), jamais des nombres à virgule flottante.

## Choix de sécurité

Ils répondent aux menaces M1 à M5 du [modèle de menaces](../../docs/security/threat-model.md).

- **Mots de passe :** hachés avec argon2id (profil RFC 9106 d'argon2-cffi), jamais journalisés ni renvoyés. Les erreurs 422 ne reprennent pas la valeur saisie.
- **Jetons :** JWT HS256 signé par `SECURESHOP_JWT_SECRET` (32 octets au moins). L'algorithme est imposé par le serveur (`none` et les autres sont refusés). Signature, émetteur, audience, expiration et présence de chaque claim sont vérifiés.
- **Révocation :** le jeton contient `token_version`, comparé à la colonne `users.token_version` à chaque requête. `/auth/logout` et un changement de mot de passe l'incrémentent. Elle ne dépend pas de Redis (ADR-21) : le code d'authentification ne l'utilise jamais ; Redis ne sert qu'au cache du catalogue (APP-008).
- **Énumération des comptes :** une connexion qui échoue répond toujours 401 `Invalid credentials`. Pour un e-mail inconnu, l'API vérifie quand même un hachage factice, pour que le temps de réponse ne trahisse rien. L'inscription répond 202 avec le même message, que l'adresse soit libre ou déjà prise, et ne modifie jamais un compte existant.
- **Ralentissement progressif (constat 1) :** compteurs d'échecs par e-mail et par IP dans la table `login_throttle` (décision D7), partagée par tous les replicas. Après 5 échecs pour un e-mail, ou 20 pour une IP, chaque nouvel échec bloque la clé pendant 1 s, puis 2 s, 4 s, jusqu'à 15 minutes. Pendant le blocage, l'API répond 429 avec `Retry-After`, même avec le bon mot de passe. Les e-mails inconnus sont ralentis de la même façon. Une connexion réussie remet à zéro le compteur de l'e-mail, pas celui de l'IP. Les compteurs repartent de zéro une heure après le dernier échec. Les clés sont des HMAC : la table ne contient ni e-mail ni IP en clair.
- **Événements :** `LoginSucceeded`, `LoginFailed` et `OrderCreated` sont écrits en JSON dans le journal `secureshop.events`, au format du collecteur (`type`, `occurred_at`), sans donnée personnelle, puis envoyés au collecteur (APP-005, voir plus bas).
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

## Sondes et métriques (APP-003)

Le plan détaillé, rédigé comme un cours, est dans [`docs/plans/APP-003-plan.html`](../../docs/plans/APP-003-plan.html).

- **`/healthz` (liveness) :** répond 200 dès que le processus tourne, sans rien vérifier d'extérieur. Kubernetes redémarre le conteneur si elle échoue ; redémarrer l'API ne réparerait pas la base.
- **`/readyz` (readiness) :** 503 tant que le démarrage n'est pas terminé (configuration chargée, serveur de métriques à l'écoute), 200 ensuite, 503 de nouveau pendant l'arrêt.
- **Panne de la base :** `/readyz` reste à 200. Tous les pods partagent la même base : s'il la vérifiait, ils quitteraient tous le Service en même temps et le site entier tomberait (panne en cascade, revue technique I15). Les routes qui lisent la base répondent 503 avec `Retry-After: 5` après 2 secondes au plus, et la panne se voit dans `api_db_up` et l'alerte `ApiDatabaseDown`. Testé par `tests/test_health.py`.
- **Sondes asynchrones :** elles tournent sur la boucle d'événements, pas dans le pool de threads. Pendant une panne de base, ce pool se remplit de requêtes qui attendent une connexion ; une sonde synchrone attendrait derrière elles et ferait redémarrer le pod pour rien.
- **`/metrics` sur un port séparé (9000) :** le port 8000 ne le sert pas (404). Le Service visé par l'ingress ne publiera que le port 8000 (K8S-001, K8S-003) : `/metrics` est injoignable depuis Internet par construction. La NetworkPolicy (K8S-004) et le WAF (ANS-007) ajoutent deux barrières.

| Métrique | Type | Labels |
|---|---|---|
| `api_http_requests_total` | counter | `method`, `route`, `status` |
| `api_http_request_duration_seconds` | histogram (5 ms à 2,5 s) | `method`, `route` |
| `api_db_up` | gauge, mesurée par un `SELECT 1` à chaque scrape | — |
| `process_*`, `python_*` | fournies par prometheus-client | — |

Le label `route` est le modèle de la route (`/orders/{order_id}`), jamais le chemin reçu : toute 404 est comptée sous `unmatched` et toute méthode inconnue sous `other`. Un scanner ne peut donc pas créer de nouvelles séries, et aucun identifiant ni aucune donnée personnelle n'apparaît dans les métriques. Les sondes ne sont pas comptées.

Les règles d'alerte (`ApiDatabaseDown`, `ApiMetricsMissing`, `ApiHighErrorRate`) sont dans [`monitoring/alerts.yml`](monitoring/alerts.yml) ; K8S-006 les chargera dans Prometheus. Procédure de réponse : [runbook](../../docs/runbooks/api-base-indisponible.md).

## Cache Redis (APP-008)

Le catalogue public (`GET /products`, `GET /products/{id}`) est mis en cache dans Redis selon le schéma cache-aside : l'API lit Redis, sinon PostgreSQL, puis remplit Redis. Le cours et les décisions D1 à D6 sont dans le [plan d'APP-008](../../docs/plans/APP-008-plan.html).

- **Facultatif :** sans `SECURESHOP_REDIS_URL`, le cache est désactivé et l'API lit PostgreSQL, comme avant.
- **Clés :** `products:list:v1:g{génération}:{limit}:{offset}` pour une page, `product:v1:{id}` pour un produit, durée de vie de 120 s.
- **Invalidation :** après chaque création ou modification validée en base, l'API incrémente `products:list:v1:gen`, ce qui rend toutes les pages invisibles d'un coup (sans `KEYS`), et supprime la clé du produit. Une commande n'invalide rien : le stock affiché peut avoir 120 s de retard, et le vrai contrôle reste l'`UPDATE … WHERE stock >= q`.
- **Redis en panne :** délai de 100 ms, aucune nouvelle tentative, toute erreur traitée comme une absence ; après une erreur, Redis est ignoré 5 s (coupe-circuit). L'API répond normalement, depuis PostgreSQL.
- **Rien de personnel :** seul le catalogue entre dans Redis ; ni commande, ni compte, ni jeton. Chaque valeur lue est revalidée par Pydantic : une valeur corrompue est ignorée.
- **Clés bornées :** seules les pages de 20, 50 ou 100 produits, dans les 10 premières, sont mises en cache (30 clés de liste au plus) ; jamais une réponse 404.
- **Métriques :** `cache_hits_total{entity}`, `cache_misses_total{entity}` (`product_list`, `product`) et `cache_errors_total{operation}` (`get`, `set`, `invalidate`, `decode`), sur le port 9000.

## Envoi des événements au collecteur (APP-005)

L'API envoie chaque événement à `POST {SECURESHOP_COLLECTOR_URL}/events`, sans jamais faire attendre la requête. Le cours et les décisions D1 à D7 sont dans le [plan d'APP-005](../../docs/plans/APP-005-plan.html).

- **Facultatif :** sans `SECURESHOP_COLLECTOR_URL`, les événements ne vont qu'au journal structuré, comme avant. Seuls `http` et `https` sont acceptés : une autre URL arrête le pod au démarrage.
- **Non bloquant :** la requête dépose l'événement dans une file en mémoire bornée (1 000) et répond ; un seul thread l'envoie, avec un délai de 0,5 s. Un collecteur arrêté, lent ou qui refuse ne change rien pour le client.
- **Au mieux :** pas de nouvel essai. File pleine : l'événement est abandonné. Il reste dans le journal structuré, et chaque perte est comptée. Un seul avertissement par panne dans le journal, puis `collector reachable again` au retour.
- **Arrêt du pod :** la file est vidée pendant 2 s au plus.
- **Métrique :** `api_events_total{type, outcome}`, avec `outcome` parmi `sent`, `failed` et `dropped`, sur le port 9000. Une hausse de `failed` ou de `dropped` signale une panne du collecteur (alerte prévue avec K8S-006, menace M35).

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
| `SECURESHOP_METRICS_PORT` | non | `9000` | Port du serveur de métriques, distinct du port de l'API |
| `SECURESHOP_METRICS_HOST` | non | `0.0.0.0` | Adresse d'écoute du serveur de métriques |
| `SECURESHOP_DB_CONNECT_TIMEOUT_SECONDS` | non | `2` | Délai de connexion à PostgreSQL, au-delà duquel l'API répond 503 |
| `SECURESHOP_REDIS_URL` | non | — | `redis://<utilisateur>:<mot de passe>@<hôte>:6379/0` ; absent : cache désactivé |
| `SECURESHOP_CACHE_TTL_SECONDS` | non | `120` | Durée de vie des entrées du cache, de 1 à 300 s |
| `SECURESHOP_REDIS_TIMEOUT_SECONDS` | non | `0.1` | Délai de connexion et de commande vers Redis |
| `SECURESHOP_COLLECTOR_URL` | non | — | `http://collector:8081` (Service du collecteur, K8S-001) ; absent : événements dans le journal seulement |
| `SECURESHOP_COLLECTOR_TIMEOUT_SECONDS` | non | `0.5` | Délai d'un envoi au collecteur, 5 s au plus ; il ne retient que le thread d'envoi |
| `SECURESHOP_EVENT_QUEUE_SIZE` | non | `1000` | Taille de la file des événements en attente d'envoi |

**Adresse IP du client :** derrière Nginx et Traefik, uvicorn doit lire `X-Forwarded-For` des seuls proxys de confiance. Sinon, toutes les requêtes semblent venir de Traefik et le ralentissement par IP bloque tout le monde à la fois. Lancement prévu dans le cluster (K8S-001) :

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --proxy-headers --forwarded-allow-ips <CIDR des pods Traefik>
```

**Un seul processus par pod :** pas d'option `--workers`. Avec plusieurs processus, chacun aurait ses propres compteurs et Prometheus n'en lirait qu'un au hasard. On passe à l'échelle par le nombre de pods (HPA, K8S-006).

## Développement

Sous Ubuntu (WSL2), dans ce dossier. [uv](https://docs.astral.sh/uv/) installe Python 3.12 et les versions exactes de `uv.lock`.

```bash
export UV_PROJECT_ENVIRONMENT=$HOME/.venvs/secureshop-api   # environnement hors de /mnt/c, plus rapide
uv sync --locked
uv run ruff check . && uv run ruff format --check .
uv run pytest --cov --cov-fail-under=70     # démarre PostgreSQL et Redis en conteneur (Docker requis)
uv run bandit -c pyproject.toml -r .
# règles d'alerte : validation et tests, avec promtool dans un conteneur
docker run --rm -v "$PWD/monitoring:/rules:ro" -w /rules --entrypoint promtool prom/prometheus:v3.17.0 check rules alerts.yml
docker run --rm -v "$PWD/monitoring:/rules:ro" -w /rules --entrypoint promtool prom/prometheus:v3.17.0 test rules alerts_test.yml
```

Les tests tournent sur un vrai PostgreSQL (`postgres:18.7-alpine3.25`), démarré par testcontainers. Pour en utiliser un autre (service du CI), définir `TEST_DATABASE_URL`. Les tests du cache utilisent de même un vrai Redis (`redis:8.12.2-alpine3.23`), ou celui de `TEST_REDIS_URL`. Le test d'intégration des événements construit l'image du collecteur depuis `../collector-go/Dockerfile`, ou utilise celui de `TEST_COLLECTOR_URL`. Le schéma est créé par les migrations Alembic, et un test vérifie `downgrade` puis `upgrade`.

```bash
uv run alembic upgrade head      # avec SECURESHOP_DATABASE_URL défini
uv run python -m app.seed        # catalogue de démonstration fictif (10 produits), rejouable sans doublon
```

Les migrations : `0001` crée `users` et `login_throttle`, `0002` crée `products`, `orders` et `order_items`, avec des contraintes `CHECK` (prix positif, stock et total non négatifs, quantité positive, statut connu). Les tests vérifient `downgrade` puis `upgrade` des deux.

## Image Docker (APP-006)

Construite en deux étapes depuis [Dockerfile](Dockerfile) : `uv` installe les dépendances verrouillées dans une étape jetée, et l'image finale ne reçoit que l'environnement virtuel et le code. Le plan et le cours sont dans le [plan d'APP-006](../../docs/plans/APP-006-plan.html).

- Base `python:3.12.16-slim-trixie`, épinglée par digest ; `pip` retiré de l'image finale.
- Utilisateur `10001:10001`, sans shell ; le code appartient à root et n'est pas modifiable par l'application.
- Fonctionne avec un système de fichiers en lecture seule (bytecode compilé au build), sans capacités Linux.
- Ports 8000 (API) et 9000 (métriques). `uvicorn` sans en-tête `Server`.
- Les migrations utilisent la même image : `docker run --entrypoint alembic <image> upgrade head`.
- Le contexte de build est une liste blanche ([.dockerignore](.dockerignore)) : aucun `.env` ni cache local ne peut entrer dans l'image.

```bash
docker build -t secureshop-api:local .
docker run --rm -i hadolint/hadolint:v2.16.1 hadolint - < Dockerfile
bash ../../tests/images/smoke.sh secureshop-api:local secureshop-collector:local   # depuis ce dossier
```

## Limites connues

- Pas de vérification de l'adresse e-mail à l'inscription : c'est hors périmètre du projet.
- Une rafale répartie sur de nombreuses IP et de nombreux comptes reste possible. La défense en profondeur passe par le rate limiting de Nginx et de Cloudflare (ANS-007, TF-007) et par l'alerte sur un pic de `LoginFailed` (K8S-006).
- La table `login_throttle` n'est pas purgée automatiquement : une tâche de nettoyage des lignes de plus d'une heure est à prévoir avec K8S-001.
- Le support et les administrateurs ne lisent pas encore les commandes des clients : il leur faut le jeton Entra ID d'ID-008.
- Le catalogue public peut être servi avec du retard, stock compris : 60 s au plus par le cache partagé (Cloudflare, Nginx), 120 s au plus par Redis. Le stock réel est toujours vérifié à la commande.
- Si Redis est injoignable au moment d'une modification du catalogue, l'invalidation est perdue : l'ancienne valeur reste servie jusqu'à la fin de sa durée de vie (120 s), et l'erreur est comptée dans `cache_errors_total{operation="invalidate"}`.
- Les événements sont livrés au mieux : ceux encore en file quand le pod est tué brutalement sont perdus (ils restent dans le journal structuré). Une livraison garantie demanderait une file durable ou une table « outbox ».
- Une commande `PENDING` jamais payée garde son stock réservé : l'expiration des commandes (figure 15) est à prévoir avec le paiement simulé.
