# Tâches à réaliser, lab par lab

Version du 11/12/2026, **à valider par le formateur**.

Ce document découpe le projet en labs, un par module (M0 à M7, puis la clôture), et liste pour chacun les tâches à faire, l'endroit où elles s'exécutent et les preuves à produire.

**Sources :** [backlog-status.md](backlog-status.md) pour les tickets, leurs dépendances et leurs priorités ; [discription de projet.md](<projet/discription de projet.md>), [architecture.html](projet/architecture.html) et [scenario entreprise.md](<projet/scenario entreprise.md>) pour le contenu des tâches. [ticket.md](projet/ticket.md) reste la référence pour les critères d'acceptation exacts de chaque ticket. Les tâches ci-dessous en sont une lecture, pas une copie.

## Légende

| Repère | Signification |
|---|---|
| **P0** / **P1** / **P2** | Engagé / selon la capacité du binôme / bonus |
| 🔒 | Ticket du formateur : le binôme ou l'agent prépare au plus le code ou la documentation |
| 💻 Local | Poste ou CI : lint, tests unitaires, `terraform validate`, `terraform test` avec providers simulés, Molecule avec Docker |
| 🧪 Lab | Compte AWS `lab` du binôme (VPC `10.30.0.0/16`) : seul endroit autorisé pour les scans, attaques et tests de charge |
| ☁️ Dev | Compte AWS `dev` (VPC `10.20.0.0/16`) : uniquement `plan`, `apply` et smoke tests |
| 🪪 Entra | Tenant Microsoft Entra ID et compte de gestion AWS (dépôt `secureshop-identity`) |

## Vue d'ensemble

| Lab | Module | Sprint | Tickets | Points (hors bonus) | Environnement principal |
|---|---|---|---|---|---|
| 0 | M0 Identité et accès, socle du projet | Avant J1, sprint 1, sprint 2 | LAB-001 à LAB-003, ID-001 à ID-008 | 42 | 🪪 Entra, 💻 Local |
| 1 | M1 Linux et Git | Sprints 1 et 2 | LNX-001 à LNX-004 | 13 | 🧪 Lab |
| 2 | M2 Terraform | Sprints 2 et 4 | TF-001 à TF-008 | 34 | 💻 Local, 🧪 Lab, ☁️ Dev |
| 3 | M3 Ansible et Nginx | Sprint 3 | ANS-001 à ANS-008 | 31 | 💻 Local, 🧪 Lab |
| 4 | M4 Python et Go | Sprints 1 à 4 | APP-001 à APP-008 | 33 | 💻 Local |
| 5 | M5 Kubernetes | Sprints 3 et 4 | K8S-001 à K8S-008 | 32 | 🧪 Lab |
| 6 | M6 CI/CD et recette Red/Blue | Sprints 1 à 4 | CI-001 à CI-004, SEC-001 à SEC-004 | 36 | 💻 Local, 🧪 Lab, ☁️ Dev |
| 7 | Clôture | J29–J30 | DOC-001 à DOC-003, LAB-004 | 9 | Tous |
| ⭐ | M7 midPoint (démonstration) | Hors sprint | MID-001 à MID-006 | 22 bonus | Compte `platform` |

Les points du lab 0 incluent les tickets du formateur (ID-001, ID-003). Le total général est de 230 points hors bonus, comme dans `backlog-status.md`.

---

## Lab 0 — Identité, accès et socle du projet (M0)

**Objectif :** répondre aux constats 3 et 4 de l'audit. Aucun accès humain à AWS sans SSO et MFA, des droits accordés à des groupes, aucune clé longue durée, et un dépôt protégé dès le premier jour.

### LAB-001 — Dépôt Git et règles de branches · P0 · 2 pts · 💻 Local

- [ ] Créer l'arborescence de la section 10 de la description, avec `.gitkeep` dans les dossiers vides et `scripts/`
- [ ] Écrire `.gitignore` (états Terraform, `*.tfvars`, `.env*`, clés, `kubeconfig*`) et `.gitattributes` (LF partout, `docs/projet/**` en `-text`)
- [ ] Configurer `pre-commit` avec des versions épinglées : gitleaks, `detect-private-key`, `check-added-large-files`, `check-merge-conflict`, `check-yaml`, `end-of-file-fixer`, `trailing-whitespace`
- [ ] Ajouter `.gitleaks.toml`, le workflow `repo-checks.yml` (actions épinglées par SHA, `permissions: contents: read`) et le modèle de Pull Request
- [ ] Rédiger un `README.md` minimal (but, prérequis, hooks, règle du lab)
- [ ] 👤 Formateur : créer le dépôt GitHub, pousser, protéger `main`

