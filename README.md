# SecureShop Platform — Projet Phoenix

Solution de référence du projet fil rouge d'une formation DevOps et cybersécurité. SecureShop SAS, entreprise fictive, reconstruit sa boutique en ligne sur AWS après un audit de sécurité : infrastructure en code (Terraform), serveurs durcis (Ansible), Nginx derrière Cloudflare, Kubernetes, sécurité et tests intégrés au pipeline, identités centralisées dans Microsoft Entra ID.

> Le démarrage rapide complet arrivera avec DOC-001. Ce README couvre ce qu'il faut pour contribuer dès maintenant.

## Documentation

| Document | Contenu |
|---|---|
| [Description du projet](<docs/projet/discription de projet.md>) | Objectifs, périmètre, exigences de sécurité et de test |
| [Architecture](docs/projet/architecture.html) | Schémas, réseau, flux, décisions d'architecture (ADR), UML |
| [Scénario d'entreprise](<docs/projet/scenario entreprise.md>) | Personnages, groupes, droits, indicateurs |
| [Revue technique](<docs/projet/revue technique.md>) | Erreurs déjà corrigées, à ne pas réintroduire |
| [Suivi du backlog](docs/backlog-status.md) | Statut de chaque ticket |
| [Tâches par lab](docs/taches-par-lab.md) | Tâches détaillées, module par module |
| [Versions des outils](docs/versions.md) | Outils du poste et versions épinglées |

`docs/projet/` contient les copies des documents du formateur : elles ne changent qu'à sa demande.

## Prérequis

Tout se lance depuis **Ubuntu sous WSL2**, à la racine du dépôt. Aucune VM ni aucun cluster local : les environnements tournent sur AWS.

Pour contribuer au dépôt, il faut au minimum Git, Python 3 et pre-commit. Les autres outils (Terraform, Ansible, kubectl…) arrivent ticket par ticket ; leurs versions sont dans [docs/versions.md](docs/versions.md).

```bash
pipx install pre-commit==4.7.0   # ou : python3 -m pip install --user pre-commit==4.7.0
pre-commit install               # active les hooks avant chaque commit
pre-commit run --all-files       # premier passage sur tout le dépôt
```

## Ce que vérifient les hooks

| Hook | Rôle |
|---|---|
| gitleaks | Bloque tout secret (clé, jeton, mot de passe) |
| detect-private-key | Bloque les clés privées |
| check-added-large-files | Refuse les fichiers de plus de 500 Ko |
| check-merge-conflict, check-yaml | Marqueurs de conflit, YAML invalide |
| end-of-file-fixer, trailing-whitespace | Fins de fichier et espaces en fin de ligne |

Le workflow [repo-checks](.github/workflows/repo-checks.yml) relance ces hooks sur chaque Pull Request, et scanne avec gitleaks l'historique des commits de la branche.

Deux scripts prouvent que le socle fonctionne :

```bash
scripts/check-structure.sh    # l'arborescence est conforme
scripts/test-secret-hook.sh   # un commit contenant un secret factice est refusé
```

## Règles de contribution

- **Une branche par ticket :** `<type>/<ID-ticket>-<sujet>`, par exemple `feat/TF-002-module-vpc`.
- **Commits :** Conventional Commits avec l'identifiant du ticket, par exemple `feat(TF-002): ajoute le module VPC`.
- **Une Pull Request par ticket**, avec le modèle fourni ; `main` est protégée et n'accepte que des Pull Requests dont le contrôle `repo-checks` est vert.
- **Versions épinglées partout**, jamais `latest`.
- **Aucun secret dans le dépôt :** ni clé, ni jeton, ni mot de passe, ni `.tfstate`, ni `.env`. Les valeurs sensibles passent par des variables sensibles, SSM Parameter Store ou des Secrets Kubernetes.
- **Langue :** code et identifiants en anglais ; documentation et messages de commit en français.

## Règle du lab

Les tests de charge, scans de vulnérabilités et attaques se font **uniquement sur l'environnement `lab`**, jamais sur `dev`, ni sur le domaine protégé par Cloudflare, ni sur une cible tierce. Ils restent dans la limite des politiques de tests d'AWS et de Microsoft : ni déni de service, ni saturation.

## Structure du dépôt

```
infra/terraform/   modules réutilisables et environnements (lab, dev, registry)
ansible/           inventaires, rôles idempotents, playbooks, scénarios Molecule
apps/              api-python (FastAPI), collector-go, frontend-next (optionnel)
k8s/               manifestes communs et overlays lab et dev
security/          configurations des scanners et politiques d'admission
tests/             charge, bout en bout, NetworkPolicies
scripts/           scripts de contrôle
docs/              documentation, runbooks, ADR
```

Le code d'identité (Entra ID, IAM Identity Center, midPoint) vit dans un dépôt distinct, `secureshop-identity`, appliqué par le formateur.
