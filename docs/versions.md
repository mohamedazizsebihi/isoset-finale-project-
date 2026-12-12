# Versions des outils du poste

Relevé du 10/12/2026 sur le poste du formateur (Windows 11, WSL 3.0.5, Ubuntu 22.04.3 LTS). Rien n'a été installé.

L'environnement de travail retenu est **Ubuntu sous WSL2** : Ansible ne tourne pas nativement sur Windows.

## Outils demandés

| Outil | Ubuntu (WSL2) | Windows | À faire dans Ubuntu | Premier ticket concerné |
|---|---|---|---|---|
| Git | 2.34.1 | 2.44.0 | Rien | LAB-001 |
| pre-commit | 4.6.2, installé le 11/12/2026 | Absent | Rien | LAB-001 |
| gitleaks | 8.30.1, installé le 11/12/2026 (somme SHA-256 vérifiée) | Absent | Rien | LAB-001 |
| Python | 3.10.12 | 3.12.0 | Choisir la version du projet (3.12 proposée) | APP-001 |
| Docker | Binaire Windows seulement | Client 29.5.3, moteur arrêté | Démarrer Docker Desktop et vérifier l'intégration avec Ubuntu | APP-001 (tests sur PostgreSQL) |
| Go | Absent | Absent | Installer | APP-004 |
| Terraform | 1.15.9 | Absent | Rien | ID-002 |
| Azure CLI | Binaire Windows seulement | 2.87.0 | Installer, ou utiliser celui de Windows | ID-002 |
| tflint | Absent | Absent | Installer | ID-002 |
| Checkov | Absent | Absent | Installer | ID-002 |
| AWS CLI | 2.36.40 | 2.39.3 | Rien | ID-004 |
| Ansible | core 2.17.14 | Absent | Vérifier que cette branche est encore maintenue | LAB-002 (contrôle du poste) |
| kubectl | Absent | 1.34.1 | Installer ; rester à une version mineure près du cluster | LAB-002 (contrôle du poste) |
| Trivy | Absent | Absent | Installer | APP-006 |
| kubeconform | Absent | Absent | Installer | K8S-001 |

## Outils complémentaires

| Outil | Ubuntu (WSL2) | Windows | Usage |
|---|---|---|---|
| Session Manager plugin | 1.2.896.0 | Absent | Sessions sur les instances (ID-004) |
| Client SSH | OpenSSH 8.9p1 | OpenSSH 9.6p1 | Accès au bastion (LAB-002) |
| GNU Make | 4.3 | Absent | `make lab-destroy` (TF-008) |
| ansible-lint, Molecule | Absents | Non relevés | Rôles Ansible (ANS-001 et suivants) |
| GitHub CLI | Non relevé | 2.102.0 | Pull Requests |
| ruff, Bandit, Semgrep | Non relevés | Absents | Qualité et sécurité du code Python |
| golangci-lint, Hadolint | Non relevés | Absents | Lint Go et Dockerfiles |
| k3d | Non relevé | Non relevé | Cluster éphémère dans le runner GitHub Actions (CI-003) ; version à épingler au ticket |
| Outil de connexion SAML en ligne de commande (type saml2aws) | Non relevé | Non relevé | Connexion à AWS par Entra ID ; outil à choisir dans LAB-003 |

## Points d'attention

- Git pour Windows applique `core.autocrlf=true`. Sans `.gitattributes`, les scripts shell peuvent passer en fins de ligne Windows et casser sous Linux : le plan de LAB-001 ajoute ce fichier.
- Les versions épinglées du projet (providers, images, k3s, actions GitHub) s'ajouteront ici, ticket par ticket.

## Versions épinglées du projet

Relevées le 11/12/2026 (dernière version stable publiée). Les actions GitHub sont épinglées par SHA de commit, avec la version en commentaire.

| Élément | Version | Où | Ticket |
|---|---|---|---|
| pre-commit | 4.6.2 (dernière version compatible avec Python 3.10 d'Ubuntu 22.04 ; la 4.7.0 exige un Python plus récent) | Poste, workflow `repo-checks` | LAB-001 |
| Hook gitleaks | v8.30.1 | `.pre-commit-config.yaml`, image `ghcr.io/gitleaks/gitleaks` du workflow | LAB-001 |
| pre-commit-hooks | v6.0.0 | `.pre-commit-config.yaml` | LAB-001 |
| `actions/checkout` | v7.0.1 (`3d3c42e5aac5ba805825da76410c181273ba90b1`) | `repo-checks.yml` | LAB-001 |
| `actions/setup-python` | v7.1.0 (`6d4fd22b20465ccc0f7354476588e8df7c9ca0e0`) | `repo-checks.yml` | LAB-001 |
| Python du workflow | 3.12 | `repo-checks.yml` | LAB-001 |
| Runner GitHub | `ubuntu-24.04` | `repo-checks.yml` | LAB-001 |
| `astral-sh/setup-uv` | v10.4.2 (`36300bab3f61b84e19f32b6bd26b7897f3c7e951`), uv 0.13.15 | `ci.yml` | CI-001 |
| `actions/setup-go` | v7.1.0 (`d8cbb8045d7f43706b9177cceb36c1f91a6644d5`), Go 1.27.5 | `ci.yml` | CI-001 |
| `golangci/golangci-lint-action` | v9.3.0 (`ba0d7d2ec06a0ea1cb5fa41b2e4a3ab91d21278a`), golangci-lint v2.16.0 | `ci.yml` | CI-001 |
| `hashicorp/setup-terraform` | v4.0.1 (`dfe3c3f87815947d99a8997f908cb6525fc44e9e`), Terraform 1.15.9 | `ci.yml` | CI-001 |
| `terraform-linters/setup-tflint` | v6.3.2 (`6ffdbaa3be476b3431f7275c26966ef32ff60337`), tflint v0.66.0 | `ci.yml` | CI-001 |
| ansible-core, ansible-lint, molecule, molecule-plugins | 2.22.1, 26.11.1, 26.12.0, 26.11.0 | `ci.yml` | CI-001 |
| Image PostgreSQL du service de CI | `postgres:18.7-alpine3.25` | `ci.yml` | CI-001 |