**Preuves :** arborescence vérifiée par script ; commit d'un secret factice refusé par le hook ; `git push` direct sur `main` refusé (formateur).

### 🔒 ID-001 — Landing zone AWS · P0 · 3 pts · 🪪 Entra · avant J1

- [ ] Créer l'AWS Organization et les OU `Security`, `Lab`, `Dev`, ainsi que les comptes `lab` et `dev` par binôme, `audit-logs` et `platform`
- [ ] Poser les SCP : seule la région `us-east-1` autorisée (services globaux exceptés), interdiction d'arrêter ou de supprimer CloudTrail et de quitter l'organisation
- [ ] Activer le CloudTrail d'organisation vers `audit-logs`, avec 12 mois de conservation
- [ ] Créer AWS Budgets avec des alertes à 50 % et 80 % par compte
- [ ] Créer les deux comptes d'urgence (« break-glass »), protégés et surveillés, hors du dépôt
- [ ] Relever le quota de comptes de l'Organization (10 par défaut)

L'agent peut préparer le code ou la procédure ; il n'exécute rien.

### ID-002 — Utilisateurs et groupes Entra ID en Terraform · P0 · 5 pts · 🪪 Entra

- [ ] Dans `secureshop-identity/entra/` : providers `azuread` et `random`, variables, utilisateurs, groupes, sorties
- [ ] Créer les 10 personnages du scénario et une trentaine d'utilisateurs fictifs, avec un mot de passe initial généré et à changer à la première connexion
- [ ] Créer les groupes plats (`grp-dsi`, `grp-rssi`, `grp-dpo`, `grp-platform`, `grp-dev`, `grp-sre`, `grp-secops`, `grp-support`, `grp-ext-audit`, `grp-ext-marketing`) et leurs déclinaisons par binôme (`grp-platform-b01`…)
- [ ] Écrire un script de contrôle qui vérifie qu'aucun groupe n'en contient un autre
- [ ] Écrire les tests `terraform test` avec `azuread` et `random` simulés ; passer tflint et Checkov
- [ ] 👤 Formateur : `az login`, bucket d'état d'amorçage, `init`, `plan`, `apply`, second `plan` vide

### 🔒 ID-003 — Fédération SSO (SAML) et provisioning SCIM · P0 · 5 pts · 🪪 Entra · J1

- [ ] Fédérer Entra ID avec AWS IAM Identity Center en SAML
- [ ] Activer le provisioning SCIM des utilisateurs et des groupes affectés
- [ ] Activer l'essai Entra ID P2 (30 jours, non renouvelable)
- [ ] Préparer `docs/identity/sso.md` (rédaction possible par l'agent)

### ID-004 — Permission sets et affectations · P0 · 5 pts · 🪪 Entra

- [ ] Dans `secureshop-identity/aws-sso/` : permission sets PlatformAdmin, Operator, Developer, SecurityAudit, BillingView
- [ ] Affecter les groupes aux comptes selon la matrice du scénario (section 5)
- [ ] Prévoir le groupe d'élévation `grp-aws-dev-admin`, sans membre permanent, pour administrer `dev`
- [ ] Régler la durée de session des permission sets, qui borne la fin des accès lors d'un départ
- [ ] Écrire un script qui vérifie la matrice de droits ; tests `terraform test` avec `aws` simulé ; Checkov, shellcheck
- [ ] 👤 Formateur : `plan` et `apply` dans le compte de gestion, refus démontrés, élévation temporaire sur `dev`

**Preuves :** aucun utilisateur IAM local ni clé d'accès longue durée (rapport d'identifiants IAM) ; matrice vérifiée par script.

### LAB-003 — Prise en main des comptes AWS · P0 · 3 pts · 🪪 Entra

- [ ] Configurer la CLI par SSO (`aws configure sso`) et vérifier l'identité (`aws sts get-caller-identity`)
- [ ] Contrôler les budgets et les tags `owner`, `project`, `env`
- [ ] Rédiger `docs/runbooks/aws-accounts.md`

