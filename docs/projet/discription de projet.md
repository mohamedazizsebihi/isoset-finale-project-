# SecureShop Platform — Description du projet

> Projet fil rouge de la formation **DevOps & Cybersécurité** (niveau intermédiaire).
> Version 1.7 — 15/12/2026 (haute disponibilité, ADR-24)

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
| 11 | Gérer les identités d'entreprise : annuaire central fédéré à AWS, groupes, MFA, accès privilégiés, cycle de vie | SSO SAML vers les rôles IAM fonctionnel, matrice de droits testée, MFA, scénarios d'arrivée, de mobilité et de départ rejoués |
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
| Cloud | AWS, un seul compte sur l'offre gratuite « Free plan » : VPC (NAT Gateways), EC2 (k3s sur EC2, Auto Scaling des edges), Elastic Load Balancing (ALB), ACM (certificat importé), ECR, S3, IAM (fournisseur SAML, rôles fédérés), Systems Manager (Session Manager, Parameter Store), CloudTrail, CloudWatch, EventBridge Scheduler, AWS Budgets ; RDS en option, désactivé par défaut |
| Identité | Microsoft Entra ID (tenant gratuit de l'abonnement Azure gratuit pour les utilisateurs, les groupes, le SSO et le MFA par *security defaults* ; l'affectation de groupes à l'application AWS, l'accès conditionnel et PIM exigent P1 ou P2 : essai P2 de 30 jours, optionnel, activé au début du module M0 ; sans lui, les rôles s'affectent par utilisateur), fédération SAML directe vers des rôles IAM du compte (application « AWS Single-Account Access »), provider Terraform `azuread` ; en option, midPoint (plateforme open source de gouvernance des identités) pour piloter le cycle de vie depuis un fichier RH |
| Poste de travail | Git, AWS CLI, Azure CLI (connexion à Entra ID), Terraform, Ansible, kubectl, client SSH (aucune VM ni cluster local) |
| Système | Linux (Debian/Ubuntu LTS), systemd, nftables/ufw, SSH, cron |
| IaC | Terraform (modules, backend S3 avec verrouillage natif `use_lockfile`) |
| Configuration | Ansible (rôles, Molecule, ansible-lint) |
| Edge, CDN et WAF | Cloudflare (DNS proxifié, CDN, WAF, rate limiting), configuré avec le provider Terraform Cloudflare, si un domaine est disponible |
| Répartition de charge et reverse proxy | Application Load Balancer (entrée), Nginx (deux edges en Auto Scaling) et Traefik (ingress du cluster) |
| Cache | Redis en conteneur, déployé dans Kubernetes |
| Applications | Python 3 (FastAPI, SQLAlchemy, Pydantic), Go (net/http, prometheus client) |
| Conteneurs | Docker (multi-stage, non-root), registre Amazon ECR privé (tags immuables, scan à l'envoi), images référencées par digest |
| Orchestration | Kubernetes (k3s sur EC2 : trois serveurs en etcd embarqué et un agent ; k3d dans le CI), Kustomize ou Helm |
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
| Edge et WAF | Cloudflare WAF (domaine réel, si disponible), Nginx + ModSecurity ou Coraza avec OWASP CRS (lab) |
| Cache | Scénarios de cache poisoning et de web cache deception (lab) |
| Identité | Journaux de connexion Entra ID, CloudTrail, rapport d'identifiants IAM, revues d'accès |

## 7. Outils de test

| Niveau | Outils |
|---|---|
| Unitaire | pytest + coverage, `go test` |
| IaC | `terraform validate`, `terraform test` (ou Terratest) |
| Ansible | Molecule + testinfra |
| Kubernetes | kubeconform, tests de NetworkPolicy, `kubectl rollout status`, cluster k3d éphémère dans le CI |
| Intégration / smoke | scripts pytest ou curl, tests de bout en bout |
| Charge | k6 ou Locust |
| Sécurité dynamique | OWASP ZAP baseline, nmap |
| WAF et cache | ModSecurity/Coraza + CRS, `proxy_cache` Nginx, tests de réussite/expiration/invalidation Redis (lab) |

## 8. Architecture (résumé)

Le détail complet (schémas, UML, design système) se trouve dans `architecture.html`.

```
Internet → Cloudflare (DNS, CDN, WAF) → ALB (subnets publics a/b, HTTPS, mTLS) → 2 edges Nginx (Auto Scaling, zones a/b, durcis)
         → Traefik → api-python → PostgreSQL (conteneur, zone a)
                                ├──→ Redis (cache, conteneur)
                                └──→ collector-go → /metrics → Prometheus
Sortie Internet des subnets privés « app » : une NAT Gateway par zone
Cluster k3s : 3 serveurs (etcd embarqué, zones a, b, a) et 1 agent (zone b), en subnets privés « app »
Bastion (subnet public a, t3.micro) → accès SSH de secours ; l'administration normale passe par Session Manager
Images : ECR privé (état Terraform `registry`) ← CI par OIDC (`ci-publish`) ; nœuds par `ecr-credential-provider`

Cloudflare : seulement si un domaine est disponible ; sinon, l'ALB n'est joignable que depuis l'IP d'administration
Identité : Microsoft Entra ID → SAML (« AWS Single-Account Access ») → rôles IAM du compte, bornés par une permission boundary
```

Réseau, même topologie pour `lab` (`10.30.0.0/16`) et `dev` (`10.20.0.0/16`) : 2 subnets publics, 2 subnets privés « app », 2 subnets privés « data », sur deux zones. Les subnets publics portent l'ALB, une NAT Gateway par zone (chacune avec son adresse Elastic IP) et le bastion (zone a). Chaque subnet privé « app » sort vers Internet par la NAT Gateway de sa zone ; les subnets « data » n'ont aucune route vers Internet. Le bastion (t3.micro) n'est plus une instance NAT : il ne sert que d'accès SSH de secours. Les deux edges Nginx (t3.small, groupe Auto Scaling sur les deux zones) et le cluster k3s (3 serveurs et 1 agent en t3.small) sont en subnets privés « app », sans IPv4 publique. La base de données n'est jamais exposée à Internet.

Le verrouillage de l'origine est porté par l'ALB : TLS mutuel en mode `verify` avec le certificat d'Authenticated Origin Pulls de Cloudflare (`dev` avec un domaine) ou la CA de test (lab), et `sg-alb` limité aux plages IP de Cloudflare, lues par Terraform (`dev` avec un domaine), ou à l'IP d'administration (lab, `dev` sans domaine). Les edges n'acceptent que le trafic de l'ALB. Redis est un conteneur du cluster, joignable uniquement par l'API (ClusterIP et NetworkPolicy).

Les images sont publiées dans deux dépôts Amazon ECR privés (`secureshop-api`, `secureshop-collector`), à tags immuables et scannés à l'envoi, dans un état Terraform `registry` qui n'est pas détruit après les séances. Elles sont taguées par le SHA du commit et référencées par digest dans les overlays Kustomize. Le CI les construit, les scanne et les teste dans un cluster k3d éphémère, créé dans le runner GitHub Actions (smoke tests, tests de NetworkPolicy, ZAP baseline : aucun de ces tests ne vise AWS), puis, sur `main` et seulement si tout est vert, les pousse sur ECR avec le rôle OIDC `ci-publish`. Les nœuds k3s les tirent avec le rôle de leur instance, par `ecr-credential-provider`, sans identifiant stocké. La promotion vers `dev` passe par un rôle OIDC et atteint l'API du cluster par Session Manager ; le formateur déploie dans le lab de la même façon.

**Limites assumées de l'architecture de formation (ADR-24) :** l'entrée (ALB et deux edges), la sortie Internet (une NAT Gateway par zone) et le control plane (trois serveurs k3s) survivent à la perte d'une instance ou d'une zone. PostgreSQL en conteneur, épinglé en zone a, reste le dernier point unique de défaillance ; la perte de la zone a fait aussi perdre le quorum etcd (deux serveurs sur trois), le cluster servant alors les pods déjà lancés sans accepter de changement. L'objectif de disponibilité de 99,5 % du scénario reste donc un objectif de la variante de production. `lab` et `dev` partagent un seul compte AWS : leur isolation repose sur deux VPC sans route entre eux, deux états Terraform, le tag `env` et des droits IAM cloisonnés par ce tag ; elle est plus faible qu'avec deux comptes. Variante de production, présentée au comité et non déployée : AWS Organizations avec un compte par environnement, IAM Identity Center avec SCIM, RDS Multi-AZ, trois serveurs k3s sur trois zones ou EKS, AWS WAF si Cloudflare n'est pas retenu.

Les humains ne se connectent à AWS que par le SSO d'entreprise (Entra ID, MFA), par une fédération SAML directe vers des rôles IAM : pas d'utilisateur IAM local, pas de clé d'accès longue durée. Chaque groupe Entra ID correspond à un rôle IAM ; la session porte le nom de la personne, ce qui garde la traçabilité dans CloudTrail. Une politique de garde-fous, attachée comme permission boundary à chaque rôle, limite la région, protège CloudTrail et interdit les services hors offre gratuite.

## 9. Environnements : `lab` (sandbox AWS) et `dev`

Tout s'exécute sur AWS, dans un seul compte sur l'offre gratuite, sauf le cluster éphémère du CI, qui tourne dans le runner GitHub Actions : aucune VM, aucun cluster ni émulateur n'est installé sur le poste des élèves. Le poste ne contient que les outils (Git, AWS CLI, Terraform, Ansible, kubectl, client SSH).

| | `lab` (sandbox) | `dev` |
|---|---|---|
| Rôle | Tests de charge, scans, attaques, finale Red/Blue | Déploiement de référence, validation fonctionnelle |
| Réseau | VPC `10.30.0.0/16`, aucun peering ni route vers `dev` | VPC `10.20.0.0/16` |
| Sortie Internet des subnets privés | Une NAT Gateway par zone | Une NAT Gateway par zone |
| Entrée | ALB (HTTPS 443, redirection 80 vers 443, mTLS avec la CA de test), `sg-alb` limité à l'IP d'administration | ALB (HTTPS 443, mTLS avec le certificat d'Authenticated Origin Pulls), `sg-alb` limité aux plages IP de Cloudflare si un domaine existe ; sinon, comme le lab |
| Edge | Deux EC2 Nginx (t3.small) en Auto Scaling sur deux zones, en subnets privés, avec ModSecurity ou Coraza (OWASP CRS) et `proxy_cache` pour reproduire le WAF et le CDN | Deux EC2 Nginx (t3.small) en Auto Scaling sur deux zones, en subnets privés, derrière l'ALB |
| Cloudflare | Non (accès direct à l'ALB depuis l'IP d'administration) | Oui si un domaine existe (DNS proxifié, CDN, WAF) ; sinon non |
| Cluster | k3s sur EC2 : 3 serveurs (etcd embarqué) et 1 agent t3.small en subnets privés, sur deux zones | k3s sur EC2 : 3 serveurs (etcd embarqué) et 1 agent t3.small en subnets privés, sur deux zones |
| Base de données | PostgreSQL en conteneur | PostgreSQL en conteneur ; le module RDS reste dans le code, désactivé par défaut (`enable_rds = false`) |
| Redis | Conteneur dans le cluster | Conteneur dans le cluster |
| Cycle de vie | Créé à la demande, `terraform destroy` obligatoire à la fin de chaque séance | Créé à la demande, `terraform destroy` obligatoire à la fin de chaque séance, reconstruit pour la démonstration finale puis détruit ; données PostgreSQL rechargées depuis le jeu de données |
| Tests autorisés | Tous, dans la limite de la politique AWS | Non intrusifs : `plan`, `apply`, smoke tests |

**Règle du lab : tous les tests de charge, scans de vulnérabilités et attaques s'exécutent contre l'environnement `lab`, jamais contre `dev`, ni contre le domaine protégé par Cloudflare, ni contre une cible tierce.** La configuration Cloudflare se valide par `terraform validate`, `terraform plan` et revue de code ; sans domaine, par `terraform validate` et `terraform test` avec un provider simulé. Son WAF et son CDN sont reproduits dans le lab par Nginx.

Les contrôles qui ne créent aucun serveur (lint, tests unitaires, scans statiques, Molecule avec conteneurs Docker, `terraform validate` et `terraform test` avec providers simulés) s'exécutent dans le CI. Le CI déploie aussi l'application dans un cluster k3d éphémère, créé dans le runner, pour les smoke tests, les tests de NetworkPolicy et ZAP baseline ; il ne crée aucune ressource AWS.

**Politique de tests d'AWS.** AWS autorise les tests de sécurité des ressources de son propre compte, sans accord préalable, pour une liste de services permis (dont EC2). Sont interdits : le déni de service (réel ou simulé), la saturation de ports ou de protocoles et la saturation de requêtes, y compris sur une connexion ou une API. Les tests de brute force et de charge sont donc bornés : quelques tentatives pour vérifier fail2ban ou le rate limiting, et une charge réaliste, jamais une saturation. La politique en vigueur est à vérifier avant chaque session.

### Maîtrise des coûts AWS

Décisions de référence : `../adr/ADR-23-offre-gratuite.md` (offre gratuite) et `../adr/ADR-24-haute-disponibilite.md` (haute disponibilité, crédits).

- Un seul compte AWS sur l'offre gratuite « Free plan » par binôme, région `us-east-1` (la moins chère) : 100 $ de crédits à l'ouverture, jusqu'à 100 $ de plus par les activités guidées, valables 6 mois. **Les activités guidées sont un prérequis du J1** : le projet a besoin des 200 $. Aucune facture n'est possible : le compte se ferme quand les crédits sont épuisés ou au bout de 6 mois. Les preuves d'audit sont exportées avant sa fermeture. Tags `owner`, `project` et `env` sur toute ressource.
- Ne jamais rejoindre ou créer une AWS Organization, mettre en place AWS Control Tower, rejoindre l'AWS Partner Network, signer un contrat Professional Services ou un Enterprise Agreement, acheter AWS Skill Builder Team, ni désigner le compte HIPAA ou SEC (AWS Artifact) : chacune de ces actions fait passer le compte en offre payante, sans retour possible. Les Savings Plans, réservations et offres Marketplace payantes sont inaccessibles sur le Free plan. Liste de référence : ADR-23, section 1. L'ALB, les NAT Gateways, l'Auto Scaling et ECR consomment des crédits mais ne font pas passer le compte en offre payante (ADR-24).
- Ordre de grandeur : environ 0,30 $ par heure pour un environnement démarré (deux NAT Gateways et leurs adresses ≈ 0,10 $, quatre nœuds k3s t3.small ≈ 0,083 $, deux edges t3.small ≈ 0,042 $, ALB ≈ 0,040 $, bastion t3.micro ≈ 0,015 $, volumes EBS ≈ 0,015 $). 30 séances de 8 heures sur `lab`, avec `dev` démarré pendant la moitié d'entre elles, plus le trafic des NAT Gateways, le stockage ECR et S3, coûtent environ 115 $ : plus que les 100 $ de crédits initiaux, d'où le prérequis des activités guidées (200 $ au total, marge d'environ 85 $). Vérifier les tarifs avec le calculateur de prix AWS avant chaque séance.
- Types d'instance éligibles au Free plan uniquement : t3.micro pour le bastion, t3.small pour les edges et les nœuds k3s.
- Pas d'EKS, pas de RDS par défaut, pas de répartiteur de charge de type Network ou Gateway, pas de point de terminaison VPC d'interface ; AWS WAF et CloudFront exclus (Cloudflare et ModSecurity ou Coraza jouent ce rôle).
- IPv4 publiques par environnement : le bastion, l'ALB (deux adresses) et les deux Elastic IP des NAT Gateways, toujours attachées ; les edges et les nœuds n'en ont pas. Aucune adresse Elastic IP non attachée.
- Volumes EBS gp3 chiffrés avec la clé gérée par AWS, aucune clé KMS gérée par le client (ECR et S3 aussi) ; secrets dans SSM Parameter Store (niveau standard) plutôt que Secrets Manager ; pas d'ElastiCache, pas de GuardDuty.
- **`terraform destroy` de `lab` et de `dev` à la fin de chaque séance, obligatoire :** l'ALB et les NAT Gateways coûtent tant qu'ils existent, même instances arrêtées ; l'arrêt automatique du soir (EventBridge Scheduler) ne suffit plus. Un environnement oublié coûte environ 7 $ par jour. L'état `registry` (ECR) n'est pas détruit. `dev` est reconstruit le jour de la démonstration finale, puis détruit.
- AWS Budgets avec un budget mensuel de 150 $ (alertes à 50 %, 80 % et 100 %) et un budget quotidien de 8 $ (alerte à 100 %), qui signale un environnement oublié dès le lendemain ; solde des crédits sur la page « Free Tier » de la console, alertes de l'offre gratuite activées.

## 10. Structure du dépôt

```
secureshop/
├── infra/terraform/
│   ├── modules/{network,compute,data,k8s,iam,cloudflare}/
│   └── envs/{lab,dev,registry}/   # un état Terraform chacun ; registry (ECR) n'est pas détruit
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

Le code d'identité vit dans un dépôt partagé distinct, `secureshop-identity`, appliqué par le formateur : il agit sur le tenant Entra ID et sur la partie IAM du compte AWS, que les binômes ne modifient pas directement.

```
secureshop-identity/
├── entra/       # utilisateurs, groupes, application SAML et rôles applicatifs
├── aws-iam/     # fournisseur SAML, rôles IAM, garde-fous, CloudTrail, budgets, bucket d'état
└── midpoint/    # module optionnel M7 (Docker Compose sur le poste du formateur)
```

## 11. Modules et livrables

| Module | Thème | Livrable principal |
|---|---|---|
| M0 | Identité et accès | Socle du compte AWS sur l'offre gratuite (état Terraform, CloudTrail, garde-fous), tenant Entra ID, SSO SAML vers les rôles IAM, matrice de droits, MFA et accès privilégié, scénarios arrivée/mobilité/départ |
| M1 | Fondations Linux et Git | Serveur durci à la main + runbook |
| M2 | Terraform | VPC avec une NAT Gateway par zone, ALB et edges en Auto Scaling, bastion d'administration, SG, IAM, cluster k3s à trois serveurs, dépôts ECR (état `registry`), états distants, configuration Cloudflare (DNS, WAF, cache) si un domaine existe ; Checkov au vert |
| M3 | Ansible + Nginx | Rôles idempotents testés avec Molecule ; edges configurés par `ansible-pull` au démarrage, autres serveurs par inventaire dynamique ; origine verrouillée sur l'ALB (mTLS, IP réelle du client) avec WAF (ModSecurity) sur les edges du lab ; Lynis avant/après |
| M4 | Applications Python et Go | Deux images Docker sans CVE critique, tests verts, cache Redis dans l'API |
| M5 | Kubernetes | Manifests/chart, Traefik, Redis, NetworkPolicies, RBAC, HPA |
| M6 | CI/CD et finale Red/Blue | Pipeline complet + rapport de vulnérabilités et correctifs |
| M7 (optionnel) | Gouvernance des identités (midPoint) | Fichier RH source de vérité, cycle de vie automatisé vers Entra ID, campagne de revue d'accès |

Durée : **30 jours calendaires** (4 sprints d'une semaine, puis une clôture), alignés sur l'essai Entra ID P2, optionnel, à activer le J1. Tous les P0 sont engagés ; les P1 sont réalisés selon la capacité du binôme. Le plan détaillé (sprints, chemin critique, prérequis du formateur) est au début de `ticket.md`. Le module M7 (midPoint) est présenté en démonstration par le formateur.

## 12. Exigences de sécurité (baseline)

- SSH : clés uniquement, root désactivé, port d'administration filtré.
- Aucun secret en clair dans le dépôt (gitleaks bloquant).
- Security groups en moindre privilège ; PostgreSQL en subnet privé, sur un volume EBS chiffré, jamais exposé à Internet (RDS, s'il est activé : subnet privé « data » et chiffrement).
- Bastion : accès SSH de secours seulement (l'administration normale passe par Session Manager), durci et filtré à l'IP d'administration ; il n'est plus une instance NAT, donc sa compromission ne donne plus la sortie Internet du cluster (ADR-24).
- ALB : écouteur HTTPS avec la politique TLS `ELBSecurityPolicy-TLS13-1-2-2021-06`, TLS mutuel en mode `verify`, suppression des en-têtes invalides, protection contre la désynchronisation en mode le plus strict, journaux d'accès dans un bucket S3 chiffré ; clé privée du certificat importé dans ACM lue dans SSM Parameter Store.
- Nginx : TLS 1.2+, HSTS, `X-Content-Type-Options`, `X-Frame-Options`, CSP, rate limiting sur l'IP réelle du client (`X-Forwarded-For` accepté uniquement depuis le CIDR du VPC) ; edges sans IPv4 publique, joignables seulement par l'ALB.
- Images : dépôts ECR privés, tags immuables, scan à l'envoi ; publication par le seul rôle OIDC `ci-publish`, limité à `main` ; téléchargement par le rôle de l'instance, sans identifiant stocké.
- Conteneurs : utilisateur non-root, système de fichiers en lecture seule quand possible, pas de `latest`.
- Kubernetes : namespace dédié, Pod Security `restricted`, NetworkPolicy `default-deny`, `ServiceAccount` dédié par service.
- Mots de passe hachés (argon2 ou bcrypt), JWT à durée courte, révocation par `token_version` en base (jamais dans un cache évinçable), message d'erreur de connexion identique pour tous les échecs.
- Cloudflare, si un domaine existe : TLS « Full (strict) » avec certificat Cloudflare Origin CA sur l'écouteur de l'ALB, WAF activé (Free Managed Ruleset sur le plan gratuit), rate limiting sur la connexion, origine (l'ALB) accessible uniquement depuis les IP Cloudflare avec Authenticated Origin Pulls. Sans domaine, l'ALB de `dev` n'est accessible que depuis l'IP d'administration.
- Redis : ACL et mot de passe en Secret, service ClusterIP, NetworkPolicy, aucune donnée sensible mise en cache.
- Identité : accès humains uniquement par SSO SAML avec MFA vers des rôles IAM fédérés ; aucun utilisateur IAM local ni clé d'accès longue durée ; groupes plats ; garde-fous par permission boundary sur chaque rôle fédéré et sur le rôle du CI (région, CloudTrail, utilisateurs et clés IAM, services hors offre gratuite) ; utilisateur root traité comme compte d'urgence (MFA, aucune clé d'accès, alerte à chaque connexion) ; comptes d'urgence protégés et surveillés ; accès d'administration limité dans le temps (session d'une heure au plus) ; revues d'accès documentées.

## 13. Exigences de test (baseline)

- Couverture unitaire ≥ 70 % sur l'API Python, tests Go sur les handlers.
- Tests Molecule sur chaque rôle Ansible (converge, idempotence, verify).
- `terraform validate` et `terraform test` en CI.
- Smoke tests après chaque déploiement, y compris dans le cluster k3d éphémère du CI.
- Un test de charge de référence (k6 ou Locust), exécuté sur le lab, avec une charge bornée.
- Tests de cache : réussite, expiration, invalidation, indisponibilité de Redis, absence de mise en cache des réponses privées.
- Tests WAF sur le lab : charges SQLi et XSS bloquées par ModSecurity/Coraza avec OWASP CRS.
- Tests d'identité : connexion SSO SAML qui ouvre le bon rôle IAM, matrice de droits vérifiée par script (un rôle par groupe, refus des garde-fous), jetons OIDC invalides refusés (émetteur, audience, expiration), scénarios d'arrivée, de mobilité et de départ rejoués.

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
| Identité et accès | 10 % | SSO SAML vers les rôles IAM, matrice de droits, MFA, scénarios de cycle de vie |
| Tests et qualité | 15 % | Couverture, pipeline, smoke tests |
| Documentation | 10 % | Runbooks, ADR, README |
| Finale Red/Blue | 10 % | Qualité du rapport, pertinence des correctifs |

Le module M7 (midPoint) est optionnel : il peut compléter l'axe « Identité et accès » ou donner des points bonus.

## 16. Prérequis des élèves

- Bases de la ligne de commande Linux et de Git.
- Notions de réseau (IP, ports, DNS, TCP/HTTP).
- Notions de programmation (Python de préférence).
- Notions de Docker.
- Un compte AWS sur l'offre gratuite « Free plan » par binôme, qui contient `lab` et `dev`, avec les activités guidées de la console réalisées le J1 (crédits portés à 200 $), un compte dans le tenant Microsoft Entra ID du formateur (invitation), et un poste avec Git, AWS CLI, Azure CLI, Terraform, Ansible (sous Windows via WSL2), kubectl et un client SSH.
- Pour le formateur : un tenant Microsoft Entra ID (l'abonnement Azure gratuit suffit) et, en option, l'essai Entra ID P2 (30 jours, non renouvelable) à activer au début du module M0 ; sans lui ou au-delà, quelques licences Entra ID P1 ou la configuration de repli du ticket ID-003 (affectation des rôles par utilisateur, *security defaults*, élévation manuelle). Aucune AWS Organization, donc aucun quota de comptes à relever. Pour le module optionnel M7, Docker Compose sur le poste du formateur.
- Un domaine géré dans Cloudflare (payant, fourni par le formateur ou personnel) pour le module Cloudflare ; sans domaine, ce module s'arrête à `terraform validate`, à `terraform test` avec un provider simulé et à la revue de code, et `dev` n'a pas de Cloudflare.

## 17. Glossaire

| Terme | Définition |
|---|---|
| IaC | Infrastructure as Code : infrastructure décrite et versionnée en fichiers |
| Idempotence | Rejouer une automatisation ne change rien si l'état est déjà conforme |
| PSA | Pod Security Admission : contrôle de sécurité des pods dans Kubernetes |
| ADR | Architecture Decision Record : trace d'une décision d'architecture |
| SSO | Single Sign-On : une seule connexion pour accéder à plusieurs services |
| SAML | Protocole de fédération d'identité utilisé pour la connexion SSO à AWS |
| Rôle IAM fédéré | Rôle AWS qu'une personne authentifiée par Entra ID endosse par SAML, sans utilisateur IAM ni clé permanente |
| Permission boundary | Politique IAM qui fixe le maximum des droits d'un rôle ; elle sert de garde-fou dans le compte unique |
| MFA | Authentification multifacteur |
| PIM | Privileged Identity Management : accès d'administration accordé temporairement, sur demande justifiée |
| Free plan | Offre gratuite d'AWS : crédits valables 6 mois, aucune facture possible, compte fermé à leur épuisement |
| NAT Gateway | Service managé d'AWS qui donne la sortie Internet aux subnets privés ; ici, une par zone, à la place de l'instance NAT de l'ADR-23 (ADR-24) |
| ALB | Application Load Balancer : répartiteur de charge HTTP(S) d'AWS ; ici, le point d'entrée de chaque environnement, réparti sur deux zones, devant les edges Nginx |
| Auto Scaling | Groupe d'instances EC2 qu'AWS maintient au nombre voulu et remplace en cas de panne ; ici, les deux edges Nginx |
| etcd embarqué | Base de l'état du cluster intégrée aux serveurs k3s ; avec trois serveurs, elle tolère la perte d'un serveur (quorum de deux) |
| ECR | Amazon Elastic Container Registry : registre d'images privé d'AWS ; ici, les images de l'API et du collecteur |
| k3d | k3s dans Docker : cluster éphémère créé dans le runner du CI |
| IGA | Identity Governance and Administration : gestion du cycle de vie des identités, des rôles et des revues d'accès |
| Certification | Campagne de revue d'accès : un responsable confirme ou retire chaque accès |
| Red/Blue Team | Équipe qui attaque / équipe qui défend et corrige |
| WAF | Web Application Firewall : filtre les requêtes HTTP malveillantes |
| CDN | Content Delivery Network : sert les contenus depuis un cache proche des utilisateurs |
| Cache-aside | L'application lit le cache, puis la source de données en cas d'absence, et remplit le cache |
