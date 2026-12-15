# Tâches à réaliser, lab par lab

Version du 11/12/2026, **à valider par le formateur**. Mise à jour le 12/12/2026 selon l'[ADR-23](adr/ADR-23-offre-gratuite.md) : un seul compte AWS sur l'offre gratuite. Mise à jour le 15/12/2026 selon l'[ADR-24](adr/ADR-24-haute-disponibilite.md) : ALB devant deux edges en Auto Scaling, une NAT Gateway par zone, trois serveurs k3s, images sur ECR privé, destruction obligatoire après chaque séance.

Ce document découpe le projet en labs, un par module (M0 à M7, puis la clôture), et liste pour chacun les tâches à faire, l'endroit où elles s'exécutent et les preuves à produire.

**Sources :** [backlog-status.md](backlog-status.md) pour les tickets, leurs dépendances et leurs priorités ; [discription de projet.md](<projet/discription de projet.md>), [architecture.html](projet/architecture.html) et [scenario entreprise.md](<projet/scenario entreprise.md>) pour le contenu des tâches. [ticket.md](projet/ticket.md) reste la référence pour les critères d'acceptation exacts de chaque ticket. Les tâches ci-dessous en sont une lecture, pas une copie.

## Légende

| Repère | Signification |
|---|---|
| **P0** / **P1** / **P2** | Engagé / selon la capacité du binôme / bonus |
| 🔒 | Ticket du formateur : le binôme ou l'agent prépare au plus le code ou la documentation |
| 💻 Local | Poste ou CI : lint, tests unitaires, `terraform validate`, `terraform test` avec providers simulés, Molecule avec Docker, cluster k3d éphémère du CI |
| 🧪 Lab | Environnement `lab` du compte AWS du binôme (VPC `10.30.0.0/16`) : seul endroit autorisé sur AWS pour les scans, attaques et tests de charge |
| ☁️ Dev | Environnement `dev` du même compte AWS (VPC `10.20.0.0/16`) : uniquement `plan`, `apply` et smoke tests |
| 🪪 Entra | Tenant Microsoft Entra ID et rôles IAM du compte AWS (dépôt `secureshop-identity`) |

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
| ⭐ | M7 midPoint (démonstration) | Hors sprint | MID-001 à MID-006 | 22 bonus | Poste du formateur (Docker Compose) |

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

### 🔒 ID-001 — Socle du compte AWS · P0 · 3 pts · 🪪 Entra · avant J1

- [ ] Ouvrir un compte AWS sur l'offre gratuite (Free plan), région `us-east-1` ; chaque binôme ouvre le sien. Ne jamais activer AWS Organizations ni Control Tower, ni aucun autre déclencheur de l'offre payante (ADR-23, section 1) : le compte passerait en offre payante, sans retour possible
- [ ] Protéger l'utilisateur root, qui sert de compte d'urgence : MFA, aucune clé d'accès, alerte par e-mail (EventBridge et SNS) à chaque connexion
- [ ] Créer le bucket d'état Terraform : chiffré, versionné, accès public bloqué, verrouillage natif (`use_lockfile`)
- [ ] Activer une piste CloudTrail des événements de gestion vers S3, avec 12 mois de conservation
- [ ] Terminer les activités guidées de la console, qui donnent jusqu'à 100 $ de crédits de plus : prérequis du J1, le projet coûte environ 115 $ (ADR-24, section 6)
- [ ] Créer AWS Budgets : un budget mensuel de 150 $ (alertes à 50 %, 80 % et 100 %) et un budget quotidien de 8 $ (alerte à 100 %), qui signale un environnement oublié ; activer les alertes de l'offre gratuite
- [ ] Écrire la politique de garde-fous `secureshop-guardrails` : région unique, CloudTrail protégé, ni utilisateur IAM ni clé d'accès, ni Organizations, Control Tower, accord AWS Artifact (HIPAA, SEC) ni Marketplace, ni réservation ni Savings Plan, types d'instance éligibles seulement, ni EKS, ni répartiteur de charge de type Network ou Gateway, ni point de terminaison VPC d'interface ; NAT Gateway et Application Load Balancer permis (ADR-24, section 5)

