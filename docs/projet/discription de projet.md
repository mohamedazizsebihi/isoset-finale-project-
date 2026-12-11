# SecureShop Platform — Description du projet

> Projet fil rouge de la formation **DevOps & Cybersécurité** (niveau intermédiaire).
> Version 1.5 — 10/12/2026 (revue de cohérence)

---

## 1. Contexte et objectif

Les élèves déploient, sécurisent et automatisent une mini-plateforme e-commerce en microservices, **de l'infrastructure (AWS) jusqu'à la production (Kubernetes)**.

L'application est volontairement simple. Le travail porte surtout sur :

- l'infrastructure as code (Terraform),
- la configuration et le durcissement des serveurs (Ansible, Linux),
- l'exposition sécurisée des services (Nginx),
- le déploiement conteneurisé (Kubernetes),
- l'intégration de la sécurité et des tests à chaque étape (DevSecOps),
- la gestion centralisée des identités et des accès (Microsoft Entra ID fédéré à AWS).

Le projet s'inscrit dans un **scénario d'entreprise réaliste** (SecureShop SAS, Projet Phoenix) décrit dans `scenario entreprise.md`.

## 2. Scénario d'entreprise : SecureShop SAS, Projet Phoenix

*Entreprise, personnes et chiffres fictifs. Le détail (personnages, modèle d'accès, calendrier, RACI, indicateurs) est dans `scenario entreprise.md`.*

SecureShop SAS est une place de marché française d'accessoires high-tech (90 personnes, 40 000 clients actifs, environ 15 000 commandes par mois). Sa plateforme est un monolithe sur deux serveurs dédiés, administré à la main. Un audit interne, lancé après un incident, a relevé quatre constats :

| # | Constat | Exigence qui en découle |
|---|---|---|
| 1 | Bourrage d'identifiants sur `/login` : 312 comptes clients compromis | CDN et WAF, rate limiting, alerte sur les échecs de connexion |
| 2 | Trois heures d'indisponibilité au dernier Black Friday | Cache Redis, Kubernetes et autoscaling, tests de charge |
| 3 | Accès d'un ancien salarié encore actifs cinq mois après son départ, mots de passe d'administration partagés | Identité centralisée, MFA, aucun compte partagé, revues d'accès |
| 4 | L'assureur cyber exige des preuves : MFA, journaux d'audit, revues d'accès | Traçabilité (CloudTrail), accès privilégiés temporaires, rapports d'audit |

Les élèves forment la **squad Phoenix**, mandatée par la direction des systèmes d'information pour reconstruire la plateforme sur AWS avant le prochain Black Friday. Le formateur joue la direction (DSI), le RSSI et la DPO ; pour la finale, un binôme joue le **cabinet d'audit externe** face au lab d'un autre binôme. Les promotions vers `dev` passent par un comité de changement joué par le formateur.

## 3. Objectifs pédagogiques

À la fin du projet, l'élève sait :

| # | Compétence | Preuve attendue |
|---|---|---|
| 1 | Administrer un serveur Linux de façon sécurisée | Runbook + score Lynis avant/après |
| 2 | Décrire une infra AWS en code, de façon reproductible | `terraform plan/apply` propres, état distant |
| 3 | Automatiser la configuration avec des rôles Ansible idempotents | Tests Molecule verts, 2ᵉ exécution = 0 changement |
| 4 | Configurer Nginx en reverse proxy sécurisé | Headers, TLS, rate limiting vérifiés |
| 5 | Développer et tester deux services (Python, Go) | Couverture ≥ 70 %, tests automatisés |
| 6 | Déployer et durcir une application sur Kubernetes | NetworkPolicies, RBAC, PSA `restricted` |
| 7 | Intégrer des scans de sécurité dans un pipeline CI/CD | Pipeline bloquant sur CVE critique / secret détecté |
| 8 | Attaquer et défendre (Red/Blue Team) | Rapport de vulnérabilités + correctifs |
| 9 | Protéger une application avec un CDN et un WAF, et verrouiller l'origine | Règles Cloudflare versionnées en Terraform, origine inaccessible en direct |
| 10 | Accélérer une API avec un cache Redis sécurisé | Cache-aside testé (réussite, expiration, invalidation), fonctionnement dégradé sans Redis |
| 11 | Gérer les identités d'entreprise : annuaire central fédéré à AWS, groupes, MFA, accès privilégiés, cycle de vie | SSO et SCIM fonctionnels, matrice de droits testée, scénarios d'arrivée, de mobilité et de départ rejoués |
| 12 (bonus) | Automatiser le cycle de vie des identités et les revues d'accès avec une plateforme de gouvernance (midPoint) | Arrivée, mobilité et départ pilotés par un fichier RH, campagne de revue d'accès documentée |

## 4. Périmètre fonctionnel de l'application

### 4.1 Service `api-python` (FastAPI)

| Endpoint | Méthode | Description | Auth |
|---|---|---|---|
| `/auth/register` | POST | Création de compte | Non |
| `/auth/login` | POST | Authentification, retourne un JWT | Non |
| `/auth/logout` | POST | Déconnexion, révoque les jetons du client (`token_version`) | Utilisateur |
| `/products` | GET | Liste du catalogue | Non |
| `/products` | POST | Création d'un produit | `catalog-manager` ou `admin` (SSO Entra ID) |
| `/products/{id}` | PUT | Modification d'un produit | `catalog-manager` ou `admin` (SSO Entra ID) |
| `/orders` | POST | Création d'une commande | Utilisateur |
| `/orders/{id}` | GET | Détail d'une commande | Propriétaire, `support` ou `admin` |
| `/healthz`, `/readyz` | GET | Sondes liveness / readiness | Non |
| `/metrics` | GET | Métriques Prometheus | Interne |

Données : PostgreSQL (tables `users`, `products`, `orders`, `order_items`).

Deux types d'identités : les **clients** de la boutique s'authentifient par `/auth/login` (JWT propre à l'API) ; le **personnel et les prestataires** accèdent aux endpoints d'administration avec un jeton Microsoft Entra ID, dont l'API valide la signature, l'émetteur, l'audience et les rôles applicatifs (`support`, `catalog-manager`, `admin`).

Cache : le catalogue (`GET /products`) est mis en cache dans Redis selon le schéma cache-aside (durée de vie courte, invalidation à chaque création ou modification de produit). Les réponses publiques portent un `Cache-Control` adapté ; les réponses privées (`/auth/*`, `/orders*`) sont en `no-store`. Si Redis est indisponible, l'API lit directement en base.

### 4.2 Service `collector-go`

Petit service Go qui reçoit les événements métier et de sécurité émis par l'API (`LoginSucceeded`, `LoginFailed`, `OrderCreated`) et les expose en métriques Prometheus.

| Endpoint | Méthode | Description |
|---|---|---|
| `/events` | POST | Réception d'un événement JSON |
| `/metrics` | GET | Compteurs par type d'événement |
| `/healthz` | GET | Sonde de santé |

Bonus : CLI Go `cloudcheck` qui audite une cible du lab (expiration TLS, headers de sécurité, ports ouverts).

### 4.3 Frontend (optionnel)

Un frontend Next.js peut être fourni **déjà écrit** (catalogue + login). Les élèves ne le développent pas : ils le conteneurisent, le déploient et le sécurisent (CSP, variables d'environnement, `npm audit`).

## 5. Pile technologique

| Domaine | Technologies |
|---|---|
| Cloud | AWS : Organizations, VPC, EC2, RDS, S3, ECR, IAM Identity Center, CloudTrail, CloudWatch, EKS (ou k3s sur EC2) |
| Identité | Microsoft Entra ID (tenant gratuit pour les utilisateurs, les groupes et le SSO ; l'affectation de groupes à l'application AWS, l'accès conditionnel et PIM exigent P1 ou P2 : essai P2 de 30 jours activé au début du module M0), fédération SAML et provisioning SCIM vers AWS IAM Identity Center, provider Terraform `azuread` ; en option, midPoint (plateforme open source de gouvernance des identités) pour piloter le cycle de vie depuis un fichier RH |
| Poste de travail | Git, AWS CLI, Azure CLI (connexion à Entra ID), Terraform, Ansible, kubectl, client SSH (aucune VM ni cluster local) |
| Système | Linux (Debian/Ubuntu LTS), systemd, nftables/ufw, SSH, cron |
| IaC | Terraform (modules, backend S3 avec verrouillage) |
| Configuration | Ansible (rôles, Molecule, ansible-lint) |
| Edge, CDN et WAF | Cloudflare (DNS proxifié, CDN, WAF, rate limiting), configuré avec le provider Terraform Cloudflare |
| Reverse proxy | Nginx (edge) et Traefik (ingress du cluster) |
| Cache | Redis en conteneur, déployé dans Kubernetes |
| Applications | Python 3 (FastAPI, SQLAlchemy, Pydantic), Go (net/http, prometheus client) |
| Conteneurs | Docker (multi-stage, non-root), registre ECR |
| Orchestration | Kubernetes, Kustomize ou Helm |
| CI/CD | GitHub Actions |
| Observabilité | Prometheus, Grafana, CloudWatch Logs |

> **Azure :** Azure ne sert qu'à l'identité (Microsoft Entra ID). Aucune charge applicative ne tourne sur Azure ; tout le déploiement est sur AWS.
>
> **Note :** le contrôleur communautaire ingress-nginx est retiré depuis mars 2026 (plus de correctifs de sécurité). Traefik, maintenu et livré par défaut avec k3s, est utilisé à la place.

## 6. Outils de sécurité

| Phase | Outils |
|---|---|
| Code | Bandit, Semgrep, gitleaks |
| IaC | Checkov (ou tfsec), Trivy config |
| Configuration serveur | ansible-lint, Lynis, (option) OpenSCAP |
| Conteneurs | Hadolint, Trivy image |
| Kubernetes | kube-bench, kubeconform, Kyverno ou OPA/Conftest, (option) Falco |
| Application | OWASP ZAP baseline, nmap |
| Hôte | fail2ban, auditd, unattended-upgrades |
| Edge et WAF | Cloudflare WAF (domaine réel), Nginx + ModSecurity ou Coraza avec OWASP CRS (lab) |
| Cache | Scénarios de cache poisoning et de web cache deception (lab) |
| Identité | Journaux de connexion Entra ID, CloudTrail, rapport d'identifiants IAM, revues d'accès |

## 7. Outils de test

| Niveau | Outils |
|---|---|
| Unitaire | pytest + coverage, `go test` |
| IaC | `terraform validate`, `terraform test` (ou Terratest) |
| Ansible | Molecule + testinfra |
| Kubernetes | kubeconform, tests de NetworkPolicy, `kubectl rollout status` |
| Intégration / smoke | scripts pytest ou curl, tests de bout en bout |
| Charge | k6 ou Locust |
| Sécurité dynamique | OWASP ZAP baseline, nmap |
| WAF et cache | ModSecurity/Coraza + CRS, `proxy_cache` Nginx, tests de réussite/expiration/invalidation Redis (lab) |

## 8. Architecture (résumé)

Le détail complet (schémas, UML, design système) se trouve dans `architecture.html`.

```
Internet → Cloudflare (DNS, CDN, WAF) → Nginx edge (EC2, durci) → Traefik → api-python → PostgreSQL (RDS)
                                                                                ├──→ Redis (cache, conteneur)
                                                                                └──→ collector-go → /metrics → Prometheus
Bastion SSH (subnet public) → administration de l'edge et du cluster

Identité : Microsoft Entra ID → SAML + SCIM → AWS IAM Identity Center → permission sets par compte (AWS Organizations : OU Security, Lab, Dev)
```

Réseau : VPC `10.20.0.0/16`, 2 subnets publics, 2 subnets privés « app », 2 subnets privés « data ». La base de données n'est jamais exposée à Internet.

L'origine (Nginx) n'accepte que le trafic de Cloudflare : security group limité aux plages IP de Cloudflare et Authenticated Origin Pulls. Redis est un conteneur du cluster, joignable uniquement par l'API (ClusterIP et NetworkPolicy).

Les images sont publiées une seule fois dans ECR (compte `dev`) et lues par le cluster du lab grâce à une politique de dépôt. Les dépôts ECR ont leur propre état Terraform et survivent à la destruction de `dev` en fin de séance. Le CI déploie dans un lab éphémère qui lui est propre (état Terraform séparé), puis dans `dev`, en atteignant l'API du cluster par Session Manager.

**Limites assumées de l'architecture de formation :** un seul edge, une seule NAT et un seul serveur k3s sont des points uniques de défaillance. Ils sont acceptables pour la formation, mais ne garantissent pas l'objectif de disponibilité de 99,5 % du scénario. En production : edge dans un groupe Auto Scaling sur deux zones (ou ALB), une NAT par zone, trois serveurs k3s ou EKS, RDS Multi-AZ.

Les humains ne se connectent à AWS que par le SSO d'entreprise (Entra ID, MFA) : pas d'utilisateur IAM local, pas de clé d'accès longue durée. Les droits sont accordés à des groupes (permission sets) par compte.

## 9. Environnements : `lab` (sandbox AWS) et `dev`

Tout s'exécute sur AWS : aucune VM, aucun cluster ni émulateur n'est installé sur le poste des élèves. Le poste ne contient que les outils (Git, AWS CLI, Terraform, Ansible, kubectl, client SSH).

| | `lab` (sandbox) | `dev` |
|---|---|---|
| Rôle | Tests de charge, scans, attaques, finale Red/Blue | Déploiement de référence, validation fonctionnelle |
| Réseau | VPC `10.30.0.0/16`, aucun peering ni route vers `dev` | VPC `10.20.0.0/16` |
| Edge | EC2 Nginx avec ModSecurity ou Coraza (OWASP CRS) et `proxy_cache` pour reproduire le WAF et le CDN | EC2 Nginx derrière Cloudflare |
| Cloudflare | Non (accès direct à l'edge depuis l'IP d'administration) | Oui (DNS proxifié, CDN, WAF) |
| Cluster | k3s sur EC2 | k3s sur EC2 ou EKS |
| Base de données | PostgreSQL en conteneur | RDS PostgreSQL |
| Redis | Conteneur dans le cluster | Conteneur dans le cluster |
| Cycle de vie | Créé à la demande, arrêt automatique le soir, détruit après usage | Détruit en fin de séance, sauf les dépôts ECR (état Terraform séparé) |
| Tests autorisés | Tous, dans la limite de la politique AWS | Non intrusifs : `plan`, `apply`, smoke tests |

**Règle du lab : tous les tests de charge, scans de vulnérabilités et attaques s'exécutent contre l'environnement `lab`, jamais contre `dev`, ni contre le domaine protégé par Cloudflare, ni contre une cible tierce.** La configuration Cloudflare se valide par `terraform validate`, `terraform plan` et revue de code ; son WAF et son CDN sont reproduits dans le lab par Nginx.

Les contrôles qui ne créent aucun serveur (lint, tests unitaires, scans statiques, Molecule avec conteneurs Docker, `terraform validate` et `terraform test` avec providers simulés) s'exécutent dans le CI.

**Politique de tests d'AWS.** AWS autorise les tests de sécurité des ressources de son propre compte, sans accord préalable, pour une liste de services permis (dont EC2). Sont interdits : le déni de service (réel ou simulé), la saturation de ports ou de protocoles et la saturation de requêtes, y compris sur une connexion ou une API. Les tests de brute force et de charge sont donc bornés : quelques tentatives pour vérifier fail2ban ou le rate limiting, et une charge réaliste, jamais une saturation. La politique en vigueur est à vérifier avant chaque session.

### Maîtrise des coûts AWS

- Un compte AWS `lab` et un compte `dev` par binôme, créés dans l'AWS Organization du formateur (OU `Lab` et `Dev`), avec tags `owner`, `project` et `env`. Les comptes sont réutilisés d'une session à l'autre après nettoyage : AWS limite le nombre de comptes (10 par défaut) et le nombre de fermetures par période de 30 jours.
- AWS Budgets avec alertes à 50 % et 80 %.
- Arrêt automatique des instances le soir (EventBridge Scheduler) et `terraform destroy` du `lab` après chaque séance.
- Petits types d'instances (t3.micro pour le bastion, t3.small pour l'edge, t3.medium pour k3s) ; le control plane EKS est facturé à l'heure, k3s est l'option économique.
- Pas de NAT Gateway dans le lab (instances en subnet public avec groupes de sécurité restrictifs) ; une seule NAT, ou une NAT instance, dans `dev`.
- Les adresses IPv4 publiques sont facturées : n'en attribuer qu'aux instances qui en ont besoin.
- Estimer le coût avec le calculateur de prix AWS avant chaque séance.

## 10. Structure du dépôt

```
secureshop/
├── infra/terraform/
│   ├── modules/{network,compute,data,registry,k8s,iam,cloudflare}/
│   └── envs/{lab,dev,registry}/   # registry : dépôts ECR du compte dev, état séparé et permanent
├── ansible/
│   ├── inventories/
│   ├── roles/{hardening,nginx,fail2ban,auditd}/
│   ├── playbooks/
│   └── molecule/
├── apps/
│   ├── api-python/        # FastAPI + tests pytest
│   ├── collector-go/      # service Go + tests
│   └── frontend-next/     # optionnel, fourni
├── k8s/
│   ├── base/
│   └── overlays/{lab,dev}/
├── security/              # configs Checkov, Trivy, ZAP, politiques Kyverno
├── tests/{load,e2e,k8s}/
├── .github/workflows/
└── docs/                  # runbooks, ADR, identité, rapport Red/Blue
```

Le code d'identité vit dans un dépôt partagé distinct, `secureshop-identity`, appliqué par le formateur : il agit sur le tenant Entra ID et sur le compte de gestion AWS, auxquels les binômes n'ont pas accès.

```
secureshop-identity/
├── entra/       # utilisateurs et groupes
├── aws-sso/     # permission sets et affectations
└── midpoint/    # module optionnel M7
```

## 11. Modules et livrables

| Module | Thème | Livrable principal |
|---|---|---|
| M0 | Identité et accès | Landing zone AWS, tenant Entra ID, SSO et SCIM vers AWS, matrice de droits, MFA et accès privilégié, scénarios arrivée/mobilité/départ |
| M1 | Fondations Linux et Git | Serveur durci à la main + runbook |
| M2 | Terraform | VPC, bastion, SG, IAM, état distant, configuration Cloudflare (DNS, WAF, cache) ; Checkov au vert |
| M3 | Ansible + Nginx | Rôles idempotents testés avec Molecule ; Nginx verrouillé sur Cloudflare avec WAF (ModSecurity) sur l'edge du lab ; Lynis avant/après |
| M4 | Applications Python et Go | Deux images Docker sans CVE critique, tests verts, cache Redis dans l'API |
| M5 | Kubernetes | Manifests/chart, Traefik, Redis, NetworkPolicies, RBAC, HPA |
| M6 | CI/CD et finale Red/Blue | Pipeline complet + rapport de vulnérabilités et correctifs |
| M7 (optionnel) | Gouvernance des identités (midPoint) | Fichier RH source de vérité, cycle de vie automatisé vers Entra ID, campagne de revue d'accès |

Durée : **30 jours calendaires** (4 sprints d'une semaine, puis une clôture), alignés sur l'essai Entra ID P2 à activer le J1. Tous les P0 sont engagés ; les P1 sont réalisés selon la capacité du binôme. Le plan détaillé (sprints, chemin critique, prérequis du formateur) est au début de `ticket.md`. Le module M7 (midPoint) est présenté en démonstration par le formateur.

## 12. Exigences de sécurité (baseline)

- SSH : clés uniquement, root désactivé, port d'administration filtré.
- Aucun secret en clair dans le dépôt (gitleaks bloquant).
- Security groups en moindre privilège ; RDS en subnet privé et chiffré.
- Nginx : TLS 1.2+, HSTS, `X-Content-Type-Options`, `X-Frame-Options`, CSP, rate limiting.
- Conteneurs : utilisateur non-root, système de fichiers en lecture seule quand possible, pas de `latest`.
- Kubernetes : namespace dédié, Pod Security `restricted`, NetworkPolicy `default-deny`, `ServiceAccount` dédié par service.
- Mots de passe hachés (argon2 ou bcrypt), JWT à durée courte, révocation par `token_version` en base (jamais dans un cache évinçable), message d'erreur de connexion identique pour tous les échecs.
- Cloudflare : TLS « Full (strict) » avec certificat Cloudflare Origin CA sur l'edge, WAF activé (Free Managed Ruleset sur le plan gratuit), rate limiting sur la connexion, origine accessible uniquement depuis les IP Cloudflare.
- Redis : ACL et mot de passe en Secret, service ClusterIP, NetworkPolicy, aucune donnée sensible mise en cache.
- Identité : accès humains uniquement par SSO avec MFA ; aucun utilisateur IAM local ni clé d'accès longue durée ; groupes plats ; comptes d'urgence protégés et surveillés ; accès d'administration limité dans le temps ; revues d'accès documentées.

## 13. Exigences de test (baseline)

- Couverture unitaire ≥ 70 % sur l'API Python, tests Go sur les handlers.
- Tests Molecule sur chaque rôle Ansible (converge, idempotence, verify).
- `terraform validate` et `terraform test` en CI.
- Smoke tests après chaque déploiement.
- Un test de charge de référence (k6 ou Locust), exécuté sur le lab, avec une charge bornée.
- Tests de cache : réussite, expiration, invalidation, indisponibilité de Redis, absence de mise en cache des réponses privées.
- Tests WAF sur le lab : charges SQLi et XSS bloquées par ModSecurity/Coraza avec OWASP CRS.
- Tests d'identité : matrice de droits vérifiée par script, jetons OIDC invalides refusés (émetteur, audience, expiration), scénario de départ rejoué.

## 14. Charte éthique et légale

- Les scans offensifs et attaques se font **uniquement sur l'environnement `lab`** de l'élève ou de son binôme (ou du binôme cible pendant la finale, avec des règles d'engagement signées).
- Les tests respectent la politique de tests de sécurité d'AWS : pas de déni de service ni de saturation de ports, de protocoles ou de requêtes.
- Les tests d'identité ne visent que le tenant et les comptes fictifs du projet ; les règles d'engagement de Microsoft s'appliquent (tests sur son propre tenant, pas de déni de service).
- Interdiction de scanner ou d'attaquer toute cible tierce, y compris des services AWS qui ne sont pas à soi, et le domaine réel protégé par Cloudflare.
- Toute vulnérabilité découverte est documentée et corrigée dans le dépôt.

## 15. Évaluation

| Axe | Poids | Critères |
|---|---|---|
| Infrastructure as Code | 15 % | Modularité, reproductibilité, sécurité des ressources |
| Automatisation | 15 % | Idempotence, tests Molecule, lisibilité des rôles |
| Sécurité | 25 % | Durcissement, scans intégrés, correctifs de la finale |
| Identité et accès | 10 % | SSO et SCIM, matrice de droits, MFA, scénarios de cycle de vie |
| Tests et qualité | 15 % | Couverture, pipeline, smoke tests |
| Documentation | 10 % | Runbooks, ADR, README |
| Finale Red/Blue | 10 % | Qualité du rapport, pertinence des correctifs |

Le module M7 (midPoint) est optionnel : il peut compléter l'axe « Identité et accès » ou donner des points bonus.

## 16. Prérequis des élèves

- Bases de la ligne de commande Linux et de Git.
- Notions de réseau (IP, ports, DNS, TCP/HTTP).
- Notions de programmation (Python de préférence).
- Notions de Docker.
- Un compte `lab` et un compte `dev` AWS par binôme (fournis par le formateur dans son organisation), un compte dans le tenant Microsoft Entra ID du formateur (invitation), et un poste avec Git, AWS CLI, Azure CLI, Terraform, Ansible (sous Windows via WSL2), kubectl et un client SSH.
- Pour le formateur : un tenant Microsoft Entra ID (l'abonnement Azure gratuit suffit), une AWS Organization et l'essai Entra ID P2 (30 jours, non renouvelable) à activer au début du module M0 ; au-delà, quelques licences Entra ID P1 ou la configuration de repli du ticket ID-003. Quota AWS Organizations : 10 comptes par défaut, à relever avant la formation (2 comptes par binôme, plus `audit-logs` et `platform`). Pour le module optionnel M7, une instance EC2 dédiée dans un compte `platform` (outils partagés).
- Un domaine géré dans Cloudflare (fourni par le formateur ou personnel) pour le module Cloudflare ; sans domaine, ce module s'arrête à `terraform validate` et à la revue de code.

## 17. Glossaire

| Terme | Définition |
|---|---|
| IaC | Infrastructure as Code : infrastructure décrite et versionnée en fichiers |
| Idempotence | Rejouer une automatisation ne change rien si l'état est déjà conforme |
| PSA | Pod Security Admission : contrôle de sécurité des pods dans Kubernetes |
| ADR | Architecture Decision Record : trace d'une décision d'architecture |
| SSO | Single Sign-On : une seule connexion pour accéder à plusieurs services |
| SAML | Protocole de fédération d'identité utilisé pour la connexion SSO à AWS |
| SCIM | Protocole de synchronisation automatique des utilisateurs et des groupes entre l'annuaire et un service |
| MFA | Authentification multifacteur |
| PIM | Privileged Identity Management : accès d'administration accordé temporairement, sur demande justifiée |
| SCP | Service Control Policy : garde-fou AWS Organizations qui limite ce que les comptes peuvent faire |
| Permission set | Ensemble de droits AWS accordé à un groupe sur un compte (IAM Identity Center) |
| IGA | Identity Governance and Administration : gestion du cycle de vie des identités, des rôles et des revues d'accès |
| Certification | Campagne de revue d'accès : un responsable confirme ou retire chaque accès |
| Red/Blue Team | Équipe qui attaque / équipe qui défend et corrige |
| WAF | Web Application Firewall : filtre les requêtes HTTP malveillantes |
| CDN | Content Delivery Network : sert les contenus depuis un cache proche des utilisateurs |
| Cache-aside | L'application lit le cache, puis la source de données en cas d'absence, et remplit le cache |
