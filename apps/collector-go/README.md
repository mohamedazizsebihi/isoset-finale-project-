# collector-go

Service Go `collector` du projet SecureShop (ticket APP-004). Il reçoit des événements applicatifs par HTTP, les valide strictement et les compte dans des métriques Prometheus. Il ne stocke rien : la métrique par type d'événement est l'indicateur de sécurité (Alertmanager alertera sur un pic de `LoginFailed`).

Dans l'architecture, `collector` écoute sur le port 8081, en `ClusterIP` uniquement, et n'est jamais exposé par l'ingress public. `api-python` lui envoie ses événements en HTTP POST asynchrone, au mieux (ticket APP-005).

## Contrat

### `POST /events`

- `Content-Type: application/json` obligatoire (sinon 415).
- Corps limité à 64 Kio (`http.MaxBytesReader`) ; au-delà : 413.
- Le corps est exactement un objet JSON :

```json
{"type": "LoginFailed", "occurred_at": "2026-12-13T10:00:00Z"}
```

| Champ | Règle |
|---|---|
| `type` | obligatoire ; `LoginSucceeded`, `LoginFailed` ou `OrderCreated` (liste autorisée) |
| `occurred_at` | obligatoire ; horodatage RFC 3339 |

Aucune donnée personnelle n'est acceptée ni journalisée (ni e-mail, ni IP). Les champs inconnus, les données après l'objet et le corps vide sont refusés.

| Code | Cas |
|---|---|
| 202 | événement accepté (`{"status":"accepted"}`) |
| 400 | JSON invalide, champ inconnu, données en trop, corps vide, `type` ou `occurred_at` invalide ou absent |
| 405 | méthode autre que POST (en-tête `Allow: POST`) |
| 413 | corps supérieur à 64 Kio |
| 415 | `Content-Type` autre que `application/json` |

### `GET /healthz`

Répond 200 et `ok`.

### `GET /metrics`

Format Prometheus, sur un registre dédié (pas le registre global).

| Métrique | Labels | Rôle |
|---|---|---|
| `collector_events_total` | `type` (`LoginSucceeded`, `LoginFailed`, `OrderCreated`) | événements acceptés ; les trois séries existent dès le démarrage, à 0 |
| `collector_events_rejected_total` | `reason` (`invalid_json`, `invalid_type`, `invalid_timestamp`, `too_large`, `unsupported_media_type`, `method_not_allowed`) | requêtes refusées sur `/events` |

Les valeurs de labels sont fixes : jamais une chaîne fournie par le client.

## Durcissement

- `http.Server` avec `ReadHeaderTimeout`, `ReadTimeout`, `WriteTimeout`, `IdleTimeout` et `MaxHeaderBytes`.
- Journaux JSON structurés (`log/slog`) sur la sortie standard, sans contenu des requêtes.
- Arrêt gracieux sur `SIGINT` et `SIGTERM` (délai de 10 s).
- Dépendances : bibliothèque standard et `github.com/prometheus/client_golang`.

## Lancer

Depuis Ubuntu sous WSL2, dans `apps/collector-go/` :

```bash
COLLECTOR_ADDR=127.0.0.1:8081 go run ./cmd/collector
```

`COLLECTOR_ADDR` vaut `:8081` par défaut.

```bash
curl -i -X POST http://127.0.0.1:8081/events \
  -H 'Content-Type: application/json' \
  -d '{"type":"LoginFailed","occurred_at":"2026-12-13T10:00:00Z"}'
curl -s http://127.0.0.1:8081/metrics | grep collector_
```

## Image Docker (APP-006)

Construite en deux étapes depuis [Dockerfile](Dockerfile) : le binaire statique est compilé dans une image `golang` (1,34 Go), jetée ; l'image finale `gcr.io/distroless/static-debian13:nonroot` (épinglée par digest) ne contient que le binaire, sans shell ni gestionnaire de paquets. Elle pèse 19,9 Mo et Trivy n'y trouve aucune vulnérabilité.

- Utilisateur `65532:65532` (`nonroot` de distroless), numérique pour que Kubernetes vérifie `runAsNonRoot`.
- Fonctionne avec un système de fichiers en lecture seule et sans capacités Linux.
- Port 8081.

```bash
docker build -t secureshop-collector:local .
docker run --rm -i hadolint/hadolint:v2.16.1 hadolint - < Dockerfile
```

Le test de fumée des deux images est [tests/images/smoke.sh](../../tests/images/smoke.sh) ; il tourne aussi dans le job `images` de la CI.

## Tester

```bash
go vet ./...
go test -race -cover ./...
golangci-lint run
govulncheck ./...
```

Les tests utilisent `net/http/httptest` et couvrent chaque type valide, chaque motif de refus (400, 405, 413, 415), `/healthz`, `/metrics` et l'arrêt gracieux.
