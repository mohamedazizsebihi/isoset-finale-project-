# Versions des outils du poste

Relevé du 10/12/2026 sur le poste du formateur (Windows 11, WSL 3.0.5, Ubuntu 22.04.3 LTS). Rien n'a été installé.

L'environnement de travail retenu est **Ubuntu sous WSL2** : Ansible ne tourne pas nativement sur Windows.

## Outils demandés

| Outil | Ubuntu (WSL2) | Windows | À faire dans Ubuntu | Premier ticket concerné |
|---|---|---|---|---|
| Git | 2.34.1 | 2.44.0 | Rien | LAB-001 |
| pre-commit | Absent | Absent | Installer | LAB-001 |
| gitleaks | Absent | Absent | Installer | LAB-001 |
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

## Points d'attention

- Git pour Windows applique `core.autocrlf=true`. Sans `.gitattributes`, les scripts shell peuvent passer en fins de ligne Windows et casser sous Linux : le plan de LAB-001 ajoute ce fichier.
- Les versions épinglées du projet (providers, images, k3s, actions GitHub) s'ajouteront ici, ticket par ticket.
