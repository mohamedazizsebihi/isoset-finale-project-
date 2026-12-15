# Modèle de menaces de SecureShop

| Version | Date | Contenu | Validation |
|---|---|---|---|
| 1 | 13/12/2026 | Version initiale (sprint 1), écrite avant le code, à partir des schémas d'architecture | En attente du RSSI (rôle tenu par le formateur) |
| 1.1 | 15/12/2026 | Mise à jour selon l'ADR-24 : ALB avec TLS mutuel en point d'entrée, edges privés en Auto Scaling, une NAT Gateway par zone (le bastion n'est plus une instance NAT), trois serveurs k3s et snapshots etcd dans S3, images sur ECR privé ; menaces M28 à M34 ajoutées, M9, M11, M14, M16, M18 et M22 révisées | En attente du RSSI (rôle tenu par le formateur) |
| 1.2 | 15/12/2026 | APP-005 : M10 en place côté code (file bornée, délai de 0,5 s), nouvelle menace M35 (événements perdus sans bruit) | En attente du RSSI |
| 2 | Sprint 4 | Intègre les constats de l'attaque Red Team (SEC-002) et leurs corrections (SEC-003) | À faire |

Méthode : STRIDE simplifié. Sources : [architecture.html](../projet/architecture.html) (flux, section 11), [scenario entreprise.md](<../projet/scenario entreprise.md>) (les quatre constats de l'audit), l'[ADR-23](../adr/ADR-23-offre-gratuite.md) (offre gratuite) et l'[ADR-24](../adr/ADR-24-haute-disponibilite.md) (haute disponibilité et ECR).

## 1. Périmètre

Inclus : la boutique (`api-python`, `collector-go`, PostgreSQL, Redis) dans k3s (trois serveurs en etcd embarqué et un agent), la chaîne d'entrée (Cloudflare, ALB, Nginx sur deux edges en Auto Scaling, Traefik), la sortie Internet (une NAT Gateway par zone), le bastion d'administration, les sauvegardes dans S3 (snapshots etcd, `pg_dump`), le compte AWS unique, l'identité (Entra ID, fédération SAML, rôles IAM) et la chaîne de livraison (GitHub, GitHub Actions, ECR, `ansible-pull` des edges).

Exclus : le paiement, délégué à un prestataire par redirection (aucune donnée de carte n'est stockée), le frontend optionnel et midPoint (bonus, sur le poste du formateur).

## 2. Actifs

| # | Actif | Pourquoi il compte |
|---|---|---|
| A1 | Comptes clients : e-mail, hachage du mot de passe, `token_version` | Données personnelles (RGPD) ; cible du constat 1 |
| A2 | Commandes et adresses | Données personnelles ; confidentialité entre clients |
| A3 | Clé de signature des JWT | Qui la détient se fait passer pour n'importe quel client |
| A4 | Compte AWS (rôles IAM, CloudTrail, état Terraform, crédits) | Un seul compte porte `lab` et `dev` ; sa perte arrête le projet |
| A5 | Identités du personnel dans Entra ID | Porte d'entrée de toute l'administration (constat 3) |
| A6 | Chaîne de livraison : dépôt public, workflows, images ECR, rôle OIDC `ci-publish`, playbook de l'edge tiré par `ansible-pull` | Une image ou une configuration altérée part en déploiement |
| A7 | Disponibilité de la boutique | Constat 2 : 80 000 € perdus en 3 heures |
| A8 | Journaux d'audit (CloudTrail, auditd, journaux de connexion) | Exigés par l'assureur (constat 4), 12 mois |
| A9 | Sauvegardes dans S3 : snapshots etcd (qui contiennent les Secrets Kubernetes, dont A3) et `pg_dump` (A1, A2) | Qui les lit obtient les secrets et les données ; qui les efface empêche la restauration |

## 3. Flux et frontières de confiance

```text
Internet ──(1)──▶ Cloudflare ──(2)──▶ ALB (mTLS) ──(3)──▶ 2 edges Nginx ──(4)──▶ Traefik ──▶ api-python ──▶ PostgreSQL
                  (si domaine)        subnets publics     subnets privés      subnets privés  │      └──▶ Redis (cache)
                                                          (Auto Scaling)                      └──(5)──▶ collector-go
Administrateur ──(6)──▶ Entra ID (MFA) ──SAML──▶ rôles IAM ──▶ Session Manager ──▶ bastion, API k3s
GitHub Actions ──(7)──▶ OIDC ──▶ rôle de déploiement (dev) ; rôle ci-publish (main) ──▶ ECR ──▶ nœuds k3s (rôle d'instance)
Nœuds k3s et edges ──(8)──▶ NAT Gateway de leur zone ──▶ Internet ; serveurs k3s ──▶ S3 (snapshots etcd, pg_dump)
Edge recréé ──(9)──▶ ansible-pull du dépôt public, à un commit épinglé
```

| Frontière | Ce qui la franchit | Contrôle principal |
|---|---|---|
| (1) Internet → périmètre | Requêtes des clients et des attaquants | WAF, DDoS et rate limiting de Cloudflare ; dans le lab, ModSecurity ou Coraza avec OWASP CRS sur les edges |
| (2) Périmètre → ALB (origine) | Requêtes filtrées | `sg-alb` limité aux IP de Cloudflare (sinon à l'IP d'administration) ; TLS mutuel de l'ALB en mode `verify` avec le certificat d'Authenticated Origin Pulls ou la CA de test ; politique TLS 1.3/1.2 |
| (3) ALB → edges | Requêtes rechiffrées en HTTPS | Edges en subnets privés, sans IPv4 publique ; `sg-edge` n'accepte que `sg-alb` ; IP du client lue dans `X-Forwarded-For` depuis le seul CIDR du VPC |
| (4) Edges → ingress | Trafic vers Traefik | Security groups en moindre privilège, NetworkPolicy default-deny |
| (5) API → collecteur | Événements de sécurité | Service ClusterIP, contrat JSON strict, corps limité |
| (6) Humain → AWS | Sessions d'administration | SAML avec MFA, rôles sans clé, permission boundary `secureshop-guardrails` |
| (7) CI → AWS | Déploiement vers `dev`, envoi des images sur ECR | OIDC limité au dépôt et à l'environnement `dev` (déploiement) ou à la branche `main` (`ci-publish`), approbation, aucune clé |
| (8) Cluster → Internet et S3 | Mises à jour, téléchargements, sauvegardes | Une NAT Gateway par zone, hors de portée d'un attaquant du bastion ; subnets « data » sans route vers Internet ; buckets chiffrés à accès restreint |
| (9) Dépôt public → edges | Playbook et rôles Ansible de l'edge | Commit épinglé dans le modèle de lancement, changé par Pull Request relue ; aucun secret sur l'edge |

## 4. Menaces et contre-mesures

Statut : **prévu** (contre-mesure décidée, pas encore livrée), **en place**, **vérifié** (preuve obtenue). Toutes sont prévues à la version 1, sauf les contrôles de LAB-001 (gitleaks et protection de `main`).

| # | STRIDE | Actif | Menace | Contre-mesure | Vérification | Ticket | Statut |
|---|---|---|---|---|---|---|---|
| M1 | Spoofing | A1 | Bourrage d'identifiants sur `/auth/login` (constat 1) | Ralentissement progressif par e-mail et par IP stocké en base ; réponse identique pour tout échec ; événement `LoginFailed` et alerte sur un pic ; rate limiting Nginx et Cloudflare | Tests pytest (429 après 5 échecs, réponses identiques) ; tentatives bornées sur le lab | APP-001, APP-005, ANS-007, K8S-006 | prévu |
| M2 | Information disclosure | A1 | Énumération des comptes par la connexion : message ou temps de réponse différent selon que l'e-mail existe | Même code et même message ; hachage factice calculé pour un e-mail inconnu ; ralentissement appliqué même aux e-mails inconnus | Tests pytest comparant les réponses | APP-001 | prévu |
| M3 | Spoofing | A3 | Jeton JWT forgé (algorithme `none`, autre algorithme, mauvaise clé) | Algorithme imposé côté serveur (HS256), signature, émetteur, audience et expiration vérifiés ; clé de 32 octets au moins dans un Secret Kubernetes, jamais dans le dépôt | Tests pytest sur des jetons falsifiés ; gitleaks | APP-001, K8S-002 | prévu |
| M4 | Spoofing | A1 | Réutilisation d'un jeton après déconnexion ou changement de mot de passe | JWT de 15 minutes ; `token_version` lu en base à chaque requête et incrémenté à la déconnexion ; aucune liste de révocation dans Redis (ADR-21) | Tests pytest, y compris sans Redis | APP-001 | prévu |
| M5 | Information disclosure | A1 | Fuite des mots de passe par la base ou les journaux | Hachage argon2id ; mot de passe jamais journalisé ni renvoyé ; aucune donnée personnelle dans les journaux ni dans le cache | Tests pytest sur les journaux capturés ; revue | APP-001 | prévu |
| M6 | Tampering | A1, A2 | Injection SQL | Requêtes paramétrées par l'ORM, validation Pydantic, aucune concaténation | Bandit, Semgrep, ZAP | APP-001, APP-002, CI-002 | en place |
| M7 | Information disclosure | A2 | Lecture de la commande d'un autre client (IDOR) | Filtre par propriétaire dans chaque requête ; 404 pour une commande d'autrui | Tests pytest ; attaque Red Team | APP-002, SEC-002 | en place |
| M8 | Information disclosure | A2 | Réponse privée mise en cache par le CDN (web cache deception) ou cache empoisonné | Pas de cache sur `/auth/*`, `/orders*` et les requêtes avec `Authorization` ; `Cache-Control: private, no-store` ; clé de cache stricte | Tests de cache sur le lab | ANS-007, SEC-004 | prévu |
| M9 | Denial of service | A7 | Saturation de l'API (Black Friday, constat 2, ou attaque) | Cache Redis évinçable, requests et limits, HPA, rate limiting Nginx et Cloudflare ; l'API fonctionne sans Redis ; edges en Auto Scaling (2 à 3, cible de 60 % de CPU) derrière l'ALB | k6 sur le lab, par un humain | APP-008, K8S-006, APP-007, TF-004 | prévu |
| M10 | Denial of service | A7 | Collecteur saturé par des corps géants ou une panne qui bloque l'API | Corps limité à 64 Kio (413) ; envoi des événements par une file bornée (1 000) et un seul thread, délai de 0,5 s : la requête n'attend jamais le collecteur, une file pleine abandonne l'événement au lieu de bloquer | `go test` (413) ; pytest : collecteur arrêté (connexion 200, commande 201), collecteur bloqué (`publish()` rend la main), file pleine | APP-004, APP-005 | en place (code) ; lab prévu avec K8S-001 |
| M11 | Spoofing | A7 | Contournement du WAF en attaquant directement l'origine | `sg-alb` limité aux IP de Cloudflare et TLS mutuel de l'ALB (Authenticated Origin Pulls) ; sans domaine, limité à l'IP d'administration ; edges sans IPv4 publique, joignables par l'ALB seulement (`sg-edge`) | Test d'accès direct sur le lab : ALB sans certificat client refusé, edges injoignables | TF-003, TF-004, TF-007, ANS-007, SEC-004 | prévu |
| M12 | Spoofing | A5, A4 | Vol des identifiants d'un administrateur | MFA (security defaults), élévation temporaire sur `DevAdmin`, sessions d'une heure au plus, root réservé à l'urgence avec alerte à chaque connexion | Journaux de connexion Entra ID ; test sans MFA | ID-003, ID-004, ID-005 | prévu |
| M13 | Elevation of privilege | A4, A5 | Accès conservés après un départ (constat 3) | Désactivation du compte Entra ID et « Revoke active sessions » ; revues d'accès ; aucun compte partagé ni utilisateur IAM | Scénario de départ rejoué ; revue d'accès | ID-006, LAB-004 | prévu |
| M14 | Tampering | A4, A8 | Arrêt de CloudTrail, création de clés d'accès, passage du compte en offre payante ou création d'un service exclu (EKS, répartiteur Network ou Gateway, point de terminaison VPC d'interface) | Permission boundary `secureshop-guardrails` (CloudTrail, IAM, `organizations:*`, Marketplace, régions autres que `us-east-1`, EKS, points de terminaison d'interface) ; répartiteurs Network et Gateway refusés par la boundary, ou par Checkov et la revue si IAM ne filtre pas le type (ADR-24) | Test de refus par la permission boundary | ID-001, ID-004 | prévu |
| M15 | Elevation of privilege | A4 | Un droit sur `lab` déborde sur `dev`, les deux étant dans le même compte | Droits cloisonnés par le tag `env`, VPC sans peering, états Terraform séparés (`lab`, `dev`, `registry`) | Matrice de droits vérifiée par script | ID-004, TF-008 | prévu |
| M16 | Elevation of privilege | A4, A6, A9 | Un pod vole les identifiants du nœud par le service de métadonnées ; le rôle de nœud lit ECR et écrit les snapshots etcd | IMDSv2 avec une limite de sauts à 1 ; rôle de nœud minimal : lecture seule des deux dépôts ECR (`ecr-credential-provider`), écriture des snapshots dans son seul bucket ; aucun `imagePullSecrets` | Test depuis un pod | TF-006 | prévu |
| M17 | Elevation of privilege | A7 | Évasion de conteneur ou mouvement latéral entre pods | PSA `restricted`, conteneurs non root, RBAC minimal, NetworkPolicy default-deny | kube-bench, Kyverno, tests de connectivité | K8S-004, K8S-005, K8S-007 | prévu |
| M18 | Tampering | A6 | Image altérée ou vulnérable déployée | Versions épinglées, scan Trivy bloquant, images testées dans k3d avant tout envoi, images taguées par SHA et référencées par digest ; ECR privé, tags immuables, scan à l'envoi ; `id-token: write` réservé au job de publication (voir M30) | Trivy, Kyverno, scan ECR | APP-006, CI-002, CI-003 | en place (images épinglées par digest, Trivy bloquant sur les CVE critiques en CI, blocage prouvé à chaque run par un canari) ; tests dans k3d et publication sur ECR prévus (CI-003) |
| M19 | Elevation of privilege | A4, A6 | Un workflow non autorisé (branche, fork) obtient le rôle de déploiement | Confiance OIDC limitée au dépôt et à l'environnement `dev`, approbation, permission boundary sur le rôle du CI | Test depuis une autre branche | ID-004, CI-004 | prévu |
| M20 | Information disclosure | A3, A4 | Secret commité dans le dépôt public | gitleaks en pre-commit et en CI, GitGuardian ; `*.tfvars` non versionnés, valeurs dans SSM Parameter Store | gitleaks | LAB-001, CI-002 | en place (blocage prouvé à chaque run par un canari, rapport publié) |
| M21 | Repudiation | A8 | Action d'administration non attribuable | Sessions nommées par l'UPN, CloudTrail conservé 12 mois, auditd, sudo journalisé ; preuves exportées avant la fermeture du compte | CloudTrail, tests testinfra | ID-001, ANS-003 | prévu |
| M22 | Elevation of privilege | A4 | Compromission du bastion, point d'entrée SSH de secours vers les nœuds privés. Depuis l'ADR-24, elle ne donne plus la sortie Internet du cluster | Le bastion n'est plus une instance NAT : contrôle source/destination actif, aucune règle MASQUERADE, aucun trafic entrant depuis les subnets privés ; SSH par clé depuis l'IP d'administration, administration normale par Session Manager, durcissement Ansible, fail2ban, auditd | Molecule, Lynis ; `terraform test` (`source_dest_check` actif, routes des subnets « app » vers les NAT Gateways) | LNX-002, ANS-002, ANS-003, TF-002, TF-004 | prévu |
| M23 | Information disclosure | A7 | Reconnaissance par `/metrics` depuis Internet : routes, volume de commandes, erreurs en cours | `/metrics` sur un port séparé (9000), absent du Service visé par l'ingress ; NetworkPolicy limitant ce port à Prometheus ; blocage de `/metrics` par le WAF | Test pytest (404 sur le port de l'API) ; `curl` à travers l'ALB du lab | APP-003, K8S-003, K8S-004, ANS-007 | en place (port séparé) ; le reste prévu |
| M24 | Denial of service | A7 | Explosion du nombre de séries Prometheus par des URL ou des méthodes inventées (cardinalité), qui sature la mémoire du cluster | Label `route` = modèle de la route, `unmatched` pour toute 404, `other` pour une méthode inconnue ; aucun identifiant dans les labels | Tests pytest (100 URL inventées → une seule série) | APP-003 | en place |
| M25 | Denial of service | A7 | Panne de la base qui rend tous les pods « non prêts » d'un coup (panne en cascade, I15) | `/readyz` ne contacte pas la base ; 503 avec `Retry-After` sur les routes qui en ont besoin ; métrique `api_db_up` et alerte `ApiDatabaseDown` | Tests pytest (base injoignable) ; `promtool test rules` | APP-003, K8S-006 | en place |
| M26 | Denial of service, Tampering | A7 | Pollution du cache Redis par des pages ou des identifiants inventés, qui chassent les bonnes entrées ; valeur modifiée dans Redis | Clés bornées (pages de 20, 50 ou 100, dix premières seulement ; aucune réponse 404) ; chaque valeur lue revalidée par Pydantic ; ACL Redis et NetworkPolicy | Tests pytest (pages inhabituelles, valeur corrompue) | APP-008, K8S-008, K8S-004 | en place (code) ; ACL et NetworkPolicy prévues |
| M27 | Information disclosure | A1, A2 | Données personnelles ou commandes copiées dans Redis, non chiffré au repos | Seul le catalogue public est mis en cache ; les routes `/auth` et `/orders` n'ont pas accès au cache | Test pytest (après inscription, connexion et commande, Redis ne contient que des clés `product…`, sans e-mail) | APP-008 | en place |
| M28 | Spoofing, Tampering | A7, A1 | ALB mal configuré : TLS mutuel désactivé ou en mode `passthrough`, *trust store* trop large, politique TLS faible, écouteur HTTP qui ne redirige pas, en-têtes invalides transmis (désynchronisation, *request smuggling*) | TLS mutuel en mode `verify` ; *trust store* limité au certificat d'Authenticated Origin Pulls (`dev`) ou à la CA de test (lab) ; `ELBSecurityPolicy-TLS13-1-2-2021-06` ; redirection 80 vers 443 ; `drop_invalid_header_fields` et protection contre la désynchronisation en mode le plus strict ; clé du certificat dans SSM, jamais dans le dépôt | `terraform test` (assertions sur l'écouteur et le *trust store*), Checkov ; sur le lab, requête sans certificat client ou signé par une autre CA refusée | TF-004, TF-007, ANS-007, SEC-004 | prévu |
| M29 | Spoofing, Repudiation | A7, A8 | En-tête `X-Forwarded-For` forgé pour contourner le rate limiting ou fausser les journaux, l'edge ne voyant que l'IP de l'ALB | `set_real_ip_from` limité au CIDR du VPC : seule l'adresse ajoutée par l'ALB est retenue. Sur `dev` avec un domaine, `set_real_ip_from` contient aussi les plages IP de Cloudflare, avec `real_ip_recursive on` (ADR-24) : Nginx retient l'IP du client, pas celle de Cloudflare | Test sur le lab avec un `X-Forwarded-For` forgé : le rate limiting vise l'IP réelle | ANS-004, SEC-004 | prévu |
| M30 | Elevation of privilege, Tampering | A6 | Abus du rôle `ci-publish` : un workflow d'une autre branche, d'une Pull Request ou d'un fork pousse une image piégée sur ECR, ou réécrit un tag existant | Confiance OIDC limitée au dépôt et à la branche `main` ; droits limités à `ecr:GetAuthorizationToken` et aux actions d'envoi sur les deux dépôts ; permission boundary ; tags immuables ; envoi seulement après des tests verts ; overlays par digest | Test depuis une autre branche (refus de `AssumeRoleWithWebIdentity`) ; réécriture d'un tag refusée ; matrice de droits vérifiée par script | ID-004, CI-003 | prévu |
| M31 | Tampering | A6, A7 | Chaîne d'approvisionnement de l'edge : `ansible-pull` tire du dépôt public un playbook altéré (commit malveillant, branche réécrite) au démarrage d'un edge recréé par l'Auto Scaling | Commit épinglé par son SHA complet dans le modèle de lancement, changé par Pull Request relue ; protection de `main` (ni push direct ni push forcé) ; collections Ansible épinglées ; aucun secret sur l'edge | `terraform test` (la variable est un SHA de 40 caractères) ; revue de code | TF-004, ANS-001, ANS-004, LAB-001 | prévu |
| M32 | Information disclosure, Tampering | A9, A3, A1 | Lecture ou effacement des snapshots etcd (qui contiennent les Secrets Kubernetes : clé JWT, mots de passe de la base et de Redis) ou des sauvegardes `pg_dump` dans S3 | Buckets chiffrés, versionnés, accès public bloqué ; politique de bucket limitée au rôle des serveurs k3s ; conservation de 7 jours ; jeton du cluster dans SSM (`SecureString`). Option à évaluer dans TF-006 : chiffrement des Secrets au repos par k3s (`--secrets-encryption`) | Checkov ; `terraform test` (politique de bucket) ; lecture refusée avec un autre rôle | TF-006, TF-005 | prévu |
| M33 | Denial of service | A7 | Perte d'un edge, d'une NAT Gateway, d'un serveur k3s ou d'une zone | Deux edges en Auto Scaling sur deux zones (contrôle de santé ELB) ; une NAT Gateway par zone ; trois serveurs k3s en etcd embarqué, agent qui connaît les trois serveurs ; API, collecteur et Traefik répartis sur les zones. Résiduel : la perte de la zone a fait perdre le quorum etcd, PostgreSQL reste unique (section 6) | Sur le lab, par un humain : arrêt d'un edge, puis d'un serveur k3s, la boutique répond | TF-002, TF-004, TF-006, K8S-001, K8S-006 | prévu |
| M34 | Denial of service | A4 | Crédits épuisés par un environnement oublié : l'ALB et les NAT Gateways coûtent même instances arrêtées (environ 7 $ par jour) | `terraform destroy` de `lab` et de `dev` obligatoire à la fin de chaque séance ; budget mensuel de 150 $ et budget quotidien de 8 $ ; alertes de l'offre gratuite ; activités guidées faites avant le J1 | Alerte du budget quotidien ; solde des crédits relevé à chaque séance | ID-001, TF-008, LAB-003 | prévu |
| M35 | Repudiation, Denial of service | A7, A8 | Événements perdus sans bruit (collecteur en panne, file pleine) : pendant une attaque, l'alerte sur `LoginFailed` ne se déclenche pas | `api_events_total{type, outcome}` compte chaque envoi réussi, échoué ou abandonné ; un avertissement par panne dans le journal ; le journal structuré `secureshop.events` garde chaque événement | pytest (compteurs `failed` et `dropped`, un seul avertissement par panne) ; alerte sur `outcome` différent de `sent` | APP-005, K8S-006 | en place (compteur) ; alerte prévue |

## 5. Priorités du sprint 1

Les menaces M1 à M5 et M10 sont traitées dès le sprint 1, par APP-001 et APP-004 : elles répondent au constat 1, le seul incident réel de l'audit. M20 est déjà en place depuis LAB-001.

## 6. Risques résiduels acceptés

Ces risques sont présentés au comité de pilotage (DOC-003) avec la variante de production.

| Risque | Pourquoi il est accepté pendant la phase Phoenix | Variante de production |
|---|---|---|
| PostgreSQL en conteneur, dernier point unique de défaillance (une réplique en zone a) ; la perte de la zone a fait perdre le quorum etcd (deux serveurs sur trois) | Crédits limités (ADR-24) ; le volume EBS est lié à une zone | RDS Multi-AZ, trois serveurs k3s sur trois zones ou EKS |
| L'ALB ne valide pas le certificat autosigné des edges | Le trafic reste dans le VPC ; une CA privée gérée serait payante | Certificats des edges signés par une CA privée |
| Le projet coûte environ 115 $ pour 200 $ de crédits, à condition de détruire les environnements après chaque séance | Haute disponibilité de l'ADR-24 (ALB, NAT Gateways, instances supplémentaires) | Budget de production |
| `lab` et `dev` dans le même compte AWS | AWS Organizations ferait quitter l'offre gratuite | Un compte par environnement, SCP |
| Sans domaine, pas de Cloudflare : WAF et CDN reproduits par ModSecurity ou Coraza et `proxy_cache` | Le domaine est payant | Cloudflare devant l'origine |
| Pas de SCIM : un départ dépend de la désactivation dans Entra ID | Pas d'IAM Identity Center sans Organizations | IAM Identity Center avec SCIM |
| Le ralentissement d'APP-001 s'appuie sur PostgreSQL : une rafale répartie sur de nombreuses IP et de nombreux comptes reste possible | Défense en profondeur avec Nginx et Cloudflare | Bot management, détection d'anomalies |