L'agent peut préparer le code (`secureshop-identity/aws-iam/`) ou la procédure ; il n'exécute rien.

### ID-002 — Utilisateurs et groupes Entra ID en Terraform · P0 · 5 pts · 🪪 Entra

- [ ] Dans `secureshop-identity/entra/` : providers `azuread` et `random`, variables, utilisateurs, groupes, sorties
- [ ] Créer les 10 personnages du scénario et une trentaine d'utilisateurs fictifs, avec un mot de passe initial généré et à changer à la première connexion
- [ ] Créer les groupes plats (`grp-dsi`, `grp-rssi`, `grp-dpo`, `grp-platform`, `grp-dev`, `grp-sre`, `grp-secops`, `grp-support`, `grp-ext-audit`, `grp-ext-marketing`) et leurs déclinaisons par binôme (`grp-platform-b01`…)
- [ ] Écrire un script de contrôle qui vérifie qu'aucun groupe n'en contient un autre
- [ ] Écrire les tests `terraform test` avec `azuread` et `random` simulés ; passer tflint et Checkov
- [ ] 👤 Formateur : `az login`, bucket d'état d'amorçage, `init`, `plan`, `apply`, second `plan` vide

### 🔒 ID-003 — Fédération SAML d'Entra ID vers les rôles IAM · P0 · 5 pts · 🪪 Entra · J1

- [ ] Ajouter l'application de la galerie « AWS Single-Account Access » et créer le fournisseur d'identité SAML IAM du compte
- [ ] Déclarer les rôles AWS comme rôles applicatifs, saisis à la main (`arn:aws:iam::<compte>:role/<rôle>,arn:aws:iam::<compte>:saml-provider/<fournisseur>`) ; pas d'import par provisioning, qui exige une clé d'accès
- [ ] Transmettre l'UPN comme `RoleSessionName`, pour une trace nominative dans CloudTrail
- [ ] MFA par les *security defaults* ; essai Entra ID P2 optionnel (30 jours, non renouvelable). Sans lui : rôles applicatifs affectés par utilisateur, élévation manuelle
- [ ] Préparer `docs/identity/sso.md` (rédaction possible par l'agent)

### ID-004 — Rôles IAM fédérés et garde-fous · P0 · 5 pts · 🪪 Entra

- [ ] Dans `secureshop-identity/aws-iam/` : rôles IAM PlatformAdmin, DevAdmin, Operator, Developer, SecurityAudit, BillingView, endossés par `sts:AssumeRoleWithSAML`, rôle OIDC du CI limité au dépôt et à l'environnement GitHub `dev`, et rôle OIDC `ci-publish` (`ecr:GetAuthorizationToken` et envoi sur les deux dépôts ECR seulement), limité au dépôt et à la branche `main`
- [ ] Attacher `secureshop-guardrails` comme permission boundary à chaque rôle ; cloisonner `lab` et `dev` par le tag `env`
- [ ] Affecter les rôles applicatifs selon la matrice de l'ADR-23 : par groupe pendant l'essai P2, sinon par utilisateur
- [ ] Rôle `DevAdmin` pour administrer `dev` : session d'une heure au plus (`MaxSessionDuration = 3600`), réservé au groupe d'élévation `grp-aws-dev-admin`, sans membre permanent
- [ ] Préparer la révocation immédiate des sessions (« Revoke active sessions », refus sur `aws:TokenIssueTime`)
- [ ] Écrire un script qui vérifie la matrice de droits ; tests `terraform test` avec `aws` simulé ; Checkov, shellcheck
- [ ] 👤 Formateur : `plan` et `apply` dans le compte, refus démontrés, élévation temporaire sur `dev`

**Preuves :** connexion SAML qui ouvre le bon rôle IAM ; aucun utilisateur IAM ni clé d'accès longue durée (rapport d'identifiants IAM) ; matrice vérifiée par script.