### LAB-002 — Lab AWS et poste de travail · P0 · 5 pts · 🧪 Lab

- [ ] Installer et épingler les outils du poste dans `docs/versions.md` (Git, AWS CLI, Azure CLI, Terraform, Ansible sous WSL2, kubectl, client SSH)
- [ ] Créer le premier lab : VPC, groupes de sécurité, clés SSH, bastion et edge, avec le profil d'instance pour Session Manager
- [ ] Écrire `scripts/check-lab.sh`, testé localement avec des commandes simulées (shellcheck)
- [ ] Rédiger `docs/runbooks/lab-access.md`
- [ ] 👤 Formateur : création des ressources et exécution de `check-lab.sh`

### ID-005 — MFA, accès conditionnel et accès privilégié temporaire · P1 · 5 pts · 🪪 Entra · sprint 2

- [ ] 🔒 Formateur : politiques d'accès conditionnel (MFA obligatoire, blocage des connexions à risque)
- [ ] Binôme : PIM for Groups sur `grp-aws-dev-admin`, avec activation limitée dans le temps et justifiée
- [ ] Rejouer le scénario d'incident : connexion suspecte sur le compte du RSSI, lecture des journaux Entra et de CloudTrail, rapport d'incident

### ID-006 — Cycle de vie des identités et revues d'accès · P1 · 3 pts · 🪪 Entra · sprint 2

- [ ] Rejouer l'arrivée : Samir rejoint `grp-dev`, puis vérifier la synchronisation SCIM et les droits Developer
- [ ] Rejouer la mobilité : Léa change de groupe, ses droits AWS changent sans action dans AWS
- [ ] Rejouer le départ : compte désactivé, sessions révoquées, compte absent d'Identity Center au cycle suivant, rapport de départ
- [ ] Documenter une revue d'accès

À signaler au formateur : le scénario fait passer Léa du développement à la SecOps, alors qu'elle est déjà analyste SecOps dans la liste des personnages.

### ID-007 — Connexion SSO (OIDC) au cluster et RBAC par groupes · P1 · 3 pts · sprint 4

