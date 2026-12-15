# ADR-23 — Infrastructure limitée aux offres gratuites d'AWS et d'Azure

- **Statut :** accepté par le formateur le 12/12/2026
- **Remplace :** ADR-4 (en partie), ADR-14, ADR-16 (en partie), ADR-20, ADR-22
- **Modifie :** ADR-2, ADR-5, ADR-10, ADR-13, ADR-15, ADR-19
- **Remplacé en partie par :** [ADR-24](ADR-24-haute-disponibilite.md) le 15/12/2026 (section 2 : bastion qui sert d'instance NAT, un seul edge, un seul serveur k3s ; section 3 : refus des NAT Gateways et des ALB dans les garde-fous ; section 4 : GHCR ; section 7 : budget)

## Contexte

Le projet ne dispose que de deux abonnements gratuits :

- un **compte AWS sur l'offre gratuite « Free plan »** (créé après le 15/07/2025) : 100 $ de crédits à l'ouverture, jusqu'à 100 $ de plus en réalisant les activités guidées, valables 6 mois. Le compte se ferme quand les crédits sont épuisés ou au bout de 6 mois : **aucune facture n'est possible** ;
- un **abonnement Azure gratuit**, qui ne sert qu'au tenant Microsoft Entra ID (ADR-17 inchangé).

L'architecture précédente reposait sur des éléments que ces offres ne couvrent pas :

| Élément | Problème |
|---|---|
| AWS Organizations, comptes `lab`, `dev`, `audit-logs`, `platform`, SCP | Créer ou rejoindre une Organization **fait passer le compte en offre payante** et supprime les crédits gratuits |
| IAM Identity Center, permission sets par compte, SCIM | Les permission sets sur des comptes AWS exigent l'instance d'organisation d'Identity Center, donc Organizations |
| NAT Gateway dans `dev` | Environ 35 $ par mois, plus le trafic |
| RDS PostgreSQL dans `dev` | Consomme les crédits à chaque séance |
| k3s sur t3.medium, EKS en option | t3.medium n'est pas éligible ; le control plane EKS est facturé à l'heure |
| ECR partagé entre comptes, état `registry` permanent | Plusieurs comptes ; stockage payant |
| Lab éphémère du CI sur AWS (`10.31.0.0/16`, état `lab-ci/<run>`) | Un environnement complet par exécution du pipeline |
| midPoint sur EC2 dans un compte `platform` | Un compte et une instance de plus |
| Domaine Cloudflare | Le plan Cloudflare est gratuit, le domaine ne l'est pas |

## Décision

### 1. Un seul compte AWS sur le Free plan

- Tout tient dans **un seul compte AWS**, région `us-east-1` (Virginie du Nord), la moins chère, qui héberge aussi les services globaux. Le lab ne contient que des données fictives : le RGPD n'impose donc pas de région européenne. Repli européen à un prix proche : `eu-north-1` (Stockholm).
- **Le compte reste sur le Free plan.** Selon AWS, il passe **automatiquement et définitivement** en offre payante (aucun retour au Free plan n'est possible) si l'on :
  - rejoint ou crée une AWS Organization ;
  - met en place une landing zone AWS Control Tower ;
  - rejoint l'AWS Partner Network ;
  - signe un contrat AWS Professional Services ;
  - adhère à un Enterprise Agreement avec AWS ;
  - achète un abonnement AWS Skill Builder Team ;
  - désigne le compte comme conforme HIPAA ou SEC (accord accepté dans AWS Artifact) ;
  - passe soi-même à l'offre payante.
- Les Savings Plans, les réservations et les offres AWS Marketplace payantes sont inaccessibles sur le Free plan : on ne les tente pas.
- Ces interdictions valent pour tout le monde, root compris. La politique `secureshop-guardrails` (section 3) bloque celles qui passent par IAM, mais seulement pour les rôles fédérés et le CI. L'utilisateur root, qu'aucune politique IAM ne limite, et les démarches hors console (Partner Network, contrats, Enterprise Agreement, Skill Builder) relèvent de la discipline du titulaire du compte.
- `lab` et `dev` restent deux environnements isolés : deux VPC sans peering ni route entre eux, deux états Terraform, des ressources marquées par le tag `env`, et des droits IAM cloisonnés par ce tag. L'isolation est plus faible qu'avec deux comptes ; ce risque résiduel est présenté au comité.
- Pour une promotion d'élèves, chaque binôme ouvre son propre compte Free plan et applique le même modèle. Il n'y a pas d'Organization du formateur.

### 2. Réseau et compute (même topologie pour `lab` et `dev`)

| | `lab` | `dev` |
|---|---|---|
| VPC | `10.30.0.0/16` | `10.20.0.0/16` |
| Subnets | 2 publics, 2 privés « app », 2 privés « data », sur deux zones ; les instances sont dans une seule zone (le trafic entre zones est facturé) | idem |
| Bastion | t3.micro en subnet public ; sert **aussi d'instance NAT** pour les subnets privés | idem |
| Edge Nginx | t3.small en subnet public, ModSecurity ou Coraza avec OWASP CRS, `proxy_cache` | t3.small en subnet public, derrière Cloudflare si un domaine existe |
| Cluster | k3s : 1 serveur et 1 agent en t3.small, en subnet privé « app », sans IPv4 publique | idem |
| PostgreSQL | Conteneur (StatefulSet) dans le cluster | Conteneur aussi. Le module RDS reste dans le code, testé avec des providers simulés, désactivé par défaut (`enable_rds = false`) |
| Redis | Conteneur dans le cluster (ADR-9 inchangé) | idem |
| Administration | Session Manager, SSH par le bastion en secours, IP d'administration filtrée | idem |

- **Aucune NAT Gateway.** Le bastion fait office d'instance NAT : *source/dest check* désactivé, règle `iptables` MASQUERADE posée par Ansible, route `0.0.0.0/0` des subnets privés vers son interface réseau. Compromis : compromettre le bastion donne aussi la main sur la sortie Internet du cluster. Variante de production : une NAT Gateway par zone.
- **Types d'instance autorisés :** uniquement ceux éligibles au Free plan (t3.micro, t3.small, t4g.micro, t4g.small, c7i-flex.large, m7i-flex.large). Le projet utilise t3.micro et t3.small (x86, images sans compilation multi-architecture).
- **Mémoire du cluster :** 4 Go au total. Prometheus garde 24 heures de rétention, Grafana est optionnel. Un second agent t3.small reste possible si la mémoire manque.
- **IPv4 publiques :** deux par environnement (bastion et edge), aucune adresse Elastic IP non attachée.
- **Volumes :** EBS gp3 chiffrés avec la clé gérée par AWS (gratuite) ; aucune clé KMS gérée par le client.
- **Cycle de vie :** arrêt automatique le soir (EventBridge Scheduler), `terraform destroy` de `lab` et de `dev` après chaque séance. Les données PostgreSQL sont rechargées depuis le jeu de données.
- **Sauvegarde PostgreSQL (RPO de 15 minutes) :** un timer systemd du serveur k3s lance `pg_dump` toutes les 15 minutes et dépose la sauvegarde dans un bucket S3 chiffré (versionné, cycle de vie de 7 jours) avec le rôle de l'instance. Les pods n'ont pas accès à l'IMDS (IMDSv2, limite de sauts à 1) : ils ne portent aucun identifiant AWS. La restauration se teste dans le lab. Si RDS est activé, sa restauration à un instant donné remplace ce mécanisme.
- **EKS** n'est plus une option du projet (ADR-2 modifié) : son control plane est facturé.

### 3. Identité : fédération SAML directe vers des rôles IAM

- Entra ID reste l'annuaire unique. L'application de la galerie **« AWS Single-Account Access »** fédère le tenant au compte par SAML : un fournisseur d'identité SAML IAM et des **rôles IAM** que l'on endosse par `sts:AssumeRoleWithSAML`. Tout cela est gratuit et ne demande pas Organizations.
- **Plus d'IAM Identity Center, plus de SCIM, plus de permission sets.** Aucun utilisateur n'est créé côté AWS : la session porte le nom de la personne (`RoleSessionName` = UPN), ce qui garde la traçabilité nominative dans CloudTrail.
- Les rôles AWS sont déclarés comme **rôles applicatifs** de l'application Entra, saisis à la main sous la forme `arn:aws:iam::<compte>:role/<rôle>,arn:aws:iam::<compte>:saml-provider/<fournisseur>`. L'import automatique des rôles par provisioning est **interdit** : il exige une clé d'accès IAM. Le numéro de compte vient d'un `*.tfvars` non versionné.
- **Matrice des droits** (les groupes du scénario sont inchangés) :

| Groupe Entra ID | Rôle IAM | Droits |
|---|---|---|
| `grp-platform` | `PlatformAdmin` | Administration de `lab` ; lecture de `dev` |
| `grp-aws-dev-admin` (aucun membre permanent) | `DevAdmin` | Administration de `dev`, session d'une heure au plus, par élévation |
| `grp-sre` | `Operator` | Exploitation de `lab` et `dev` (instances, Session Manager), aucun droit IAM |
| `grp-dev` | `Developer` | Écriture sur `lab`, lecture sur `dev` |
| `grp-secops`, `grp-rssi` | `SecurityAudit` | Lecture des journaux CloudTrail et de la configuration |
| `grp-dsi` | `BillingView` | Lecture de la facturation et des crédits |
| `grp-ext-audit` | `SecurityAudit` limité à `lab` | Invité, retiré après 14 jours |

- **Sans licence P1 :** les rôles applicatifs s'affectent aux utilisateurs, un par un. Pendant l'essai P2 (gratuit, 30 jours, optionnel), ils s'affectent aux groupes. Le groupe reste la référence de la matrice dans les deux cas.
- **MFA :** *security defaults* d'Entra ID (gratuits). L'accès conditionnel et PIM ne sont utilisés que pendant l'essai P2.
- **Élévation sur `dev` :** le formateur affecte le rôle `DevAdmin` le temps d'une séance, puis le retire. La durée de session du rôle est limitée à une heure (`MaxSessionDuration = 3600`). La trace est dans les journaux d'audit d'Entra ID et dans CloudTrail. Pendant l'essai P2, PIM for Groups peut remplacer l'affectation manuelle.
- **Départ :** l'utilisateur est désactivé dans Entra ID ; il ne peut plus ouvrir de session SAML. Les sessions déjà ouvertes durent au plus une heure ; pour une coupure immédiate, « Revoke active sessions » sur les rôles concernés (politique de refus sur `aws:TokenIssueTime`).
- **Garde-fous à la place des SCP :** une politique `secureshop-guardrails`, attachée comme *permission boundary* et en refus explicite à chaque rôle fédéré et au rôle du CI. Elle refuse :
  - toute région autre que `us-east-1`, sauf les services globaux ;
  - l'arrêt, la suppression ou la modification de CloudTrail ;
  - la création d'utilisateurs IAM et de clés d'accès ;
  - toute action `organizations:*` et `controltower:*`, l'acceptation d'un accord dans AWS Artifact (`artifact:AcceptAgreement`, qui désignerait le compte HIPAA ou SEC) et l'abonnement à AWS Marketplace ;
  - les réservations, Savings Plans et instances d'un type non éligible (`ec2:InstanceType`) ;
  - la création de NAT Gateway, de cluster EKS, de répartiteur de charge et de point de terminaison VPC d'interface.
- **Utilisateur root = compte d'urgence :** MFA, aucune clé d'accès, utilisé seulement pour la facturation, en cas d'urgence et pour l'**amorçage unique** d'ID-001 : avant que les rôles fédérés existent, le formateur applique `aws-iam/` depuis AWS CloudShell, connecté en root, sans créer de clé. Une règle EventBridge alerte par e-mail (SNS) à chaque connexion root  ; elle est créée en `us-east-1`, où arrivent les événements de connexion à la console, c'est-à-dire dans la région du projet.
- **CloudTrail :** une seule piste des événements de gestion (la première copie est gratuite), stockée dans S3 avec une durée de conservation de 12 mois. Le compte Free plan ne vit que 6 mois : les preuves d'audit sont exportées avant sa fermeture.
- **CI :** OIDC de GitHub vers un rôle IAM limité au dépôt et à l'environnement GitHub `dev` (ADR-6 inchangé), utilisé uniquement par CI-004.
- **CLI AWS :** sans IAM Identity Center, `aws configure sso` n'existe pas. La CLI obtient des identifiants temporaires par un outil de connexion SAML en ligne de commande (de type saml2aws, choisi et épinglé dans LAB-003), ou passe par AWS CloudShell (gratuit) depuis la console, ouverte par « Mes applications » d'Entra ID.
- **Kubernetes (ID-007) et back-office (ID-008) :** inchangés. Entra ID sert de fournisseur OIDC, sans licence.
- **Code :** le dépôt `secureshop-identity` contient `entra/` (utilisateurs, groupes, application SAML et rôles applicatifs), `aws-iam/` (fournisseur SAML, rôles, garde-fous, CloudTrail, budgets, bucket d'état) et `midpoint/`. Le rôle OIDC du CI est créé dans `aws-iam/` (ID-004).
- **Qui applique quoi :** pour la solution de référence, le formateur applique `entra/` et `aws-iam/`. Pour une promotion, le formateur applique `entra/` dans son tenant, avec une application SAML par compte de binôme ; chaque binôme applique `aws-iam/` dans son propre compte, par Pull Request relue par le formateur.

### 4. Images et CI

- **GitHub Container Registry (GHCR) remplace ECR.** Il est gratuit pour un dépôt public. Les images `ghcr.io/<propriétaire>/secureshop-api` et `secureshop-collector` sont publiques, taguées par le SHA du commit, et **référencées par digest** (`@sha256:…`) dans les overlays Kustomize, ce qui garantit l'immuabilité. Le job de publication reçoit `packages: write` ; les autres jobs n'ont que `contents: read`. Le cluster tire les images publiques sans identifiant : plus de `ecr-credential-provider`, plus de politique de dépôt, plus d'état `registry`.
- **Le lab éphémère sur AWS disparaît.** CI-003 déploie dans un cluster **k3d** (k3s dans Docker) créé dans le runner GitHub Actions, gratuit pour un dépôt public, avec l'overlay `lab`. k3s applique les NetworkPolicies : les smoke tests, les tests de NetworkPolicy et ZAP baseline tournent contre ce cluster local au runner, jamais contre AWS. Le cluster k3d n'a pas d'edge Nginx : les tests WAF et cache se font dans le lab (SEC-004).
- **Déploiement dans le lab :** par le formateur, avec `kubectl` à travers une redirection de port Session Manager vers l'API du cluster.
- **CI-004, promotion vers `dev` :** environnement GitHub `dev` avec approbation manuelle (comité de changement), rôle OIDC, redirection de port Session Manager vers l'API k3s, `kubectl apply -k k8s/overlays/dev`. L'API du cluster n'est jamais exposée (ADR-20 remplacé, son principe est conservé). Le pipeline n'applique pas Terraform : l'infrastructure de `dev` est appliquée par le formateur.

### 5. États Terraform

- Backend S3 avec **verrouillage natif** (`use_lockfile = true`, Terraform 1.10 et plus) : plus de table DynamoDB.
- Un bucket, créé par le formateur au démarrage (ID-001), chiffré, versionné, accès public bloqué.
- États : `lab`, `dev` (dépôt du projet) ; `identity/entra`, `identity/aws-iam` (dépôt `secureshop-identity`). Les états `registry` et `lab-ci/<run>` disparaissent.

### 6. Cloudflare, Entra ID et midPoint

- **Cloudflare :** le plan gratuit suffit (DNS proxifié, CDN, Free Managed Ruleset, une règle de rate limiting, Authenticated Origin Pulls, certificat Origin CA). Le domaine est payant : **sans domaine**, TF-007 s'arrête à `terraform validate` et à `terraform test` avec un provider simulé, et `dev` n'a pas de Cloudflare. `sg-edge` est alors limité à l'IP d'administration, comme dans le lab, et le verrouillage de l'origine (ADR-10) devient conditionnel. Le lab reproduit le WAF et le CDN dans tous les cas (ADR-11 inchangé).
- **Entra ID :** tenant gratuit de l'abonnement Azure gratuit. L'essai P2 est optionnel ; sans lui, la configuration de repli d'ID-003 s'applique (affectation par utilisateur, *security defaults*, élévation manuelle).
- **midPoint (bonus) :** Docker Compose sur le poste du formateur, aucun port publié hors de `127.0.0.1`. Plus de compte `platform`.

### 7. Maîtrise des crédits

- **Ordre de grandeur** (tarifs à la demande d'`us-east-1` relevés le 12/12/2026, à vérifier dans le calculateur de prix AWS avant chaque séance) : environ 0,09 $ par heure pour un environnement démarré (bastion t3.micro, edge t3.small, deux nœuds t3.small, deux IPv4 publiques, volumes EBS).
- **Budget du projet :** 30 séances de 8 heures sur `lab`, et `dev` démarré pendant la moitié d'entre elles, représentent environ 33 $ ; la marge couvre les oublis d'arrêt et le stockage. Les 100 $ de crédits initiaux suffisent.
- **Suivi :** AWS Budgets avec alertes à 50 % et 80 % d'un budget mensuel de 20 $, page « Free Tier » de la console pour le solde des crédits, alertes de l'offre gratuite activées.
- **Services gratuits ou quasi gratuits retenus :** IAM, STS, Session Manager, SSM Parameter Store (niveau standard), EventBridge Scheduler, CloudTrail (première piste), CloudWatch Logs (5 Go, rétention 7 jours), SNS (e-mail), S3 (états et journaux).
- **Services exclus :** NAT Gateway, EKS, RDS par défaut, ALB et NLB, AWS WAF, CloudFront, ElastiCache, Secrets Manager (remplacé par SSM Parameter Store), clés KMS gérées par le client, GuardDuty, points de terminaison VPC d'interface, Elastic IP non attachées.

## Conséquences

- **Ce qu'on garde :** la chaîne Cloudflare (si domaine) → Nginx → Traefik → `api-python` ; deux environnements isolés ; SSO avec MFA, aucun utilisateur IAM, aucune clé longue durée ; OIDC pour le CI ; WAF et CDN reproduits dans le lab ; tests offensifs uniquement sur le lab.
- **Ce qu'on perd :** SCIM et la synchronisation automatique des départs vers AWS (sans objet : aucun utilisateur n'existe côté AWS) ; les SCP et la séparation forte par comptes ; RDS par défaut ; ECR ; le lab éphémère sur AWS.
- **Critères d'acceptation réécrits :** l'objectif 11 se prouve par une connexion SSO SAML qui ouvre le bon rôle IAM, par la matrice testée et par les scénarios d'arrivée, de mobilité et de départ rejoués.
- **Limite de durée :** le compte Free plan se ferme au bout de 6 mois. La formation (30 jours) tient largement dans cette fenêtre ; la solution de référence doit être rejouable sur un nouveau compte (`terraform apply` depuis zéro).
- **Variante de production** (présentée au comité, non déployée) : AWS Organizations avec un compte par environnement, IAM Identity Center avec SCIM, RDS Multi-AZ, ECR, une NAT Gateway par zone.

## Sources

- [AWS Free Tier FAQs](https://aws.amazon.com/free/faqs/) : passage automatique à l'offre payante en cas d'adhésion à AWS Organizations ; aucun retour au Free plan.
- [Choosing an AWS Free Tier plan](https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/free-tier-plans.html) : crédits, durée de 6 mois, fermeture du compte, et liste des actions qui font passer automatiquement à l'offre payante (relue le 14/12/2026).
- [Track your Free Tier usage for Amazon EC2](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/ec2-free-tier-usage.html) : types d'instance éligibles.
- [Azure free account](https://azure.microsoft.com/en-us/free/virtual-machines) : offre gratuite Azure.