### LAB-003 — Prise en main du compte AWS (offre gratuite) · P0 · 3 pts · 🪪 Entra

- [ ] Choisir et épingler l'outil de connexion SAML en ligne de commande (type saml2aws) ; se connecter par Entra ID et vérifier l'identité (`aws sts get-caller-identity`)
- [ ] Vérifier les budgets créés par ID-001, le solde des crédits (page « Free Tier ») et les tags `owner`, `project`, `env`
- [ ] Rédiger `docs/runbooks/aws-account.md`

### LAB-002 — Lab AWS et poste de travail · P0 · 5 pts · 🧪 Lab

- [ ] Installer et épingler les outils du poste dans `docs/versions.md` (Git, AWS CLI, Azure CLI, Terraform, Ansible sous WSL2, kubectl, client SSH)
- [ ] Créer le premier lab : VPC, groupes de sécurité, clés SSH, bastion et edge, avec le profil d'instance pour Session Manager ; sans NAT (le bastion n'est plus une instance NAT, ADR-24), et détruit en fin de séance
- [ ] Écrire `scripts/check-lab.sh`, testé localement avec des commandes simulées (shellcheck)
- [ ] Rédiger `docs/runbooks/lab-access.md`
- [ ] 👤 Formateur : création des ressources et exécution de `check-lab.sh`

### ID-005 — MFA, accès conditionnel et accès privilégié temporaire · P1 · 5 pts · 🪪 Entra · sprint 2

- [ ] 🔒 Formateur : politiques d'accès conditionnel (MFA obligatoire, blocage des connexions à risque), pendant l'essai P2 seulement ; sinon *security defaults*
- [ ] Binôme : pendant l'essai P2, PIM for Groups sur `grp-aws-dev-admin`, avec activation limitée dans le temps et justifiée ; sans P2, affectation manuelle du rôle `DevAdmin` le temps d'une séance
- [ ] Rejouer le scénario d'incident : connexion suspecte sur le compte du RSSI, lecture des journaux Entra et de CloudTrail, rapport d'incident

### ID-006 — Cycle de vie des identités et revues d'accès · P1 · 3 pts · 🪪 Entra · sprint 2

- [ ] Rejouer l'arrivée : Samir rejoint `grp-dev`, puis vérifier qu'il ouvre le rôle IAM `Developer` par SAML
- [ ] Rejouer la mobilité : Léa change de groupe, ses droits AWS changent sans action dans AWS
- [ ] Rejouer le départ : compte désactivé dans Entra ID, plus aucune session SAML possible, sessions ouvertes révoquées ou expirées en une heure au plus, rapport de départ
- [ ] Documenter une revue d'accès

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
| Publics A / B | `10.20.0.0/24`, `10.20.1.0/24` | ALB, une NAT Gateway par zone, bastion d'administration (zone a) |
| Privés « app » A / B | `10.20.10.0/24`, `10.20.11.0/24` | edges Nginx (Auto Scaling), nœuds k3s (sortie par la NAT Gateway de la zone) |
| Privés « data » A / B | `10.20.20.0/24`, `10.20.21.0/24` | RDS optionnel, désactivé par défaut (aucune route vers Internet) |

Le lab reprend la même structure en `10.30.0.0/16`, dans le même compte, sans peering ni route vers `dev`. Les instances sont réparties sur les deux zones (ADR-24) ; PostgreSQL reste épinglé en zone a. Le CI ne crée aucun environnement sur AWS : il déploie dans un cluster k3d, dans le runner (CI-003), puis pousse les images sur ECR.

**Crédits (ADR-24, section 6) :** un environnement démarré coûte environ 0,30 $ par heure, et l'ALB et les NAT Gateways coûtent même instances arrêtées. 👤 `terraform destroy` de `lab` et de `dev` à la fin de chaque séance est obligatoire ; un environnement oublié coûte environ 7 $ par jour.

