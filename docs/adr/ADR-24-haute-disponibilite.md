# ADR-24 — Haute disponibilité de l'entrée, du NAT et du cluster, et images sur ECR

- **Statut :** accepté le 15/12/2026
- **Remplace en partie :** ADR-23 (section 2 : bastion qui sert d'instance NAT, un seul edge, un seul serveur k3s ; section 4 : GHCR ; section 7 : budget)
- **Modifie :** ADR-1 (edge derrière un ALB), ADR-2 (trois serveurs k3s), ADR-10 (verrouillage de l'origine porté par l'ALB), ADR-23 (garde-fous)
- **Ne change pas :** un seul compte AWS sur le Free plan, région `us-east-1`, aucune AWS Organization, PostgreSQL en conteneur, RDS désactivé, EKS exclu, identité (fédération SAML), CI par OIDC

## Contexte

L'ADR-23 a fait tenir la plateforme dans l'offre gratuite au prix de quatre points uniques de défaillance : un seul edge Nginx, un bastion qui sert aussi d'instance NAT, un seul serveur k3s, et des images publiques sur GHCR. Avec eux, l'objectif de disponibilité de 99,5 % ne peut pas être tenu, et la compromission du bastion donne la sortie Internet du cluster.

Aucun des services qui corrigent ces points (ALB, NAT Gateway, Auto Scaling, instances supplémentaires, ECR) ne fait passer le compte en offre payante : seules les actions de l'ADR-23, section 1 (AWS Organizations, Control Tower, accord HIPAA ou SEC dans AWS Artifact, etc.) ont cet effet. Ils consomment des crédits, mais **seulement pendant que les environnements existent** : `lab` et `dev` sont détruits après chaque séance et reconstruits à la demande, notamment pour la démonstration finale.

## Décision

### 1. Entrée : un ALB devant deux edges Nginx en Auto Scaling

- Un **Application Load Balancer** public (`internet-facing`), dans les deux subnets publics. Écouteur HTTPS 443 avec la politique TLS `ELBSecurityPolicy-TLS13-1-2-2021-06` ; dans le lab et dans `dev` sans domaine, un écouteur HTTP 80 qui redirige vers 443. Suppression des en-têtes invalides (`drop_invalid_header_fields`), protection contre la désynchronisation en mode le plus strict, journaux d'accès dans un bucket S3 chiffré (cycle de vie de 7 jours), protection contre la suppression désactivée (l'environnement est détruit après chaque séance).
- **Certificat de l'écouteur :** importé dans ACM (l'import est gratuit) : certificat Cloudflare Origin CA sur `dev` avec un domaine, certificat de la CA de test dans le lab et dans `dev` sans domaine. La clé privée vient de SSM Parameter Store, jamais du dépôt.
- **Verrouillage de l'origine (ADR-10) porté par l'ALB :** TLS mutuel de l'ALB en mode `verify`, avec un *trust store* qui contient le certificat d'Authenticated Origin Pulls de Cloudflare (`dev` avec un domaine) ou la CA de test (lab, et `dev` sans domaine). `sg-alb` n'accepte que les plages IP de Cloudflare, lues par Terraform (`dev` avec un domaine), ou l'IP d'administration (lab, `dev` sans domaine).
- **Deux edges Nginx** (t3.small) dans un **groupe Auto Scaling** réparti sur les deux zones (minimum 2, maximum 3, suivi d'une cible de 60 % de CPU), en **subnets privés « app »**, **sans IPv4 publique**. Contrôle de santé de type ELB (`/healthz` local de Nginx), délai de grâce de 300 secondes, *instance refresh* à chaque nouvelle version du modèle de lancement.
- L'ALB parle à Nginx en HTTPS 443 (rechiffrement). Le certificat de Nginx est autosigné, généré au démarrage : l'ALB ne valide pas les certificats de ses cibles.
- **Configuration d'un edge recréé par l'Auto Scaling :** le *user data* du modèle de lancement lance `ansible-pull` sur le dépôt, à un commit épinglé (variable du modèle de lancement), avec le playbook de l'edge. Aucun secret n'est nécessaire sur l'edge. Les autres serveurs restent configurés par `ansible-playbook`, avec un inventaire dynamique `aws_ec2` filtré par les tags `env` et `role`.
- Nginx garde son rôle : rate limiting, en-têtes de sécurité, `proxy_cache`, et dans le lab ModSecurity ou Coraza avec OWASP CRS. Il lit l'IP du client dans `X-Forwarded-For`, uniquement depuis le CIDR du VPC (`set_real_ip_from`), pour que le rate limiting vise le client et non l'ALB. Sur `dev` avec un domaine, `set_real_ip_from` contient aussi les plages IP de Cloudflare, avec `real_ip_recursive on` : Nginx retient alors l'IP du client, pas celle de Cloudflare. Chaque edge a son propre cache.
- AWS WAF et CloudFront restent exclus : Cloudflare (`dev`) et ModSecurity ou Coraza (lab) jouent ce rôle.

### 2. Sortie Internet : une NAT Gateway par zone

- Une **NAT Gateway publique dans chaque subnet public** (zones a et b), chacune avec son adresse Elastic IP, toujours attachée.
- Chaque subnet privé « app » a sa table de routage : `0.0.0.0/0` vers la NAT Gateway **de sa zone**. Les subnets « data » n'ont toujours aucune route vers Internet.
- **Le bastion n'est plus une instance NAT :** contrôle source/destination réactivé, plus de règle `iptables` MASQUERADE, plus de trafic entrant depuis les subnets privés. Il reste un t3.micro en subnet public a, point d'entrée SSH de secours ; l'administration normale passe par Session Manager. Sa compromission ne donne plus la sortie Internet du cluster.

### 3. Cluster : trois serveurs k3s

- **Trois serveurs k3s** (t3.small) en **etcd embarqué** (le premier avec `--cluster-init`), répartis en zone a, zone b et zone a, et **un agent** (t3.small) en zone b. Quatre nœuds, 8 Go de mémoire au total, tous en subnets privés « app », sans IPv4 publique.
- Le jeton du cluster est dans SSM Parameter Store (`SecureString`). Les certificats de l'API portent l'IP privée de chaque serveur (`--tls-san`). L'agent connaît les trois serveurs : le répartiteur intégré de k3s bascule tout seul, sans répartiteur de charge AWS.
- **Snapshots etcd** vers un bucket S3 chiffré et versionné (`--etcd-s3`), toutes les 6 heures, conservés 7 jours.
- L'API du cluster n'est toujours **jamais exposée** : on la joint par Session Manager (redirection de port vers un serveur) ou par le bastion.
- La perte de la zone a fait perdre le quorum etcd (deux serveurs sur trois) : le cluster continue de servir les pods déjà lancés, mais n'accepte plus de changement. C'est un risque résiduel ; la variante de production répartit trois serveurs sur trois zones.
- Les Deployments de l'API et du collecteur se répartissent sur les deux zones (`topologySpreadConstraints`) ; Traefik aussi.
- **PostgreSQL ne change pas :** un StatefulSet, une seule réplique, épinglée en zone a, parce que son volume EBS est lié à une zone. Il reste **le dernier point unique de défaillance** de la plateforme ; la sauvegarde `pg_dump` toutes les 15 minutes vers S3 continue, lancée par un timer systemd d'un serveur k3s de la zone a. Variante de production : RDS Multi-AZ.

### 4. Images : ECR privé

- Deux dépôts ECR privés, `secureshop-api` et `secureshop-collector`, en `us-east-1` : tags **immuables**, **scan à l'envoi** (scan de base, gratuit), chiffrement AES-256 géré par AWS (aucune clé KMS gérée par le client), cycle de vie : 20 images taguées gardées, images sans tag supprimées après 7 jours.
- Ils vivent dans un **état Terraform `registry`** (`infra/terraform/envs/registry`), qui n'est **pas** détruit après les séances : les images survivent à la destruction de `lab` et de `dev`.
- **Publication (CI-003) :** le CI construit et scanne les images, les importe dans le cluster k3d du runner (`k3d image import`) pour les tests, puis, sur `main` et seulement si tout est vert, les pousse sur ECR avec un rôle OIDC `ci-publish`. Ce rôle n'a que `ecr:GetAuthorizationToken` et les actions d'envoi sur les deux dépôts ; sa confiance est limitée au dépôt GitHub et à la branche `main`. Il est créé dans `aws-iam/` (ID-004), avec la même *permission boundary*. Les images restent taguées par le SHA du commit et référencées par digest dans les overlays.
- **Téléchargement :** les nœuds k3s s'authentifient avec le rôle de leur instance, par le plugin `ecr-credential-provider` de kubelet (version épinglée dans TF-006). Ni `imagePullSecrets`, ni identifiant stocké. Les pods n'atteignent toujours pas l'IMDS (IMDSv2, limite de sauts à 1).
- Les images d'outils tiers téléchargées depuis `ghcr.io` (gitleaks, uv…) ne changent pas.

### 5. Garde-fous (`secureshop-guardrails`)

- **Retiré :** le refus de création de NAT Gateway, et le refus des répartiteurs de charge **de type Application**.
- **Gardé :** régions autres que `us-east-1`, CloudTrail, utilisateurs et clés IAM, `organizations:*`, `controltower:*`, `artifact:AcceptAgreement`, Marketplace, réservations et Savings Plans, types d'instance non éligibles, clusters EKS, points de terminaison VPC d'interface.
- **Nouveau :** les répartiteurs de type Network et Gateway restent interdits. Si IAM ne permet pas de filtrer `CreateLoadBalancer` par type, cette règle passe par Checkov et la revue de code.

### 6. Crédits

- **Coût horaire d'un environnement démarré : environ 0,30 $** (tarifs à la demande d'`us-east-1`, relevés le 15/12/2026, à vérifier dans le calculateur de prix AWS) :