Dépend de K8S-005 : voir le [lab 5](#lab-5--kubernetes-m5).

- [ ] Configurer l'API Kubernetes pour accepter les jetons OIDC d'Entra ID
- [ ] Lier les groupes Entra à des `Role` et `ClusterRole` Kubernetes

### ID-008 — Back-office : SSO Entra ID et rôles applicatifs · P1 · 3 pts · sprint 3

Dépend d'APP-002 : voir le [lab 4](#lab-4--applications-python-et-go-m4).

- [ ] Valider dans l'API la signature, l'émetteur, l'audience et l'expiration des jetons Entra ID
- [ ] Appliquer les rôles applicatifs `support`, `catalog-manager` et `admin`
- [ ] Tester le refus des jetons invalides (mauvais émetteur, mauvaise audience, jeton expiré)

---

## Lab 1 — Linux et Git (M1)

**Objectif :** durcir un serveur à la main, le documenter dans un runbook et mesurer le gain avec Lynis. Les rôles Ansible du lab 3 automatiseront ce travail.

**Environnement :** 🧪 Lab (instance `edge`). Les modèles de configuration se valident en local dans un conteneur.

### LNX-001 — Utilisateurs et sudo · P0 · 2 pts

- [ ] Créer les comptes nominatifs et un compte de service `deploy` aux droits limités
- [ ] Écrire un modèle de `sudoers`, validé par `visudo -cf` dans un conteneur
- [ ] Commencer `docs/runbooks/server-hardening.md`
- [ ] 👤 Formateur : preuve du refus de root et des limites de `deploy`

### LNX-002 — Durcir SSH · P0 · 3 pts

- [ ] Clés uniquement, connexion root désactivée, port d'administration filtré
- [ ] Écrire un modèle `sshd_config`, validé par `sshd -t` dans un conteneur
- [ ] 👤 Formateur : appliquer en gardant une seconde session ouverte ; preuve qu'une connexion par mot de passe est refusée

### LNX-003 — Pare-feu et services · P0 · 3 pts

- [ ] Écrire un modèle nftables (ou ufw) en refus par défaut, validé par `nft -c -f`
- [ ] Inventorier les services et désactiver les services inutiles
- [ ] Vérifier la sortie HTTP : la sortie n'autorise que 443, or les miroirs Ubuntu par défaut utilisent HTTP
- [ ] 👤 Formateur : appliquer, puis nmap depuis le lab

### LNX-004 — Journaux, sauvegarde et premier audit Lynis · P0 · 5 pts · sprint 2

- [ ] Configurer journald, la rotation des journaux, `unattended-upgrades`
- [ ] Mettre en place une sauvegarde planifiée (cron ou timer systemd) et tester une restauration
- [ ] 👤 Formateur : premier audit Lynis, score de référence consigné dans le runbook

**Livrable du lab :** serveur durci à la main, runbook, score Lynis de départ.

---

## Lab 2 — Terraform (M2)

**Objectif :** décrire toute l'infrastructure AWS en modules testés, avec un état distant par environnement, et Checkov au vert.

**Rappels d'architecture :**

| Réseau | CIDR | Contenu |
|---|---|---|
| Publics A / B | `10.20.0.0/24`, `10.20.1.0/24` | edge, bastion, NAT |
| Privés « app » A / B | `10.20.10.0/24`, `10.20.11.0/24` | nœuds Kubernetes (sortie par NAT) |
| Privés « data » A / B | `10.20.20.0/24`, `10.20.21.0/24` | RDS (aucune route vers Internet) |

Le lab reprend la même structure en `10.30.0.0/16`, sans NAT ni peering vers `dev`. Le lab éphémère du CI utilise `10.31.0.0/16` et la clé d'état `lab-ci/<run>`.

**Pour tous les modules :** `default_tags` (`owner`, `project`, `env`), versions des providers épinglées, `terraform fmt`, `validate`, `test` avec un `mock_provider` pour chaque provider, tflint, Checkov. 👤 Le formateur lance `init` avec le backend distant, `plan` et `apply`.

### TF-001 — Backend d'état distant · P0 · 3 pts

- [ ] Bucket S3 chiffré, versionné, privé, avec verrouillage ; un état par environnement (`lab`, `dev`, `registry`)
- [ ] Documenter l'amorçage du bucket et le retour arrière

### TF-002 — Module réseau (VPC) · P0 · 5 pts

- [ ] VPC, subnets publics, « app » et « data » sur deux zones, Internet Gateway
- [ ] Une NAT (ou une NAT instance) dans `dev`, aucune dans le lab
- [ ] Point de terminaison S3 pour les couches d'images ECR

### TF-003 — Security groups en moindre privilège · P0 · 3 pts

- [ ] `sg-bastion` : TCP 22 depuis les IP d'administration uniquement
- [ ] `sg-edge` : en `dev`, TCP 443 depuis les plages IP de Cloudflare (lues par Terraform) ; en lab, 80 et 443 depuis l'IP d'administration ; 22 depuis `sg-bastion`
- [ ] `sg-k8s` : port de l'ingress depuis `sg-edge` ; 22 et 6443 depuis `sg-bastion`
- [ ] `sg-rds` : 5432 depuis `sg-k8s` uniquement

### TF-004 — Module compute (bastion et edge) · P0 · 3 pts

- [ ] Instances t3.micro (bastion) et t3.small (edge), IMDSv2 obligatoire avec une limite de sauts à 1
- [ ] Profil d'instance pour Session Manager, SSM Parameter Store et CloudWatch Logs
- [ ] IPv4 publique seulement si nécessaire

### TF-005 — Module données (RDS PostgreSQL) et ECR · P0 · 5 pts

- [ ] RDS PostgreSQL en subnet « data », chiffré, sauvegardes automatiques (RPO visé : 15 min)
- [ ] État `registry` permanent : dépôts ECR dans le compte `dev`, tags immuables, scan à la publication, politique de dépôt qui autorise la lecture par le lab
- [ ] Mot de passe de la base dans SSM ou Secrets Manager, jamais dans le dépôt

### TF-006 — Cluster Kubernetes (k3s ou EKS) et tests IaC · P0 · 5 pts

- [ ] k3s sur EC2 t3.medium par défaut (EKS en option)
- [ ] API du cluster joignable seulement par le bastion ou Session Manager
- [ ] `terraform test` sur les modules réseau, compute et k8s

### TF-007 — Module Cloudflare · P1 · 5 pts · sprint 4 · ☁️ Dev

- [ ] DNS proxifié ; TLS « Full (strict) » avec un certificat Origin CA stocké dans SSM ; « Always Use HTTPS » ; TLS 1.2 minimum
- [ ] WAF : Free Managed Ruleset et règles personnalisées ; blocage de `/metrics`, `/healthz` et `/readyz`
- [ ] Rate limiting sur `POST /auth/login` (une seule règle sur le plan gratuit)
- [ ] Règles de cache : statiques 1 jour, `GET /products` 60 s, bypass pour `/auth/*`, `/orders*` et toute requête avec `Authorization`
- [ ] Authenticated Origin Pulls
- [ ] Sans domaine : le ticket s'arrête à `terraform validate` et à la revue de code

### TF-008 — Environnement lab : isolation, arrêt automatique, destruction · P0 · 5 pts

- [ ] Environnement `envs/lab` qui instancie les modules en `10.30.0.0/16`, sans NAT, sans Cloudflare, sans RDS
- [ ] Arrêt automatique des instances le soir (EventBridge Scheduler)
- [ ] Procédure de destruction après chaque séance ; preuve que le lab se reconstruit sans intervention manuelle

**Livrable du lab :** `plan` et `apply` propres, état distant, Checkov au vert.

---

## Lab 3 — Ansible et Nginx (M3)

**Objectif :** automatiser le durcissement du lab 1 avec des rôles idempotents et testés, et exposer l'application derrière un Nginx sécurisé.

**Environnement :** 💻 Local pour Molecule (driver Docker), 🧪 Lab pour l'application. 👤 `ansible-playbook` sur un inventaire distant est lancé par le formateur.

### ANS-001 — Inventaire et playbook de base · P0 · 2 pts

- [ ] Inventaires `lab` et `dev`, accès par le bastion ou Session Manager
- [ ] Playbook principal qui applique les rôles

### ANS-002 — Rôle `hardening` · P0 · 5 pts

- [ ] Reprendre en code les réglages des tickets LNX-001 et LNX-002 : utilisateurs, sudo, SSH

### ANS-008 — Rôle `hardening` : pare-feu, noyau, mises à jour, services · P0 · 3 pts

- [ ] nftables, paramètres `sysctl`, `unattended-upgrades`, désactivation des services inutiles

### ANS-003 — Rôles `fail2ban` et `auditd` · P0 · 5 pts

- [ ] fail2ban sur SSH et sur les échecs Nginx
- [ ] Règles auditd (sudo, fichiers sensibles, changements de configuration)

### ANS-004 — Rôle `nginx` (reverse proxy) · P0 · 5 pts

- [ ] Reverse proxy vers Traefik
- [ ] TLS 1.2+, HSTS, `X-Content-Type-Options`, `X-Frame-Options`, CSP
- [ ] Rate limiting, notamment sur `/auth/login`

### ANS-005 — Tests Molecule et testinfra · P0 · 5 pts

- [ ] Un scénario par rôle : converge, idempotence (zéro changement à la deuxième exécution), verify avec testinfra
- [ ] `ansible-lint` au vert

### ANS-006 — Audit de conformité avant/après · P1 · 1 pt

- [ ] 👤 Formateur : Lynis après application des rôles, comparé au score du lab 1 ; OpenSCAP en option

### ANS-007 — Nginx : verrouillage sur Cloudflare et WAF du lab · P1 · 5 pts

- [ ] `dev` : Authenticated Origin Pulls (certificat client de Cloudflare)
- [ ] Lab : CA de test du binôme à la place du certificat de Cloudflare
- [ ] Lab : ModSecurity ou Coraza avec OWASP CRS, et `proxy_cache` pour reproduire le CDN

**Livrable du lab :** rôles idempotents testés, Nginx verrouillé, WAF sur l'edge du lab, Lynis avant/après.

---

## Lab 4 — Applications Python et Go (M4)

**Objectif :** livrer deux services testés (couverture ≥ 70 %) et leurs images Docker sans CVE critique, avec un cache Redis qui répond au constat 2.

**Environnement :** 💻 Local (PostgreSQL et Redis en conteneurs pour les tests). Contrôles : `ruff`, `pytest --cov --cov-fail-under=70`, `bandit` ; `go vet`, `go test -race`, `golangci-lint`, `govulncheck` ; Semgrep.

### APP-001 — API FastAPI : authentification · P0 · 5 pts · sprint 1

- [ ] `POST /auth/register`, `POST /auth/login` (JWT court), `POST /auth/logout` (incrément de `users.token_version`)
- [ ] Hachage argon2 ou bcrypt ; même message d'erreur pour tous les échecs de connexion
- [ ] `token_version` vérifié à chaque requête, jamais dans Redis
- [ ] Ralentissement par compte et par IP, avec compteurs en PostgreSQL (décision D7 proposée)
- [ ] Interface d'émission de `LoginFailed` et journal structuré ; l'envoi HTTP vient avec APP-005 (décision D8 proposée)

### APP-002 — API : catalogue et commandes · P0 · 5 pts · sprint 2

- [ ] `GET /products` public ; `POST /products` et `PUT /products/{id}` réservés à `catalog-manager` et `admin`, refusés par défaut tant qu'ID-008 n'est pas fait (décision D10 proposée)
- [ ] `POST /orders` (utilisateur), `GET /orders/{id}` (propriétaire, `support` ou `admin`)
- [ ] Tables `users`, `products`, `orders`, `order_items` ; validation Pydantic
- [ ] `Cache-Control: no-store` sur `/auth/*` et `/orders*`

### APP-003 — Sondes de santé et métriques · P1 · 2 pts

- [ ] `/healthz` (liveness), `/readyz` (readiness, base joignable), `/metrics` (Prometheus)

### APP-004 — Service Go `collector` · P0 · 5 pts · sprint 1

- [ ] `POST /events` : validation du JSON, types `LoginSucceeded`, `LoginFailed`, `OrderCreated`
- [ ] `GET /metrics` : compteurs par type ; `GET /healthz`
- [ ] Tests des handlers

### APP-005 — Émission d'événements par l'API · P1 · 3 pts

- [ ] Envoi HTTP des événements vers le collecteur, sans données personnelles
- [ ] L'API continue de fonctionner si le collecteur est indisponible

### APP-006 — Dockerfiles sécurisés · P0 · 5 pts · sprint 3

- [ ] Images multi-stage, non-root, image de base épinglée (jamais `latest`), système de fichiers en lecture seule possible
- [ ] Hadolint, `docker build`, Trivy image sans CVE critique

### APP-007 — Analyse statique et tests de charge · P1 · 3 pts · sprint 4

- [ ] Semgrep et Bandit intégrés
- [ ] Script k6 ou Locust dans `tests/load/`, charge bornée ; 👤 exécuté par le formateur sur le lab uniquement (latence p95, taux d'erreur)

### APP-008 — Cache Redis dans l'API · P1 · 5 pts · sprint 3

- [ ] Cache-aside sur le catalogue (`products:list:v1`, `product:<id>`), durée de vie de 60 à 300 s, invalidation à chaque création ou modification
- [ ] Timeout court (environ 100 ms) ; lecture directe en base si Redis est indisponible
- [ ] Rien de personnel dans le cache (ni commandes, ni hash de mot de passe)
- [ ] Métriques `cache_hits_total`, `cache_misses_total`, `cache_errors_total`
- [ ] Tests : réussite, expiration, invalidation, Redis indisponible, réponses privées jamais mises en cache

**Livrable du lab :** deux images sans CVE critique, tests verts, cache Redis dans l'API.

---

## Lab 5 — Kubernetes (M5)

**Objectif :** déployer l'application sur k3s avec un cluster durci (moindre privilège, isolation réseau) qui tient la charge grâce à l'autoscaling.

**Environnement :** 💻 Local pour `kubectl kustomize … | kubeconform -strict` sur les overlays `lab` et `dev` ; 🧪 Lab pour le déploiement. 👤 `kubectl apply` sur un cluster distant est lancé par le formateur.

### K8S-001 — Namespace, Deployments et Services · P0 · 5 pts

- [ ] `k8s/base/` : namespace dédié, Deployments et Services de l'API et du collecteur
- [ ] Overlays `lab` (PostgreSQL en conteneur) et `dev` (RDS)
- [ ] Images ECR référencées par SHA de commit ; sondes liveness et readiness

### K8S-002 — Configuration et secrets · P0 · 3 pts

- [ ] ConfigMaps pour la configuration, Secrets Kubernetes pour les valeurs sensibles, avec des exemples factices marqués comme tels

### K8S-003 — Ingress avec Traefik · P0 · 3 pts

- [ ] Traefik (fourni avec k3s) comme ingress ; `/metrics` et les sondes non exposés

### K8S-004 — NetworkPolicies · P0 · 5 pts · sprint 4

- [ ] `default-deny` dans le namespace, puis ouvertures explicites : Traefik vers l'API, API vers le collecteur, API vers PostgreSQL, API seule vers Redis sur le port 6379
- [ ] Tests de NetworkPolicy dans `tests/k8s/`

### K8S-005 — RBAC et Pod Security · P1 · 5 pts

- [ ] Pod Security Admission `restricted` sur le namespace
- [ ] Un `ServiceAccount` dédié par service, sans jeton monté quand il est inutile
- [ ] Rôles RBAC minimaux

### K8S-006 — Autoscaling et observabilité · P1 · 5 pts · sprint 4

- [ ] HPA sur l'API, vérifié pendant le test de charge du lab
- [ ] Prometheus et Grafana : requêtes, erreurs, latence, `LoginFailed`, taux de réussite du cache
- [ ] Alerte sur un pic d'échecs de connexion ; journaux vers CloudWatch Logs

### K8S-007 — Audit du cluster et politiques d'admission · P1 · 3 pts · sprint 4

- [ ] Politiques Kyverno (ou OPA/Conftest) dans `security/` : pas de `latest`, pas de root, limites de ressources
- [ ] 👤 Formateur : kube-bench sur le cluster du lab

### K8S-008 — Redis en conteneur · P1 · 3 pts · sprint 4

- [ ] Image officielle épinglée, exécution non-root, `maxmemory` et `allkeys-lru`, sans persistance
- [ ] ACL avec un utilisateur dédié à l'API et un mot de passe en Secret ; `FLUSHALL`, `CONFIG` et `KEYS` interdites
- [ ] Service ClusterIP uniquement, jamais exposé par l'ingress ni en NodePort ; exporter Redis

**Livrable du lab :** manifestes Kustomize, Traefik, Redis, NetworkPolicies, RBAC, HPA.

---

## Lab 6 — CI/CD et recette de sécurité Red/Blue (M6)

**Objectif :** un pipeline qui bloque sur une CVE critique ou un secret détecté et qui déploie de façon contrôlée, puis une recette de sécurité où chaque binôme attaque le lab d'un autre et corrige le sien.

### SEC-001 — Modèle de menaces · P0 · 3 pts · sprint 1 · 💻 Local

- [ ] Rédiger `docs/security/threat-model.md` à partir du modèle STRIDE d'`architecture.html` (section 11)
- [ ] Au moins 8 menaces, chacune avec sa contre-mesure et son moyen de vérification
- [ ] 👤 Formateur : validation dans le rôle du RSSI

### CI-001 — Pipeline de qualité et de tests · P0 · 5 pts · sprint 2 · 💻 Local

- [ ] GitHub Actions : lint et tests (ruff, pytest avec couverture, `go test`, `terraform validate` et `test`, ansible-lint, Molecule, kubeconform)
- [ ] Actions épinglées par SHA, permissions minimales

### CI-002 — Scans de sécurité bloquants · P0 · 5 pts · sprint 3 · 💻 Local

- [ ] gitleaks, Bandit, Semgrep, Checkov, Hadolint, Trivy image et config
- [ ] Échec du pipeline sur un secret ou une CVE critique ; preuve par une Pull Request piégée

### CI-003 — Build, publication et déploiement dans le lab · P0 · 5 pts · sprint 4 · 🧪 Lab

- [ ] Authentification par OIDC (aucune clé AWS dans GitHub)
- [ ] Build, scan, publication dans ECR avec un tag égal au SHA du commit
- [ ] Lab éphémère du CI (`10.31.0.0/16`, état `lab-ci/<run>`) : création, déploiement par Session Manager, smoke tests, destruction ; l'état `lab` n'est jamais touché
- [ ] À signaler au formateur : aucun ticket Terraform ne crée le rôle OIDC dont ce ticket a besoin

### CI-004 — Promotion vers AWS dev · P1 · 3 pts · sprint 4 · ☁️ Dev

- [ ] Environnement GitHub `dev` avec approbation manuelle (comité de changement joué par le formateur) après un `terraform plan` relu
- [ ] Déploiement de l'image déjà testée, puis smoke tests non intrusifs
- [ ] Dépend de TF-007 : à faire après lui

### SEC-002 — Attaque du lab d'un autre binôme (Red Team) · P0 · 8 pts · sprint 4 · 🧪 Lab

- [ ] Règles d'engagement signées par le RSSI (formateur)
- [ ] Reconnaissance (nmap), ZAP baseline, tests ciblés (authentification, contrôle d'accès, en-têtes, cache, WAF), sans déni de service ni saturation
- [ ] Rapport de vulnérabilités : constat, preuve, gravité, recommandation

### SEC-003 — Correction des failles (Blue Team) et rapport · P0 · 4 pts · sprint 4

- [ ] Corriger chaque constat reçu dans le dépôt, avec un test de non-régression
- [ ] Rapport des correctifs et des risques résiduels

### SEC-004 — Tests WAF, cache et origine sur le lab · P1 · 3 pts · sprint 4 · 🧪 Lab

- [ ] Charges SQLi et XSS bloquées par ModSecurity ou Coraza avec CRS
- [ ] Scénarios de cache poisoning et de web cache deception
- [ ] Origine inaccessible sans le certificat client de la CA de test

**Livrable du lab :** pipeline complet, rapport d'audit reçu et rapport d'audit réalisé, correctifs.

---

## Lab 7 — Clôture (J29–J30)

### DOC-001 — README et runbooks · P0 · 3 pts

- [ ] README avec un démarrage rapide complet
- [ ] Runbooks : accès, durcissement, reconstruction du lab, restauration de la base (RPO 15 min, RTO 2 h, test chronométré), incident

### DOC-002 — Architecture Decision Records · P1 · 2 pts

- [ ] Un ADR par décision importante, en reprenant la section 10 d'`architecture.html`

### DOC-003 — Comité de pilotage · P0 · 2 pts

- [ ] Présentation de 10 minutes : architecture et ADR, preuves des indicateurs, audit subi, audit réalisé, risques restants (points uniques de défaillance et variante de production)

### LAB-004 — Destruction, nettoyage et révocation des accès · P0 · 2 pts

- [ ] 👤 Formateur : `terraform destroy` du lab et de `dev` (l'état `registry` est traité à part)
- [ ] Vérifier l'absence de ressources orphelines et de coûts résiduels
- [ ] Révoquer les accès : retrait des groupes, expiration de `grp-ext-audit`

---

## ⭐ Lab bonus — Gouvernance des identités avec midPoint (M7)

Présenté en démonstration par le formateur, hors des 30 jours. Instance EC2 dédiée dans le compte `platform`.

| Ticket | Tâche |
|---|---|
| MID-001 | Déployer et sécuriser midPoint |
| MID-002 | Importer le fichier RH (CSV fictif : identifiant, prénom, nom, service, fonction, responsable, dates, statut) et construire le modèle d'organisation |
| MID-003 | Connecter midPoint à Entra ID par Microsoft Graph |
| MID-004 | Modèle de rôles : arrivée, mobilité et départ pilotés par le fichier RH, propagés vers AWS par SCIM |
| MID-005 | Campagne de certification (revue d'accès) par le RSSI |
| MID-006 | Sécuriser le compte de service d'identité et superviser midPoint |

---

## Règles communes à tous les labs

- Une branche, un commit conventionnel et une Pull Request par ticket (`feat/TF-002-module-vpc`).
- Versions épinglées partout ; aucun secret dans le dépôt (gitleaks vert).
- Scans, attaques et tests de charge uniquement sur le lab, bornés par la politique de tests d'AWS : ni déni de service, ni saturation.
- `terraform apply` et `destroy`, `aws`, `az`, `ssh`, `ansible-playbook` sur un inventaire distant et `kubectl apply` sur un cluster distant sont lancés par le formateur.
- Un ticket passe à `terminé` quand chaque critère d'acceptation a sa preuve ; mettre à jour [backlog-status.md](backlog-status.md).