**Pour tous les modules :** `default_tags` (`owner`, `project`, `env`), types d'instance éligibles au Free plan uniquement, versions des providers épinglées, `terraform fmt`, `validate`, `test` avec un `mock_provider` pour chaque provider, tflint, Checkov. 👤 Le formateur lance `init` avec le backend distant, `plan` et `apply`.

### TF-001 — Backend d'état distant · P0 · 3 pts

- [ ] Backend S3 dans le bucket créé par ID-001, avec verrouillage natif (`use_lockfile = true`) ; un état par environnement (`lab`, `dev`), plus l'état `registry` des dépôts ECR, jamais détruit après les séances
- [ ] Documenter l'amorçage du bucket et le retour arrière

### TF-002 — Module réseau (VPC) · P0 · 5 pts

- [ ] VPC, subnets publics, « app » et « data » sur deux zones, Internet Gateway
- [ ] Une NAT Gateway publique par zone, chacune avec son Elastic IP attachée, dans `lab` comme dans `dev`
- [ ] Une table de routage par subnet privé « app » : `0.0.0.0/0` vers la NAT Gateway de sa zone ; aucune route vers Internet pour les subnets « data »

### TF-003 — Security groups en moindre privilège · P0 · 3 pts

- [ ] `sg-alb` : en `dev`, TCP 443 depuis les plages IP de Cloudflare (lues par Terraform) si un domaine existe, sinon depuis l'IP d'administration ; en lab, 80 et 443 depuis l'IP d'administration
- [ ] `sg-bastion` : TCP 22 depuis les IP d'administration uniquement ; plus aucun trafic entrant depuis les subnets privés (le bastion n'est plus une instance NAT)
- [ ] `sg-edge` : TCP 443 depuis `sg-alb` uniquement ; 22 depuis `sg-bastion`
- [ ] `sg-k8s` : port de l'ingress depuis `sg-edge` ; 22 et 6443 depuis `sg-bastion` ; ports de k3s et d'etcd (2379-2380) entre les nœuds
- [ ] `sg-rds` : 5432 depuis `sg-k8s` uniquement, créé seulement si RDS est activé

### TF-004 — Module compute (ALB, edges et bastion) · P0 · 3 pts

- [ ] ALB public dans les deux subnets publics : écouteur HTTPS 443 (`ELBSecurityPolicy-TLS13-1-2-2021-06`), redirection 80 vers 443 dans le lab et dans `dev` sans domaine, `drop_invalid_header_fields`, protection contre la désynchronisation stricte, journaux d'accès dans un bucket S3 chiffré (7 jours)
- [ ] Certificat de l'écouteur importé dans ACM (Origin CA de Cloudflare ou CA de test), clé privée lue dans SSM Parameter Store ; TLS mutuel en mode `verify` avec un *trust store* (certificat d'Authenticated Origin Pulls sur `dev`, CA de test dans le lab)
- [ ] Deux edges t3.small dans un groupe Auto Scaling sur les deux zones (minimum 2, maximum 3, cible de 60 % de CPU), en subnets privés « app », sans IPv4 publique ; contrôle de santé ELB sur `/healthz`, *instance refresh* à chaque version du modèle de lancement
- [ ] *User data* du modèle de lancement : `ansible-pull` du playbook de l'edge à un commit épinglé, sans aucun secret sur l'edge
- [ ] Bastion t3.micro en subnet public a, pour l'administration de secours seulement : *source/dest check* actif, aucune fonction NAT
- [ ] IMDSv2 obligatoire avec une limite de sauts à 1 ; profil d'instance pour Session Manager, SSM Parameter Store et CloudWatch Logs
- [ ] IPv4 publique pour le bastion seulement ; aucune Elastic IP non attachée

### TF-005 — Module données : PostgreSQL en conteneur et module RDS optionnel · P0 · 5 pts

- [ ] PostgreSQL en conteneur dans `lab` et `dev`, rechargé depuis le jeu de données après chaque reconstruction
- [ ] Module RDS PostgreSQL en subnet « data », chiffré, sauvegardes automatiques (RPO visé : 15 min), désactivé par défaut (`enable_rds = false`) et testé avec des providers simulés
- [ ] Mot de passe de la base dans SSM Parameter Store, jamais dans le dépôt