| Élément | Coût par heure |
|---|---|
| 2 NAT Gateways et leurs 2 adresses IPv4 | ≈ 0,10 $ |
| 4 nœuds k3s t3.small | ≈ 0,083 $ |
| 2 edges t3.small | ≈ 0,042 $ |
| ALB (heures, LCU, 2 adresses IPv4) | ≈ 0,040 $ |
| Bastion t3.micro et son adresse IPv4 | ≈ 0,015 $ |
| Volumes EBS gp3 (≈ 7 × 20 Go) | ≈ 0,015 $ |

- **Budget du projet :** 30 séances de 8 heures sur `lab` (240 h) et `dev` démarré pendant la moitié d'entre elles (120 h) font environ 110 $, plus le trafic des NAT Gateways, le stockage ECR et S3 : **environ 115 $**. C'est plus que les 100 $ de crédits initiaux : **les activités guidées de la console, qui donnent jusqu'à 100 $ de plus, sont un prérequis du J1** (200 $ au total, marge d'environ 85 $).
- **L'ALB et les NAT Gateways ne s'arrêtent pas** : ils coûtent tant qu'ils existent, même instances arrêtées. L'arrêt automatique du soir (EventBridge Scheduler) ne suffit plus : **`terraform destroy` de `lab` et de `dev` à la fin de chaque séance est obligatoire**. Un environnement oublié coûte environ 7 $ par jour.
- **Suivi :** AWS Budgets avec un budget **mensuel de 150 $** (alertes à 50 %, 80 % et 100 %) et un budget **quotidien de 8 $** (alerte à 100 %), qui signale un environnement oublié dès le lendemain ; alertes de l'offre gratuite activées ; solde des crédits sur la page « Free Tier » de la console.
- **Démonstration finale :** `dev` est reconstruit par `terraform apply` le jour de la démonstration, puis détruit.

