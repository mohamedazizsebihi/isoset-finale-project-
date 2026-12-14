# Politique des scans de sécurité

Configuration des scanners de la CI (CI-002). Chaque outil publie son rapport complet en artefact et ne bloque que sur son niveau le plus grave. Le détail et les raisons de chaque choix sont dans le [plan de CI-002](../docs/plans/CI-002-plan.html).

| Outil | Bloque sur | Configuration | Job |
|---|---|---|---|
| gitleaks | Tout secret | [`.gitleaks.toml`](../.gitleaks.toml) | `repo-checks / gitleaks` |
| Bandit | Sévérité `high` | `ci.yml` | `sast` |
| Semgrep | Résultats `ERROR` | `ci.yml` | `sast` |
| Checkov | Tout contrôle en échec | [`checkov.yaml`](checkov.yaml) | `sast` |
| Hadolint | Niveaux `error`, `warning`, `info` | Défaut d'Hadolint | `images` |
| Trivy image | CVE `CRITICAL` | [`trivy-image.yaml`](trivy-image.yaml) | `images` |
| Trivy config | `HIGH` et `CRITICAL` | `ci.yml` | `sast` |

## Ajouter une exception

Une exception s'écrit dans le fichier concerné, avec sa raison, pour rester visible à la relecture :

```dockerfile
# checkov:skip=CKV_DOCKER_2:Kubernetes probes replace HEALTHCHECK, which Kubernetes ignores
```

Elle passe par une Pull Request relue, comme le code. Une alerte critique se corrige ; elle ne se contourne pas.

## Prouver que les scans bloquent

```bash
bash tests/security/gates.sh
```

Le script présente aux scanners un faux secret généré à la volée, une image connue pour ses CVE critiques et un Dockerfile qui tourne en root. Chacun doit sortir avec le code 1. Le job `gates` le lance à chaque run. En local, sans la variable `GITLEAKS_IMAGE`, le script utilise le binaire `gitleaks` du poste.