### TF-006 — Cluster k3s sur EC2 et tests IaC · P0 · 5 pts

- [ ] k3s : trois serveurs en etcd embarqué (zones a, b et a, le premier avec `--cluster-init`) et un agent (zone b), tous en t3.small, en subnets privés « app », sans IPv4 publique
- [ ] Jeton du cluster dans SSM Parameter Store (`SecureString`) ; `--tls-san` avec l'IP privée de chaque serveur ; l'agent connaît les trois serveurs
- [ ] Snapshots etcd toutes les 6 heures vers un bucket S3 chiffré et versionné (`--etcd-s3`), conservés 7 jours, accès limité au rôle des serveurs
- [ ] Plugin `ecr-credential-provider` de kubelet (version épinglée) : les nœuds tirent les images d'ECR avec le rôle de leur instance, sans `imagePullSecrets`
- [ ] API du cluster joignable seulement par le bastion ou une redirection de port Session Manager
- [ ] `terraform test` sur les modules réseau, compute et k8s

### TF-007 — Module Cloudflare · P1 · 5 pts · sprint 4 · ☁️ Dev

- [ ] DNS proxifié ; TLS « Full (strict) » avec un certificat Origin CA stocké dans SSM ; « Always Use HTTPS » ; TLS 1.2 minimum
- [ ] WAF : Free Managed Ruleset et règles personnalisées ; blocage de `/metrics`, `/healthz` et `/readyz`
- [ ] Rate limiting sur `POST /auth/login` (une seule règle sur le plan gratuit)
- [ ] Règles de cache : statiques 1 jour, `GET /products` 60 s, bypass pour `/auth/*`, `/orders*` et toute requête avec `Authorization`
- [ ] Enregistrement DNS vers l'ALB ; Authenticated Origin Pulls, vérifiés par le TLS mutuel de l'ALB
- [ ] Sans domaine : le ticket s'arrête à `terraform validate`, à `terraform test` avec un provider simulé et à la revue de code ; `dev` n'a pas de Cloudflare

### TF-008 — Environnement lab : isolation, arrêt automatique, destruction · P0 · 5 pts

- [ ] Environnement `envs/lab` qui instancie les modules en `10.30.0.0/16`, avec ses deux NAT Gateways, sans Cloudflare, sans RDS, sans route vers `dev`
- [ ] Arrêt automatique des instances le soir (EventBridge Scheduler), en filet de sécurité seulement : l'ALB et les NAT Gateways coûtent même instances arrêtées
- [ ] Procédure de destruction **obligatoire** de `lab` et de `dev` à la fin de chaque séance ; preuve que le lab se reconstruit sans intervention manuelle ; budget quotidien de 8 $ qui signale un environnement oublié

**Livrable du lab :** `plan` et `apply` propres, état distant, Checkov au vert.

---

## Lab 3 — Ansible et Nginx (M3)

**Objectif :** automatiser le durcissement du lab 1 avec des rôles idempotents et testés, et exposer l'application derrière un Nginx sécurisé.

**Environnement :** 💻 Local pour Molecule (driver Docker), 🧪 Lab pour l'application. 👤 `ansible-playbook` sur un inventaire distant est lancé par le formateur.

### ANS-001 — Inventaire et playbook de base · P0 · 2 pts

- [ ] Inventaire dynamique `aws_ec2` filtré par les tags `env` et `role`, pour `lab` et `dev` ; accès par le bastion ou Session Manager
- [ ] Playbook de l'edge utilisable par `ansible-pull` (au démarrage d'un edge recréé par l'Auto Scaling, à un commit épinglé, sans secret)
- [ ] Playbook principal qui applique les rôles

### ANS-002 — Rôle `hardening` · P0 · 5 pts

- [ ] Reprendre en code les réglages des tickets LNX-001 et LNX-002 : utilisateurs, sudo, SSH

