# Versions des outils du poste

Relevé du 10/12/2026 sur le poste du formateur (Windows 11, WSL 3.0.5, Ubuntu 22.04.3 LTS). Rien n'a été installé.

L'environnement de travail retenu est **Ubuntu sous WSL2** : Ansible ne tourne pas nativement sur Windows.

## Outils demandés

| Outil | Ubuntu (WSL2) | Windows | À faire dans Ubuntu | Premier ticket concerné |
|---|---|---|---|---|
| Git | 2.34.1 | 2.44.0 | Rien | LAB-001 |
| pre-commit | 4.6.2, installé le 11/12/2026 | Absent | Rien | LAB-001 |
| gitleaks | 8.30.1, installé le 11/12/2026 (somme SHA-256 vérifiée) | Absent | Rien | LAB-001 |
| Python | 3.10.12 (système) ; 3.12.16 installé par uv le 13/12/2026 | 3.12.0 | Rien : uv fournit la version du projet | APP-001 |
| Docker | Binaire Windows seulement | Client 29.5.3, moteur arrêté | Démarrer Docker Desktop et vérifier l'intégration avec Ubuntu | APP-001 (tests sur PostgreSQL) |
| Go | 1.27.5, installé le 13/12/2026 dans `~/.local/go` (somme SHA-256 vérifiée) | Absent | Rien | APP-004 |
| Terraform | 1.15.9 | Absent | Rien | ID-002 |
| Azure CLI | Binaire Windows seulement | 2.87.0 | Installer, ou utiliser celui de Windows | ID-002 |
| tflint | Absent | Absent | Installer | ID-002 |
| Checkov | Non installé : lancé dans son conteneur `bridgecrew/checkov:3.4.15` (épinglé par digest) | Absent | Rien (comme Trivy) | CI-002 |
| AWS CLI | 2.36.40 | 2.39.3 | Rien | ID-004 |
| Ansible | core 2.17.14 | Absent | Vérifier que cette branche est encore maintenue | LAB-002 (contrôle du poste) |
| kubectl | Absent | 1.34.1 | Installer ; rester à une version mineure près du cluster | LAB-002 (contrôle du poste) |
| Trivy | Non installé : lancé dans son conteneur `aquasec/trivy:0.77.0` (épinglé par digest) | Absent | Rien (décision D4 d'APP-006) | APP-006 |
| kubeconform | Absent | Absent | Installer | K8S-001 |

## Outils complémentaires

| Outil | Ubuntu (WSL2) | Windows | Usage |
|---|---|---|---|
| Session Manager plugin | 1.2.896.0 | Absent | Sessions sur les instances (ID-004) |
| Client SSH | OpenSSH 8.9p1 | OpenSSH 9.6p1 | Accès au bastion (LAB-002) |
| GNU Make | 4.3 | Absent | `make lab-destroy` (TF-008) |
| ansible-lint, Molecule | Absents | Non relevés | Rôles Ansible (ANS-001 et suivants) |
| GitHub CLI | Non relevé | 2.102.0 | Pull Requests |
| uv | 0.13.15, installé le 13/12/2026 dans `~/.local/bin` (somme SHA-256 vérifiée) | Absent | Python 3.12 et dépendances verrouillées de l'API (APP-001) |
| ruff, Bandit | Installés par uv dans l'environnement du projet (versions de `uv.lock`) | Absents | Qualité et sécurité du code Python |
| Semgrep | Non installé : lancé dans son conteneur `semgrep/semgrep:1.189.0` (épinglé par digest) | Absent | Analyse statique du code et des workflows (CI-002) |
| golangci-lint | 2.16.0, installé le 13/12/2026 dans `~/.local/bin` (somme SHA-256 vérifiée) | Absent | Lint Go (APP-004) |
| govulncheck | v1.11.0, installé le 13/12/2026 par `go install` | Absent | Vulnérabilités connues des dépendances Go (APP-004) |
| Hadolint | Non installé : lancé dans son conteneur `hadolint/hadolint:v2.16.1` (épinglé par digest) | Absent | Lint des Dockerfiles (APP-006) |
| k3d | Non relevé | Non relevé | Cluster éphémère dans le runner GitHub Actions (CI-003), images chargées par `k3d image import` avant l'envoi sur ECR ; version à épingler au ticket |
| Outil de connexion SAML en ligne de commande (type saml2aws) | Non relevé | Non relevé | Connexion à AWS par Entra ID ; outil à choisir dans LAB-003 |

## Points d'attention

- Git pour Windows applique `core.autocrlf=true`. Sans `.gitattributes`, les scripts shell peuvent passer en fins de ligne Windows et casser sous Linux : le plan de LAB-001 ajoute ce fichier.
- Les versions épinglées du projet (providers, images, k3s, actions GitHub) s'ajouteront ici, ticket par ticket.

## Versions épinglées du projet

Relevées le 11/12/2026 (dernière version stable publiée). Les actions GitHub sont épinglées par SHA de commit, avec la version en commentaire.

| Élément | Version | Où | Ticket |
|---|---|---|---|
| pre-commit | 4.6.2 (dernière version compatible avec Python 3.10 d'Ubuntu 22.04 ; la 4.7.0 exige un Python plus récent) | Poste, workflow `repo-checks` | LAB-001 |
| Hook gitleaks | v8.30.1 | `.pre-commit-config.yaml`, image `ghcr.io/gitleaks/gitleaks` du workflow (épinglée par digest depuis CI-002) | LAB-001 |
| pre-commit-hooks | v6.0.0 | `.pre-commit-config.yaml` | LAB-001 |
| `actions/checkout` | v7.0.1 (`3d3c42e5aac5ba805825da76410c181273ba90b1`) | `repo-checks.yml` | LAB-001 |
| `actions/setup-python` | v7.1.0 (`6d4fd22b20465ccc0f7354476588e8df7c9ca0e0`) | `repo-checks.yml` | LAB-001 |
| Python du workflow | 3.12 | `repo-checks.yml` | LAB-001 |
| Runner GitHub | `ubuntu-24.04` | `repo-checks.yml` | LAB-001 |
| Python de l'API | 3.12 (`.python-version`, CPython 3.12.16 fourni par uv) | `apps/api-python/` | APP-001 |
| uv | 0.13.15 | Poste | APP-001 |
| FastAPI, uvicorn | 0.168.0, 0.56.0 | `apps/api-python/pyproject.toml` et `uv.lock` (sommes de contrôle) | APP-001 |
| SQLAlchemy, Alembic, psycopg | 2.1.10, 1.20.1, 3.3.10 | idem | APP-001 |
| argon2-cffi, PyJWT, pydantic-settings, email-validator | 25.1.0, 2.15.1, 2.16.4, 2.4.0 | idem | APP-001 |
| pytest, pytest-cov, testcontainers | 9.2.0, 7.1.0, 4.15.0 | idem (groupe `dev`) | APP-001 |
| httpx | 0.29.0 | idem ; dépendance d'exécution depuis APP-005 (envoi au collecteur), auparavant des tests seulement | APP-001, APP-005 |
| ruff, Bandit | 0.17.7, 1.9.4 | idem (groupe `dev`) | APP-001 |
| Image PostgreSQL des tests | `postgres:18.7-alpine3.25` | `apps/api-python/tests/conftest.py` | APP-001 |
| prometheus-client (Python) | 0.26.0 | `apps/api-python/pyproject.toml` et `uv.lock` | APP-003 |
| redis-py | 8.1.0 | `apps/api-python/pyproject.toml` et `uv.lock` | APP-008 |
| Image Redis des tests | `redis:8.12.2-alpine3.23` | `apps/api-python/tests/conftest.py` | APP-008 |
| Image de `promtool` (tests des règles d'alerte) | `prom/prometheus:v3.17.0` | `apps/api-python/monitoring/alerts_test.yml` | APP-003 |
| Go du collecteur | `go 1.27` (`go.mod`), compilé avec 1.27.5 | `apps/collector-go/` | APP-004 |
| `prometheus/client_golang` | v1.25.0 | `apps/collector-go/go.mod` et `go.sum` | APP-004 |
| golangci-lint, govulncheck | 2.16.0, v1.11.0 | Poste | APP-004 |
| `astral-sh/setup-uv` | v10.4.2 (`36300bab3f61b84e19f32b6bd26b7897f3c7e951`), uv 0.13.15 | `ci.yml` | CI-001 |
| `actions/setup-go` | v7.1.0 (`d8cbb8045d7f43706b9177cceb36c1f91a6644d5`), Go 1.27.5 | `ci.yml` | CI-001 |
| `golangci/golangci-lint-action` | v9.3.0 (`ba0d7d2ec06a0ea1cb5fa41b2e4a3ab91d21278a`), golangci-lint v2.16.0 | `ci.yml` | CI-001 |
| `hashicorp/setup-terraform` | v4.0.1 (`dfe3c3f87815947d99a8997f908cb6525fc44e9e`), Terraform 1.15.9 | `ci.yml` | CI-001 |
| `terraform-linters/setup-tflint` | v6.3.2 (`6ffdbaa3be476b3431f7275c26966ef32ff60337`), tflint v0.66.0 | `ci.yml` | CI-001 |
| ansible-core, ansible-lint, molecule, molecule-plugins | 2.22.1, 26.11.1, 26.12.0, 26.11.0 | `ci.yml` | CI-001 |
| Image PostgreSQL du service de CI | `postgres:18.7-alpine3.25` | `ci.yml` | CI-001 |
| Image Redis du service de CI | `redis:8.12.2-alpine3.23` | `ci.yml` | APP-008 |
| Image de base de l'API (build et exécution) | `python:3.12.16-slim-trixie@sha256:5b5fe805…` | `apps/api-python/Dockerfile` | APP-006 |
| uv copié dans l'étape build de l'API | `ghcr.io/astral-sh/uv:0.13.15@sha256:9e1afff0…` | `apps/api-python/Dockerfile` | APP-006 |
| Image de build du collecteur | `golang:1.27.5-trixie@sha256:0927a69e…` | `apps/collector-go/Dockerfile` | APP-006 |
| Image d'exécution du collecteur | `gcr.io/distroless/static-debian13:nonroot@sha256:8ce6dd87…` | `apps/collector-go/Dockerfile` | APP-006 |
| Hadolint (conteneur) | `hadolint/hadolint:v2.16.1@sha256:e34c5043…` | `ci.yml` et commandes locales | APP-006 |
| Trivy (conteneur) | `aquasec/trivy:0.77.0@sha256:6c905f47…` | `ci.yml` et commandes locales | APP-006 |
| gitleaks (conteneur) | `ghcr.io/gitleaks/gitleaks:v8.30.1@sha256:c00b6bd0…` | `repo-checks.yml`, job `gates` de `ci.yml` | CI-002 |
| Semgrep (conteneur) | `semgrep/semgrep:1.189.0@sha256:2408c330…` ; règles du registre `p/python`, `p/golang`, `p/dockerfile`, `p/github-actions` (non versionnées, décision D8) | `ci.yml` | CI-002 |
| Checkov (conteneur) | `bridgecrew/checkov:3.4.15@sha256:acd111fb…` | `ci.yml`, `tests/security/gates.sh` | CI-002 |
| Bandit du job `sast` | 1.9.4 (même version que `uv.lock`), installé par `pip` | `ci.yml` | CI-002 |
| `actions/upload-artifact` | v7.0.2 (`cf430e030ddbb5b0abf93d22962f4752f3646cd9`) | `ci.yml`, `repo-checks.yml` | CI-002 |
| Image vulnérable du canari (analysée, jamais lancée) | `debian:10.0-slim@sha256:6571c463…` (17 CVE critiques au 14/12/2026) | `tests/security/gates.sh` | CI-002 |
| Images du projet (API, collecteur) | Registre ECR privé en `us-east-1`, dépôts `secureshop-api` et `secureshop-collector` (ADR-24) : tag égal au SHA du commit (tags immuables), référencées par digest (`@sha256:…`) dans les overlays. Les images d'outils tiers de `ghcr.io` (gitleaks, uv) ne changent pas | État Terraform `registry`, `k8s/overlays/` | CI-003 |
| `ecr-credential-provider` (plugin de kubelet) | À épingler au ticket (version compatible avec celle de k3s) : les nœuds tirent les images d'ECR avec le rôle de leur instance | Nœuds k3s (module k8s) | TF-006 |
