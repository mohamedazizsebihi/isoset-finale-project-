# Runbook : API sans base de données, ou en erreur

Alertes concernées, définies dans [`apps/api-python/monitoring/alerts.yml`](../../apps/api-python/monitoring/alerts.yml) (APP-003) :

| Alerte | Gravité | Signification |
|---|---|---|
| `ApiDatabaseDown` | critique | Aucun pod de l'API ne joint PostgreSQL depuis 2 minutes (`max(api_db_up) == 0`). |
| `ApiMetricsMissing` | critique | Prometheus ne lit plus aucune métrique de l'API depuis 5 minutes : pods arrêtés, ou scrape cassé. |
| `ApiHighErrorRate` | avertissement | Plus de 5 % des requêtes finissent en 5xx depuis 5 minutes. |

Les commandes `kubectl` ci-dessous visent le cluster du lab ou de `dev` : c'est le formateur ou un membre du binôme qui les lance, jamais l'agent (AGENTS.md, section 8). `<ns>` est le namespace de l'application (K8S-001).

## Ce que voient les clients pendant une panne de base

- Les pods de l'API **restent prêts** : `/readyz` ne dépend pas de la base, par conception (revue technique I15). Le site répond toujours.
- Les routes qui lisent la base (`/auth/*`, `/orders*`, `/products*`) répondent **503** avec `Retry-After: 5`, après 2 secondes au plus (délai de connexion).
- Après APP-008, le catalogue sera servi depuis le cache Redis tant que ses entrées n'ont pas expiré.

## À ne pas faire

- **Redémarrer les pods de l'API.** Ils ne sont pas en cause : un redémarrage ne répare pas la base et coupe les requêtes en cours.
- **Lier `/readyz` à la base pour « faire remonter » la panne.** Tous les pods quitteraient le Service en même temps et le site entier tomberait (panne en cascade).

## Diagnostic : `ApiDatabaseDown`

1. Vérifier l'état du pod PostgreSQL et ses derniers événements :

   ```bash
   kubectl -n <ns> get pods -l app.kubernetes.io/name=postgres -o wide
   kubectl -n <ns> describe pod postgres-0 | tail -20
   ```

   Résultat attendu si tout va bien : `Running`, `READY 1/1`. Un `CrashLoopBackOff`, un `Pending` ou un `OOMKilled` désigne la cause.

2. Lire les journaux de PostgreSQL :

   ```bash
   kubectl -n <ns> logs postgres-0 --tail=100
   ```

   Chercher : disque plein (`No space left on device`), arrêt sur manque de mémoire, erreur d'authentification après un changement de Secret.

3. Si le pod tourne, vérifier que l'API peut le joindre : un pod en `Running` mais injoignable désigne la NetworkPolicy (K8S-004) ou le Service.

   ```bash
   kubectl -n <ns> get endpoints postgres
   kubectl -n <ns> get networkpolicy
   ```

4. Si le volume est perdu ou corrompu : restaurer la dernière sauvegarde `pg_dump` (toutes les 15 minutes, bucket S3 chiffré ; RPO 15 min, RTO 2 h, voir l'architecture, section PostgreSQL).

L'alerte se résout seule dès que `api_db_up` repasse à 1 sur au moins un pod. Les routes reprennent sans action sur l'API : le pool de connexions vérifie chaque connexion avant usage (`pool_pre_ping`).

## Diagnostic : `ApiMetricsMissing`

1. Les pods de l'API existent-ils et sont-ils prêts ?

   ```bash
   kubectl -n <ns> get pods -l app.kubernetes.io/name=api-python
   ```

2. Si oui, le scrape est cassé : vérifier dans Prometheus (page *Targets*) que la cible de l'API vise le port `metrics` (9000) et qu'aucune NetworkPolicy ne bloque le namespace de Prometheus vers ce port.

## Diagnostic : `ApiHighErrorRate`

1. Si `ApiDatabaseDown` sonne aussi, traiter d'abord la base : les 503 en découlent.
2. Sinon, trouver la route en cause dans Prometheus :

   ```promql
   sum by (route, status) (rate(api_http_requests_total{status=~"5.."}[5m]))
   ```

3. Lire les journaux de l'API sur cette période ; une hausse de 500 juste après un déploiement oriente vers un retour arrière de l'image (digest précédent dans l'overlay).