### ANS-008 — Rôle `hardening` : pare-feu, noyau, mises à jour, services · P0 · 3 pts

- [ ] nftables, paramètres `sysctl`, `unattended-upgrades`, désactivation des services inutiles

### ANS-003 — Rôles `fail2ban` et `auditd` · P0 · 5 pts

- [ ] fail2ban sur SSH et sur les échecs Nginx
- [ ] Règles auditd (sudo, fichiers sensibles, changements de configuration)

### ANS-004 — Rôle `nginx` (reverse proxy) · P0 · 5 pts

- [ ] Reverse proxy vers Traefik, derrière l'ALB (HTTPS 443, certificat autosigné généré au démarrage)
- [ ] IP réelle du client lue dans `X-Forwarded-For`, uniquement depuis le CIDR du VPC (`set_real_ip_from`)
- [ ] TLS 1.2+, HSTS, `X-Content-Type-Options`, `X-Frame-Options`, CSP
- [ ] Rate limiting, notamment sur `/auth/login`

### ANS-005 — Tests Molecule et testinfra · P0 · 5 pts

- [ ] Un scénario par rôle : converge, idempotence (zéro changement à la deuxième exécution), verify avec testinfra
- [ ] `ansible-lint` au vert

### ANS-006 — Audit de conformité avant/après · P1 · 1 pt

- [ ] 👤 Formateur : Lynis après application des rôles, comparé au score du lab 1 ; OpenSCAP en option

### ANS-007 — Nginx : verrouillage sur Cloudflare et WAF du lab · P1 · 5 pts

- [ ] `dev` : Authenticated Origin Pulls (certificat client de Cloudflare), vérifiés par le TLS mutuel de l'ALB (ADR-24)
- [ ] Lab : CA de test du binôme à la place du certificat de Cloudflare, dans le *trust store* de l'ALB
- [ ] Lab : ModSecurity ou Coraza avec OWASP CRS, et `proxy_cache` pour reproduire le CDN

**Livrable du lab :** rôles idempotents testés, origine verrouillée par l'ALB, WAF sur les edges du lab, Lynis avant/après.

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

- [x] `/healthz` (liveness), `/readyz` (readiness : application initialisée, **sans dépendre de la base**, revue technique I15), `/metrics` (Prometheus, sur un port séparé)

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

- [ ] `k8s/base/` : namespace dédié, Deployments et Services de l'API et du collecteur, répartis sur les deux zones (`topologySpreadConstraints`)
- [ ] Overlays `lab` et `dev`, avec PostgreSQL en conteneur (StatefulSet, une réplique épinglée en zone a) dans les deux
- [ ] Images ECR taguées par SHA de commit et référencées par digest (`@sha256:…`) ; sondes liveness et readiness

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