## Conséquences

- **Ce qu'on gagne :** l'entrée survit à la perte d'un edge ou d'une zone, la sortie Internet ne dépend plus du bastion, le control plane survit à la perte d'un serveur, les images sont privées et scannées à l'envoi. Le bastion n'est plus une cible critique.
- **Ce que ça coûte :** environ 0,30 $ par heure au lieu de 0,09 $ ; la destruction en fin de séance devient obligatoire ; le prérequis des activités guidées ; un état Terraform de plus (`registry`) ; le trafic entre zones est facturé (environ 0,01 $ par Go dans chaque sens).
- **Ce qui reste :** PostgreSQL en conteneur, seul point unique de défaillance ; un seul compte AWS pour `lab` et `dev` ; le quorum etcd perdu avec la zone a. L'objectif de 99,5 % reste un objectif de la variante de production.
- **Variante de production** (présentée au comité, non déployée) : AWS Organizations avec un compte par environnement, IAM Identity Center avec SCIM, RDS Multi-AZ, trois serveurs k3s sur trois zones ou EKS, AWS WAF si Cloudflare n'est pas retenu.
- **Tickets touchés :** LAB-002 et LAB-003 (lab manuel sans NAT, crédits), ID-001 et ID-004 (garde-fous, rôle `ci-publish`, budgets), TF-002 (NAT Gateways et routes par zone), TF-003 (`sg-alb`, flux), TF-004 (ALB, Auto Scaling des edges, bastion d'administration), TF-006 (trois serveurs, snapshots etcd, `ecr-credential-provider`), TF-007 (Cloudflare vers l'ALB), TF-008 (destruction obligatoire, budgets), ANS-001, ANS-004, ANS-007 et ANS-008 (inventaire dynamique, `ansible-pull`, IP réelle, mTLS sur l'ALB, plus de MASQUERADE), K8S-001 et K8S-006 (répartition sur les zones), CI-003 (ECR et état `registry`), SEC-004 (tests de l'origine sur l'ALB).

## Sources

- [AWS Free Tier plans](https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/free-tier-plans.html) : seules les actions de l'ADR-23, section 1, font passer le compte en offre payante.
- [Amazon VPC pricing](https://aws.amazon.com/vpc/pricing/), [Elastic Load Balancing pricing](https://aws.amazon.com/elasticloadbalancing/pricing/), [Amazon EC2 On-Demand pricing](https://aws.amazon.com/ec2/pricing/on-demand/), [Amazon ECR pricing](https://aws.amazon.com/ecr/pricing/).
- [Mutual TLS authentication for Application Load Balancers](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/mutual-authentication.html).
- [k3s High Availability with embedded etcd](https://docs.k3s.io/datastore/ha-embedded).
