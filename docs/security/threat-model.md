# Modèle de menaces de SecureShop

| Version | Date | Contenu | Validation |
|---|---|---|---|
| 1 | 13/12/2026 | Version initiale (sprint 1), écrite avant le code, à partir des schémas d'architecture | En attente du RSSI (rôle tenu par le formateur) |
| 2 | Sprint 4 | Intègre les constats de l'attaque Red Team (SEC-002) et leurs corrections (SEC-003) | À faire |

Méthode : STRIDE simplifié. Sources : [architecture.html](../projet/architecture.html) (flux, section 11), [scenario entreprise.md](<../projet/scenario entreprise.md>) (les quatre constats de l'audit) et l'[ADR-23](../adr/ADR-23-offre-gratuite.md) (offre gratuite).

## 1. Périmètre

Inclus : la boutique (`api-python`, `collector-go`, PostgreSQL, Redis) dans k3s, la chaîne d'entrée (Cloudflare, Nginx sur `edge`, Traefik), le bastion qui sert aussi d'instance NAT, le compte AWS unique, l'identité (Entra ID, fédération SAML, rôles IAM) et la chaîne de livraison (GitHub, GitHub Actions, GHCR).

Exclus : le paiement, délégué à un prestataire par redirection (aucune donnée de carte n'est stockée), le frontend optionnel et midPoint (bonus, sur le poste du formateur).

## 2. Actifs

| # | Actif | Pourquoi il compte |
|---|---|---|
| A1 | Comptes clients : e-mail, hachage du mot de passe, `token_version` | Données personnelles (RGPD) ; cible du constat 1 |
| A2 | Commandes et adresses | Données personnelles ; confidentialité entre clients |
| A3 | Clé de signature des JWT | Qui la détient se fait passer pour n'importe quel client |
| A4 | Compte AWS (rôles IAM, CloudTrail, état Terraform, crédits) | Un seul compte porte `lab` et `dev` ; sa perte arrête le projet |
| A5 | Identités du personnel dans Entra ID | Porte d'entrée de toute l'administration (constat 3) |
| A6 | Chaîne de livraison : dépôt public, workflows, images GHCR | Une image altérée part en déploiement |
| A7 | Disponibilité de la boutique | Constat 2 : 80 000 € perdus en 3 heures |
| A8 | Journaux d'audit (CloudTrail, auditd, journaux de connexion) | Exigés par l'assureur (constat 4), 12 mois |

## 3. Flux et frontières de confiance

```text
Internet ──(1)──▶ Cloudflare ──(2)──▶ Nginx edge ──(3)──▶ Traefik ──▶ api-python ──▶ PostgreSQL
                  (si domaine)        subnet public        subnet privé    │      └──▶ Redis (cache)
                                                                           └──(4)──▶ collector-go
Administrateur ──(5)──▶ Entra ID (MFA) ──SAML──▶ rôles IAM ──▶ Session Manager ──▶ bastion, API k3s
GitHub Actions ──(6)──▶ OIDC ──▶ rôle de déploiement (dev) ; images ──▶ GHCR ──▶ k3s
```

| Frontière | Ce qui la franchit | Contrôle principal |
|---|---|---|
| (1) Internet → périmètre | Requêtes des clients et des attaquants | WAF, DDoS et rate limiting de Cloudflare ; dans le lab, ModSecurity ou Coraza avec OWASP CRS |
| (2) Périmètre → origine | Requêtes filtrées | `sg-edge` limité aux IP de Cloudflare et Authenticated Origin Pulls (sinon à l'IP d'administration) |
| (3) Subnet public → subnet privé | Trafic vers l'ingress | Security groups en moindre privilège, NetworkPolicy default-deny |
| (4) API → collecteur | Événements de sécurité | Service ClusterIP, contrat JSON strict, corps limité |
| (5) Humain → AWS | Sessions d'administration | SAML avec MFA, rôles sans clé, permission boundary `secureshop-guardrails` |
| (6) CI → AWS | Déploiement vers `dev` | OIDC limité au dépôt et à l'environnement, approbation, aucune clé |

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
| M9 | Denial of service | A7 | Saturation de l'API (Black Friday, constat 2, ou attaque) | Cache Redis évinçable, requests et limits, HPA, rate limiting Nginx et Cloudflare ; l'API fonctionne sans Redis | k6 sur le lab, par un humain | APP-008, K8S-006, APP-007 | prévu |
| M10 | Denial of service | A7 | Collecteur saturé par des corps géants ou une panne qui bloque l'API | Corps limité à 64 Kio (413) ; envoi des événements asynchrone avec un délai court : une panne du collecteur ne casse pas l'API | `go test` (413) ; test d'intégration de panne | APP-004, APP-005 | prévu |
| M11 | Spoofing | A7 | Contournement du WAF en attaquant directement l'origine | `sg-edge` limité aux IP de Cloudflare et Authenticated Origin Pulls ; sans domaine, limité à l'IP d'administration | Test d'accès direct sur le lab | TF-003, TF-007, ANS-007 | prévu |
| M12 | Spoofing | A5, A4 | Vol des identifiants d'un administrateur | MFA (security defaults), élévation temporaire sur `DevAdmin`, sessions d'une heure au plus, root réservé à l'urgence avec alerte à chaque connexion | Journaux de connexion Entra ID ; test sans MFA | ID-003, ID-004, ID-005 | prévu |
| M13 | Elevation of privilege | A4, A5 | Accès conservés après un départ (constat 3) | Désactivation du compte Entra ID et « Revoke active sessions » ; revues d'accès ; aucun compte partagé ni utilisateur IAM | Scénario de départ rejoué ; revue d'accès | ID-006, LAB-004 | prévu |
| M14 | Tampering | A4, A8 | Arrêt de CloudTrail, création de clés d'accès ou passage du compte en offre payante | Permission boundary `secureshop-guardrails` (CloudTrail, IAM, `organizations:*`, Marketplace, régions autres que `us-east-1`) | Test de refus par la permission boundary | ID-001, ID-004 | prévu |
| M15 | Elevation of privilege | A4 | Un droit sur `lab` déborde sur `dev`, les deux étant dans le même compte | Droits cloisonnés par le tag `env`, VPC sans peering, états Terraform séparés | Matrice de droits vérifiée par script | ID-004, TF-008 | prévu |
| M16 | Elevation of privilege | A4 | Un pod vole les identifiants du nœud par le service de métadonnées | IMDSv2 avec une limite de sauts à 1 ; rôle de nœud minimal | Test depuis un pod | TF-006 | prévu |
| M17 | Elevation of privilege | A7 | Évasion de conteneur ou mouvement latéral entre pods | PSA `restricted`, conteneurs non root, RBAC minimal, NetworkPolicy default-deny | kube-bench, Kyverno, tests de connectivité | K8S-004, K8S-005, K8S-007 | prévu |
| M18 | Tampering | A6 | Image altérée ou vulnérable déployée | Versions épinglées, scan Trivy bloquant, images taguées par SHA et référencées par digest, `packages: write` réservé au job de publication | Trivy, Kyverno | APP-006, CI-002, CI-003 | en place (images épinglées par digest, Trivy bloquant sur les CVE critiques en CI, blocage prouvé à chaque run par un canari) ; publication par digest prévue |
| M19 | Elevation of privilege | A4, A6 | Un workflow non autorisé (branche, fork) obtient le rôle de déploiement | Confiance OIDC limitée au dépôt et à l'environnement `dev`, approbation, permission boundary sur le rôle du CI | Test depuis une autre branche | ID-004, CI-004 | prévu |
| M20 | Information disclosure | A3, A4 | Secret commité dans le dépôt public | gitleaks en pre-commit et en CI, GitGuardian ; `*.tfvars` non versionnés, valeurs dans SSM Parameter Store | gitleaks | LAB-001, CI-002 | en place (blocage prouvé à chaque run par un canari, rapport publié) |
| M21 | Repudiation | A8 | Action d'administration non attribuable | Sessions nommées par l'UPN, CloudTrail conservé 12 mois, auditd, sudo journalisé ; preuves exportées avant la fermeture du compte | CloudTrail, tests testinfra | ID-001, ANS-003 | prévu |
| M22 | Elevation of privilege | A4 | Compromission du bastion, qui sert aussi d'instance NAT | SSH par clé depuis l'IP d'administration, Session Manager, durcissement Ansible, fail2ban, auditd | Molecule, Lynis | LNX-002, ANS-002, ANS-003 | prévu |
| M23 | Information disclosure | A7 | Reconnaissance par `/metrics` depuis Internet : routes, volume de commandes, erreurs en cours | `/metrics` sur un port séparé (9000), absent du Service visé par l'ingress ; NetworkPolicy limitant ce port à Prometheus ; blocage de `/metrics` par le WAF | Test pytest (404 sur le port de l'API) ; `curl` à travers l'edge du lab | APP-003, K8S-003, K8S-004, ANS-007 | en place (port séparé) ; le reste prévu |
| M24 | Denial of service | A7 | Explosion du nombre de séries Prometheus par des URL ou des méthodes inventées (cardinalité), qui sature la mémoire du cluster | Label `route` = modèle de la route, `unmatched` pour toute 404, `other` pour une méthode inconnue ; aucun identifiant dans les labels | Tests pytest (100 URL inventées → une seule série) | APP-003 | en place |
| M25 | Denial of service | A7 | Panne de la base qui rend tous les pods « non prêts » d'un coup (panne en cascade, I15) | `/readyz` ne contacte pas la base ; 503 avec `Retry-After` sur les routes qui en ont besoin ; métrique `api_db_up` et alerte `ApiDatabaseDown` | Tests pytest (base injoignable) ; `promtool test rules` | APP-003, K8S-006 | en place |
| M26 | Denial of service, Tampering | A7 | Pollution du cache Redis par des pages ou des identifiants inventés, qui chassent les bonnes entrées ; valeur modifiée dans Redis | Clés bornées (pages de 20, 50 ou 100, dix premières seulement ; aucune réponse 404) ; chaque valeur lue revalidée par Pydantic ; ACL Redis et NetworkPolicy | Tests pytest (pages inhabituelles, valeur corrompue) | APP-008, K8S-008, K8S-004 | en place (code) ; ACL et NetworkPolicy prévues |
| M27 | Information disclosure | A1, A2 | Données personnelles ou commandes copiées dans Redis, non chiffré au repos | Seul le catalogue public est mis en cache ; les routes `/auth` et `/orders` n'ont pas accès au cache | Test pytest (après inscription, connexion et commande, Redis ne contient que des clés `product…`, sans e-mail) | APP-008 | en place |

## 5. Priorités du sprint 1

Les menaces M1 à M5 et M10 sont traitées dès le sprint 1, par APP-001 et APP-004 : elles répondent au constat 1, le seul incident réel de l'audit. M20 est déjà en place depuis LAB-001.

## 6. Risques résiduels acceptés

Ces risques sont présentés au comité de pilotage (DOC-003) avec la variante de production.

| Risque | Pourquoi il est accepté pendant la phase Phoenix | Variante de production |
|---|---|---|
| Points uniques de défaillance : un edge, un bastion NAT, un serveur k3s, PostgreSQL en conteneur | Offre gratuite (ADR-23) | Plusieurs zones, NAT Gateway, EKS, RDS Multi-AZ |
| `lab` et `dev` dans le même compte AWS | AWS Organizations ferait quitter l'offre gratuite | Un compte par environnement, SCP |
| Sans domaine, pas de Cloudflare : WAF et CDN reproduits par ModSecurity ou Coraza et `proxy_cache` | Le domaine est payant | Cloudflare devant l'origine |
| Pas de SCIM : un départ dépend de la désactivation dans Entra ID | Pas d'IAM Identity Center sans Organizations | IAM Identity Center avec SCIM |
| Le ralentissement d'APP-001 s'appuie sur PostgreSQL : une rafale répartie sur de nombreuses IP et de nombreux comptes reste possible | Défense en profondeur avec Nginx et Cloudflare | Bot management, détection d'anomalies |