- [ ] HPA sur l'API, vérifié pendant le test de charge du lab ; répartition de l'API, du collecteur et de Traefik sur les deux zones
- [ ] Prometheus (24 heures de rétention) et Grafana (optionnel, le cluster n'a que 8 Go de mémoire sur quatre nœuds) : requêtes, erreurs, latence, `LoginFailed`, taux de réussite du cache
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

### CI-003 — Build, déploiement dans un cluster éphémère du CI et publication sur ECR · P0 · 5 pts · sprint 4 · 💻 Local

- [ ] État Terraform `registry` (`infra/terraform/envs/registry`) : dépôts ECR privés `secureshop-api` et `secureshop-collector`, tags immuables, scan à l'envoi, chiffrement AES-256, cycle de vie (20 images taguées, images sans tag supprimées après 7 jours)
- [ ] Build et scan des images, import dans le cluster k3d du runner (`k3d image import`)
- [ ] Cluster k3d créé dans le runner avec l'overlay `lab` : déploiement, smoke tests, tests de NetworkPolicy, ZAP baseline, puis suppression ; aucun test ne tourne contre AWS
- [ ] Sur `main` seulement, et si tout est vert : envoi sur ECR avec un tag égal au SHA du commit, par le rôle OIDC `ci-publish` (créé par ID-004) ; overlays mis à jour avec le digest de l'image
- [ ] Permissions : `id-token: write` pour le job de publication seulement, `contents: read` pour les autres ; aucune clé AWS dans GitHub

### CI-004 — Promotion vers AWS dev · P1 · 3 pts · sprint 4 · ☁️ Dev

- [ ] Environnement GitHub `dev` avec approbation manuelle (comité de changement joué par le formateur)
- [ ] OIDC vers le rôle IAM du CI (aucune clé AWS dans GitHub), redirection de port Session Manager vers l'API k3s, `kubectl apply -k k8s/overlays/dev`
- [ ] Déploiement de l'image déjà testée (même digest), puis smoke tests non intrusifs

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
- [ ] Origine inaccessible sans le certificat client de la CA de test (TLS mutuel de l'ALB) ; edges injoignables en direct (sans IPv4 publique)

**Livrable du lab :** pipeline complet, rapport d'audit reçu et rapport d'audit réalisé, correctifs.

---

## Lab 7 — Clôture (J29–J30)

### DOC-001 — README et runbooks · P0 · 3 pts

- [ ] README avec un démarrage rapide complet
- [ ] Runbooks : accès, durcissement, reconstruction du lab, restauration de la base (RPO 15 min, RTO 2 h, test chronométré), incident

### DOC-002 — Architecture Decision Records · P1 · 2 pts

- [ ] Un ADR par décision importante, en reprenant la section 10 d'`architecture.html`

### DOC-003 — Comité de pilotage · P0 · 2 pts

- [ ] Présentation de 10 minutes : architecture et ADR, preuves des indicateurs, audit subi, audit réalisé, risques restants (PostgreSQL, dernier point unique de défaillance ; quorum etcd perdu avec la zone a ; isolation de `lab` et `dev` dans un seul compte, variante de production)

### LAB-004 — Destruction, nettoyage et révocation des accès · P0 · 2 pts

- [ ] 👤 Formateur : `terraform destroy` du lab, de `dev` et de l'état `registry` (dépôts ECR)
- [ ] Vérifier l'absence de ressources orphelines et de coûts résiduels (NAT Gateways, ALB, Elastic IP, volumes EBS, images ECR) ; exporter les preuves d'audit (CloudTrail) avant la fermeture du compte Free plan
- [ ] Révoquer les accès : retrait des groupes, expiration de `grp-ext-audit`

---

## ⭐ Lab bonus — Gouvernance des identités avec midPoint (M7)

Présenté en démonstration par le formateur, hors des 30 jours. Docker Compose sur le poste du formateur, aucun port publié hors de `127.0.0.1`.

| Ticket | Tâche |
|---|---|
| MID-001 | Déployer et sécuriser midPoint |
| MID-002 | Importer le fichier RH (CSV fictif : identifiant, prénom, nom, service, fonction, responsable, dates, statut) et construire le modèle d'organisation |
| MID-003 | Connecter midPoint à Entra ID par Microsoft Graph |
| MID-004 | Modèle de rôles : arrivée, mobilité et départ pilotés par le fichier RH, propagés vers Entra ID, donc vers les rôles IAM par la fédération SAML |
| MID-005 | Campagne de certification (revue d'accès) par le RSSI |
| MID-006 | Sécuriser le compte de service d'identité et superviser midPoint |

---

## Règles communes à tous les labs

- Une branche, un commit conventionnel et une Pull Request par ticket (`feat/TF-002-module-vpc`).
- Versions épinglées partout ; aucun secret dans le dépôt (gitleaks vert).
- Scans, attaques et tests de charge uniquement sur le lab, bornés par la politique de tests d'AWS : ni déni de service, ni saturation.
- `terraform apply` et `destroy`, `aws`, `az`, `ssh`, `ansible-playbook` sur un inventaire distant et `kubectl apply` sur un cluster distant sont lancés par le formateur.
- Un ticket passe à `terminé` quand chaque critère d'acceptation a sa preuve ; mettre à jour [backlog-status.md](backlog-status.md).
