# SecureShop Platform — Revue technique du plan

> Revue complète des quatre documents du projet (`discription de projet.md`, `ticket.md`, `scenario entreprise.md`, `architecture.html`).
> Date : 10/12/2026. Toutes les corrections ci-dessous ont été appliquées dans les fichiers.
> Mise à jour le 12/12/2026 : l'offre gratuite (ADR-23) remplace ou modifie plusieurs corrections ; elles le signalent, et la section 7 liste les nouveaux pièges.
> Mise à jour le 15/12/2026 : la haute disponibilité (ADR-24) révise plusieurs de ces choix (ALB et edges en Auto Scaling, une NAT Gateway par zone, trois serveurs k3s, ECR privé) ; les entrées concernées portent la mention « révisé par l'ADR-24 », et la section 8 liste les pièges propres à ce choix.
> Sévérité : **Critique** = l'architecture ne fonctionne pas ou crée une faille · **Importante** = détail technique manquant qui bloquerait les élèves · **Mineure** = cohérence ou précision.

## 1. Corrections critiques

| # | Problème | Pourquoi c'est un problème | Correction | Fichiers |
|---|---|---|---|---|
| C1 | Le plan supposait que le tenant Entra ID gratuit suffisait pour le SSO et le SCIM par groupes vers AWS, l'essai P2 n'étant activé qu'au ticket ID-005 | Microsoft réserve l'affectation de groupes aux applications d'entreprise aux éditions P1 et P2. Sans elle, les groupes `grp-*` ne peuvent pas être affectés à l'application AWS IAM Identity Center | L'essai P2 est activé **au début du module M0**, et ID-003 à ID-006 se font pendant les 30 jours. Après l'essai : quelques licences P1, ou un repli. **Modifié par l'ADR-23 :** l'application est « AWS Single-Account Access » (SAML vers des rôles IAM, sans SCIM) et l'essai P2 devient optionnel ; le repli affecte les rôles applicatifs par utilisateur | ticket (E1, ID-003, ID-005), description, architecture |
| C2 | Liste de jetons révoqués (denylist JWT) stockée dans Redis | Redis est configuré en `allkeys-lru`, sans persistance, et l'API fonctionne sans lui. Une révocation peut donc être évincée ou ignorée, et le jeton redevient valide : c'est une faille | La révocation passe par une colonne `token_version` dans `users` (PostgreSQL). Redis ne garde que le cache et des compteurs de rate limiting dont la perte est acceptable. Diagrammes de classes et ER mis à jour, ADR-21 | ticket (APP-001, APP-008), architecture |
| C3 | Le pipeline de CI créait puis détruisait le lab avec `envs/lab`, le même état Terraform que le lab de travail des élèves | Le `terraform destroy` de fin de pipeline détruisait le lab sur lequel les élèves travaillent | Lab éphémère propre au pipeline (ADR-20). **Remplacé par l'ADR-23 :** le CI déploie dans un cluster k3d créé dans le runner GitHub Actions, sans état Terraform ni ressource AWS ; l'ancienne clé `lab-ci/<run>` et le CIDR `10.31.0.0/16` disparaissent. Le principe reste : le pipeline ne touche jamais l'état `lab` | ticket (CI-003), architecture |
| C4 | Le CI déployait sur les clusters sans dire comment les atteindre | Les runners hébergés par GitHub n'ont pas d'adresse fixe et ne voient pas les subnets privés de `dev`. L'API du lab n'est ouverte qu'à l'IP d'administration | Accès à l'API du cluster par redirection de port Session Manager, avec un rôle OIDC limité. Confiance OIDC restreinte au dépôt et à l'environnement GitHub. Depuis l'ADR-23, seul CI-004 (promotion vers `dev`) atteint AWS ; CI-003 déploie dans le cluster k3d du runner | ticket (CI-003, CI-004), architecture |
| C5 | Le lab, sans Cloudflare, exigeait le certificat client de Cloudflare, et SEC-004 testait ce refus | Contradiction : sans Cloudflare, aucun client légitime ne possède ce certificat, donc le lab serait inaccessible | Une CA de test par binôme simule Cloudflare dans le lab. Les clients autorisés (CI, équipe rouge selon les règles d'engagement) reçoivent un certificat client | ticket (ANS-007, SEC-002, SEC-004), architecture |
| C6 | Deux comptes AWS par binôme, sans tenir compte des quotas | Une organisation AWS accepte 10 comptes par défaut. On ne ferme qu'environ 10 % des comptes membres par période de 30 jours, et un compte créé doit exister 7 jours avant de quitter l'organisation | Augmentation de quota demandée avant la formation, comptes réutilisés après nettoyage. **Sans objet depuis l'ADR-23 :** un seul compte AWS sur l'offre gratuite par binôme, sans AWS Organizations, donc aucun quota de comptes | ticket (ID-001), description |
| C7 | TF-002 prévoyait « une seule NAT pour le lab » | Contredit TF-008 et la description : pas de NAT dans le lab, une seule dans `dev` | Module réseau paramétré, point de terminaison S3 gratuit. **Modifié par l'ADR-23 :** aucune NAT Gateway, ni dans le lab ni dans `dev` ; le bastion sert d'instance NAT pour les subnets privés des deux environnements. **Révisé par l'ADR-24 :** une NAT Gateway par zone dans `lab` comme dans `dev`, chaque subnet « app » routé vers celle de sa zone ; le bastion n'est plus une instance NAT | ticket (TF-002) |

## 2. Détails techniques ajoutés (importants)

| # | Sujet | Ajout | Fichiers |
|---|---|---|---|
| I1 | Plan gratuit Cloudflare | Seul le Free Managed Ruleset est disponible (pas le jeu OWASP de Cloudflare), une seule règle de rate limiting, pas de score de bot (règle remplacée, Bot Fight Mode à activer) | ticket (TF-007), architecture |
| I2 | Registre d'images | **Remplacé par l'ADR-23 :** GitHub Container Registry (GHCR), images publiques taguées par le SHA du commit et référencées par digest dans les overlays (l'ancien choix ECR de l'ADR-22 est abandonné). **Révisé par l'ADR-24 :** retour à ECR privé (`secureshop-api`, `secureshop-collector`), tags immuables, scan à l'envoi ; publication par le rôle OIDC `ci-publish` sur `main` après les tests k3d ; références par digest inchangées | ticket (CI-003), description, architecture |
| I3 | k3s et registre d'images | **Sans objet depuis l'ADR-23 :** les images publiques de GHCR se tirent sans identifiant ; plus de fournisseur d'identifiants du kubelet. **Révisé par l'ADR-24 :** le plugin `ecr-credential-provider` du kubelet (version épinglée) revient, avec le rôle de l'instance ; ni `imagePullSecrets` ni identifiant stocké | ticket (TF-006) |
| I4 | Vol du rôle du nœud par un pod | IMDSv2 avec une limite de sauts à 1, test depuis un pod | ticket (TF-004, TF-006), architecture |
| I5 | TLS « Full (strict) » | Certificat Cloudflare Origin CA stocké dans SSM Parameter Store et installé par Ansible ; Authenticated Origin Pulls activé. **Révisé par l'ADR-24 :** le certificat est importé dans ACM pour l'écouteur de l'ALB (clé privée lue dans SSM), et Authenticated Origin Pulls est vérifié par le TLS mutuel de l'ALB ; Nginx garde un certificat autosigné pour le rechiffrement | ticket (TF-007, ANS-004), description, architecture |
| I6 | Secrets Kubernetes | Chiffrement au repos (`--secrets-encryption`), source de vérité dans SSM Parameter Store, External Secrets Operator en option | ticket (K8S-002) |
| I7 | NetworkPolicies | Règles manquantes : api vers Redis, api vers PostgreSQL (conteneur : `podSelector` ; RDS optionnel : `ipBlock`), DNS, Prometheus. Le filtrage par nom de domaine est impossible, ce qui compte pour joindre Entra ID | ticket (K8S-004) |
| I8 | Accès privilégié vers AWS | PIM ne gère pas directement les rôles AWS : on passe par PIM for Groups, pendant l'essai P2. Depuis l'ADR-23, sans SCIM, l'élévation prend effet à la connexion SSO suivante ; sans P2, le formateur affecte le rôle `DevAdmin` le temps d'une séance | ticket (ID-005), scénario, architecture |
| I9 | Délai de synchronisation | **Sans objet depuis l'ADR-23 :** plus de provisioning SCIM vers AWS ; un changement de groupe ou de rôle s'applique à la connexion SSO suivante | ticket (ID-003), architecture |
| I10 | Objectifs RPO et RTO du scénario | Test de restauration chronométré. Depuis l'ADR-23, PostgreSQL est un conteneur : sauvegarde planifiée vers S3, à une fréquence compatible avec le RPO ; la restauration à un instant donné sur RDS relève de la variante de production | ticket (TF-005) |
| I11 | Bourrage d'identifiants (constat 1) au niveau de l'API | Message d'erreur identique pour tous les échecs, ralentissement par compte et par IP, alerte Alertmanager sur un pic de `LoginFailed` | ticket (APP-001, K8S-006), description |
| I12 | Disponibilité de 99,5 % | Points uniques de défaillance documentés comme risques résiduels, avec la variante de production (ADR-19). **Révisé par l'ADR-24 :** l'entrée, la sortie Internet et le control plane ne sont plus des points uniques ; restent PostgreSQL en conteneur, le quorum etcd perdu avec la zone a et le compte unique | description, scénario, architecture |
| I13 | HPA sur un seul nœud | Au moins un serveur et un agent k3s dans `dev`, répartition des pods, PodDisruptionBudget. **Révisé par l'ADR-24 :** trois serveurs k3s (etcd embarqué) et un agent dans `lab` et `dev`, pods répartis sur les deux zones (`topologySpreadConstraints`) | ticket (TF-006, K8S-001) |
| I14 | Security groups | Port 80 fermé (la redirection est faite par Cloudflare), variante pour le lab, règles de `k8s-nodes` détaillées, plages Cloudflare lues par Terraform. Depuis l'ADR-23, sans domaine, `sg-edge` de `dev` est limité à l'IP d'administration, comme dans le lab. **Révisé par l'ADR-24 :** ce filtrage passe sur `sg-alb` ; les edges, en subnets privés, n'acceptent que l'ALB | ticket (TF-003), architecture |
| I15 | `/readyz` lié à la base | Une panne de la base rendait tous les pods non prêts d'un coup (panne en cascade) ; le comportement est désormais documenté et testé | ticket (APP-003) |

## 3. Corrections mineures

- **Rôles du personnel :** le diagramme de classes avait un rôle `ADMIN` en base, alors que les rôles du personnel viennent d'Entra ID. Il comporte maintenant une classe `StaffPrincipal` et les rôles applicatifs ; le cas d'utilisation « Administrateur boutique » devient « Personnel SecureShop (SSO Entra ID) ».
- **Couches de défense :** la couche 2 citait des NACL jamais configurées ; elle cite désormais les garde-fous IAM (permission boundary, qui remplace les SCP depuis l'ADR-23) et Session Manager.
- **Nouvelles menaces :** réutilisation d'un jeton après déconnexion, vol des identifiants du nœud par un pod, abus de la confiance OIDC du CI.
- **Comparatif lab et `dev` :** nouvelles lignes « cluster éphémère du CI » (k3d dans le runner depuis l'ADR-23) et « certificat client de l'edge ».

## 4. Points à vérifier avant la formation

| Point | Comment vérifier |
|---|---|
| Repli sans licence P1 (rôles applicatifs affectés par utilisateur) | Tester dans le tenant pendant l'essai, puis après son expiration |
| Conditions de l'offre gratuite d'AWS (crédits, durée, types d'instance éligibles, tarifs d'`us-east-1`) | Page « Free Tier » de la console, FAQ de l'offre gratuite et calculateur de prix AWS, avant la formation et avant chaque séance |
| Limites du plan gratuit Cloudflare | Documentation Cloudflare à la date de la formation |
| Version de midPoint (module bonus) | Site de l'éditeur ; ne pas utiliser `latest` |
| Politiques de tests d'AWS et de Microsoft | Pages officielles, avant chaque séance de tests |

## 5. Revue du plan de réalisation (`ticket.md`)

| # | Problème | Correction |
|---|---|---|
| P1 | Aucun ordre de réalisation ni calendrier : seulement des epics et des dépendances | Section « Plan de réalisation (30 jours) » : 4 sprints d'une semaine et une clôture, deux pistes par binôme (infrastructure et application), démo de fin de sprint, chemin critique, cérémonies, Definition of Ready |
| P2 | Charge impossible : environ 226 points, soit environ 180 heures-binôme, pour une durée annoncée de « 5 jours, 3 semaines ou 6 demi-journées » | Durée fixée à 30 jours (environ 180 points de capacité) : les 160 points P0 sont engagés, les P1 suivent un ordre de priorité explicite et ceux qui restent deviennent des pistes d'amélioration |
| P3 | ID-001 et ID-003 étaient uniques pour toute l'organisation (une seule instance IAM Identity Center, une seule connexion SCIM) mais attribués à chaque binôme | Réalisés par le formateur (avant le J1 et en démonstration le J1), hors capacité des binômes. Les binômes proposent leurs groupes et leurs affectations par Pull Request dans un dépôt partagé `secureshop-identity`, appliqué par le formateur dans le rôle de l'équipe plateforme. Depuis l'ADR-23, ID-001 est le socle du compte sur l'offre gratuite et ID-003 la fédération SAML vers les rôles IAM ; ils restent au formateur |
| P4 | Inversions de priorité : des tickets P0 dépendaient de tickets P1 (ANS-002 → LNX-004, ANS-005 → ANS-003, TF-008 → TF-006, CI-003 → TF-005, DOC-003 → DOC-001) | LNX-004, ANS-003, TF-005, TF-006 et DOC-001 passent en P0 ; DOC-002 en P1 |
| P5 | Dépendances manquantes : K8S-001 sans cluster, ANS-004 sans cible, CI-003 sans ECR, secrets ni ingress, CI-004 sans RDS ni Cloudflare, SEC-002 sans règles d'engagement (SEC-001), TF-001 sans accès aux comptes | Dépendances ajoutées ; contrôle automatique sans cycle ni dépendance planifiée après le ticket qui l'utilise. Depuis l'ADR-23, CI-003 publie sur GHCR (plus d'ECR) et CI-004 n'a plus besoin de RDS ; Cloudflare n'est requis que si un domaine existe. **Révisé par l'ADR-24 :** CI-003 publie de nouveau sur ECR, dans l'état `registry` |
| P6 | Modèle de menaces (SEC-001) placé en fin de projet | Version initiale au sprint 1 (sécurité dès la conception), mise à jour avec les constats de l'audit |
| P7 | Ticket de 8 points ANS-002 trop gros | Découpé en ANS-002 (utilisateurs, sudo, SSH : 5) et ANS-008 (pare-feu, sysctl, mises à jour, services : 3). SEC-002 reste à 8, mais timeboxé à une journée |
| P8 | Tickets manquants | LAB-004 (clôture : destruction, nettoyage, révocation des accès et des secrets) et DOC-003 (comité de pilotage, exigé par le scénario) |
| P9 | Détails manquants | Migrations Alembic et `Job` Kubernetes de migration, installation de k3s par cloud-init avec version épinglée, journaux vers CloudWatch Logs, cible `whoami` pour Nginx au module M3, sauvegarde vers S3, suppression des instances manuelles du module M1 |
| P10 | Tableau de vue d'ensemble | Recalculé : colonne « Dont binômes » (222 points) et total hors bonus (230 points) |

## 6. Revue de cohérence avant le démarrage des tickets

| # | Problème | Correction | Fichiers |
|---|---|---|---|
| R1 | Code d'identité placé à deux endroits : dans `secureshop` (description) et dans `secureshop-identity` (tickets) | Dépôt partagé `secureshop-identity` partout, midPoint compris | description, ticket (MID-001, MID-002) |
| R2 | `main` exigeait une CI verte dès LAB-001, alors que le pipeline arrive avec CI-001 | Workflow minimal `repo-checks` (pre-commit) dans LAB-001, complété par CI-001 | ticket (LAB-001, CI-001) |
| R3 | LAB-003 planifié avant l'identité dont il dépend | Dépendance à ID-004 ajoutée ; ordre ID-002, ID-004, LAB-003, LAB-002 | ticket (sprint 1, LAB-003) |
| R4 | Dépôts ECR détruits avec `dev` en fin de séance : le lab perdait ses images | Racine `envs/registry` avec un état séparé et permanent (ADR-22). **Remplacé par l'ADR-23 :** les images sont sur GHCR, hors d'AWS ; l'état `registry` et `envs/registry` disparaissent. **Révisé par l'ADR-24 :** retour d'ECR et de l'état `registry` (`infra/terraform/envs/registry`), qui n'est pas détruit après les séances | ticket (TF-001, TF-005, LAB-004), description, architecture |
| R5 | `sg-edge` sans sortie 443 : ni mises à jour, ni Session Manager, ni CloudWatch Logs | Sortie 443 ajoutée | ticket (TF-003), architecture |
| R6 | CI-003 et SEC-002 (P0) utilisaient des éléments de tickets P1 (ANS-007, APP-008) | Tests du WAF et du cache, et certificat de la CA de test, seulement si ces P1 sont réalisés ; priorités et charges inchangées | ticket (CI-003, SEC-002) |
| R7 | Port 80 de l'edge du lab fermé ou ouvert selon les documents | `dev` : 80 fermé, redirection par Cloudflare ; lab : 80 et 443 ouverts à l'IP d'administration, redirection par Nginx. **Révisé par l'ADR-24 :** ces ports sont ceux de l'ALB ; dans le lab et dans `dev` sans domaine, l'écouteur HTTP 80 de l'ALB redirige vers 443 | ticket (TF-003), architecture |
| R8 | Administration de `dev` possible seulement par PIM (ID-005, P1), alors que des P0 y déploient | Groupe `grp-aws-dev-admin` sans membre permanent, dès ID-002 et ID-004 : ajout par le formateur le temps d'une séance, puis PIM avec ID-005 | ticket (ID-002, ID-004, ID-005), scénario, architecture |
| R9 | Chemin critique sous-estimé (58 points) | Chaîne recalculée, qui passe par Terraform : 70 points hors tickets du formateur, avec la dépendance ajoutée en R3. **Modifié par l'ADR-23 :** 66 points, CI-003 ne dépendant plus d'ANS-004 | ticket (chemin critique) |
| R10 | `/auth/logout` et la modification d'un produit absents des endpoints | `POST /auth/logout` et `PUT /products/{id}` ajoutés | description, ticket (APP-002), architecture |

## 7. Offre gratuite (12/12/2026)

Le projet tient dans un compte AWS sur l'offre gratuite « Free plan » et dans un abonnement Azure gratuit. Décision de référence : [ADR-23](../adr/ADR-23-offre-gratuite.md). Les choix ci-dessous sont des pièges à ne pas réintroduire. Ils restent possibles dans la variante de production présentée au comité, qui n'est pas déployée. Depuis l'ADR-24, G2 (NAT Gateway) et G6 (ECR) ne sont plus des pièges : ces services consomment des crédits sans faire passer le compte en offre payante ; G3 et G10 sont ajustés.

| # | Piège | Pourquoi c'est un problème | Choix retenu |
|---|---|---|---|
| G1 | Activer AWS Organizations ou AWS Control Tower, rejoindre l'AWS Partner Network, signer un contrat Professional Services ou un Enterprise Agreement, acheter AWS Skill Builder Team, désigner le compte HIPAA ou SEC (ou tenter une offre AWS Marketplace, une réservation, un Savings Plan) | Le compte passe automatiquement et définitivement à l'offre payante et perd ses crédits gratuits. IAM Identity Center avec des permission sets par compte exige aussi Organizations | Un seul compte ; `lab` et `dev` isolés par deux VPC, deux états Terraform, le tag `env` et des droits IAM cloisonnés. Garde-fou qui refuse `organizations:*`, `controltower:*`, `artifact:AcceptAgreement` et l'abonnement à AWS Marketplace |
| G2 | NAT Gateway | Environ 35 $ par mois, plus le trafic | Le bastion t3.micro sert d'instance NAT (*source/dest check* désactivé, MASQUERADE posé par Ansible). Garde-fou qui refuse la création d'une NAT Gateway. **Révisé par l'ADR-24 :** une NAT Gateway par zone, qui consomme des crédits sans faire passer le compte en offre payante ; le refus est retiré du garde-fou, le bastion n'est plus une instance NAT (plus de MASQUERADE), et `terraform destroy` en fin de séance devient obligatoire |
| G3 | EKS | Le control plane est facturé à l'heure | k3s sur EC2 : 1 serveur et 1 agent t3.small en subnet privé. Garde-fou qui refuse la création d'un cluster EKS. **Révisé par l'ADR-24 :** 3 serveurs k3s (etcd embarqué) et 1 agent t3.small ; EKS reste refusé |
| G4 | RDS par défaut | Consomme les crédits à chaque séance | PostgreSQL en conteneur dans `lab` et `dev`. Le module RDS reste dans le code, testé avec des providers simulés, désactivé par défaut (`enable_rds = false`) |
| G5 | t3.medium ou tout type d'instance non éligible au Free plan | Hors offre gratuite | t3.micro pour le bastion, t3.small pour les edges et les nœuds k3s. Garde-fou sur `ec2:InstanceType` |
| G6 | ECR | Stockage payant ; le partage entre comptes n'a plus d'objet | GHCR, gratuit pour un dépôt public : images taguées par le SHA du commit et référencées par digest. Seul le job de publication reçoit `packages: write`. **Révisé par l'ADR-24 :** ECR privé dans l'état `registry` (stockage faible, couvert par les crédits), poussé par le rôle OIDC `ci-publish` ; GHCR ne sert plus qu'aux images d'outils tiers |
| G7 | Secrets Manager | Facturé par secret et par appel | SSM Parameter Store (niveau standard) et Secrets Kubernetes |
| G8 | Clés KMS gérées par le client | Facturées par clé et par appel | Clé gérée par AWS pour EBS gp3 et S3 |
| G9 | Import automatique des rôles AWS par le provisioning d'Entra ID | Il exige une clé d'accès IAM, interdite dans le projet | Rôles applicatifs saisis à la main (ARN du rôle et du fournisseur SAML) ; numéro de compte dans un `*.tfvars` non versionné |
| G10 | Adresses Elastic IP non attachées | Une IPv4 publique est facturée, même inutilisée | Deux IPv4 publiques par environnement (bastion et edge), aucune Elastic IP non attachée. **Révisé par l'ADR-24 :** le bastion, l'ALB (deux adresses) et les deux Elastic IP des NAT Gateways, toujours attachées ; les edges n'ont plus d'IPv4 publique |
| G11 | Lab éphémère sur AWS dans le CI (`10.31.0.0/16`, état `lab-ci/<run>`) | Un environnement AWS complet par exécution du pipeline | CI-003 déploie dans un cluster k3d créé dans le runner GitHub Actions ; CI-004 promeut vers `dev` par OIDC et Session Manager |

## 8. Haute disponibilité (15/12/2026)

Décision de référence : [ADR-24](../adr/ADR-24-haute-disponibilite.md). Les choix ci-dessous sont des pièges propres à l'architecture à haute disponibilité.

| # | Piège | Pourquoi c'est un problème | Choix retenu |
|---|---|---|---|
| H1 | Se contenter de l'arrêt automatique du soir | L'ALB et les NAT Gateways coûtent tant qu'ils existent, même instances arrêtées : un environnement oublié coûte environ 7 $ par jour | `terraform destroy` de `lab` et de `dev` à la fin de chaque séance, obligatoire ; budget quotidien de 8 $ et budget mensuel de 150 $ dans AWS Budgets |
| H2 | Démarrer le projet avec les seuls 100 $ de crédits initiaux | Le projet coûte environ 115 $ | Activités guidées de la console réalisées le J1 (200 $ de crédits au total) |
| H3 | Répartiteur de type Network ou Gateway, points de terminaison VPC d'interface, AWS WAF, CloudFront | Coût sans besoin : l'ALB, Cloudflare (`dev`) et ModSecurity ou Coraza (lab) couvrent ces rôles | Garde-fou ou, si IAM ne filtre pas le type de répartiteur, Checkov et revue de code |
| H4 | Rate limiting de Nginx sur l'adresse de l'ALB | Tous les clients partagent la même limite | `set_real_ip_from` limité au CIDR du VPC, IP du client lue dans `X-Forwarded-For` |
| H5 | Edge recréé par l'Auto Scaling sans configuration | Une instance neuve n'a ni durcissement ni Nginx | `ansible-pull` au démarrage, à un commit épinglé, sans secret sur l'edge |
| H6 | Croire que trois serveurs k3s suppriment tout point unique de défaillance | Deux serveurs sur trois sont en zone a : la perte de cette zone fait perdre le quorum etcd ; PostgreSQL reste une seule réplique en zone a | Risques résiduels présentés au comité ; variante de production : trois zones ou EKS, RDS Multi-AZ |

## Sources

- [Offre gratuite : passage à l'offre payante en cas d'adhésion à AWS Organizations (AWS)](https://aws.amazon.com/free/faqs/)
- [Offres gratuites d'AWS : crédits, durée de 6 mois, fermeture du compte (AWS)](https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/free-tier-plans.html)
- [Affectation d'utilisateurs et de groupes aux applications : P1 ou P2 requis (Microsoft Learn)](https://learn.microsoft.com/lt-lt/Entra/identity/users/groups-saasapps)
- [Durée des cycles de provisioning et Provision on demand (Microsoft Learn)](https://learn.microsoft.com/entra/identity/app-provisioning/application-provisioning-when-will-provisioning-finish-specific-user)
- [Quotas d'AWS Organizations (AWS)](https://docs.aws.amazon.com/en_us/organizations/latest/userguide/orgs_reference_limits.html)
- [Fonctions du WAF de Cloudflare selon le plan (Cloudflare)](https://developers.cloudflare.com/support/firewall/tools)
- [Fournisseur d'identifiants ECR pour le kubelet (Kubernetes SIG AWS)](https://cloud-provider-aws.sigs.k8s.io/credential_provider)
