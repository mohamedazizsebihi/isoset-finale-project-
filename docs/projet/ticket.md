# SecureShop Platform — Backlog de tickets

> Backlog du projet fil rouge, organisé par epics (un epic = un module de la formation).
> Estimation en points : 1 (très simple) · 2 · 3 · 5 · 8 (le plus complexe).
> Priorité : **P0** indispensable · **P1** important · **P2** bonus.

## Contexte d'entreprise

Ces tickets sont les demandes de la direction de **SecureShop SAS** dans le cadre du **Projet Phoenix** (reconstruction de la plateforme sur AWS après un incident de sécurité). Le scénario complet (constats, personnages, modèle d'accès, calendrier, indicateurs) est décrit dans `scenario entreprise.md`. Chaque epic indique le besoin métier et le sponsor concerné.

## Règles communes

**Definition of Done (valable pour tous les tickets)**

- [ ] Le code ou la configuration est dans Git, via une Pull Request relue.
- [ ] Les tests associés passent dans le lab et en CI.
- [ ] Les scans de sécurité concernés ne remontent aucune alerte critique.
- [ ] Aucun secret dans le dépôt (gitleaks vert).
- [ ] Les accès humains passent par le SSO ; aucune clé d'accès longue durée n'est créée.
- [ ] La documentation (README, runbook ou ADR) est mise à jour.

**Règle de test :** tout test de charge, scan de vulnérabilités ou attaque s'exécute contre l'environnement **`lab`** (sandbox AWS isolée et jetable), jamais contre `dev`, ni contre le domaine protégé par Cloudflare, ni contre une cible tierce. Les tests respectent la politique d'AWS : pas de déni de service, pas de saturation de ports, de protocoles ou de requêtes (y compris sur la connexion), et une charge bornée.

## Vue d'ensemble

| Epic | Module | Tickets | Points | Dont binômes |
|---|---|---|---|---|
| E0 — Cadrage et lab AWS | Préparation | LAB-001, LAB-002, LAB-003, LAB-004 | 12 | 12 |
| E1 — Identité et accès | M0 | ID-001, ID-002, ID-003, ID-004, ID-005, ID-006, ID-007, ID-008 | 32 | 24 |
| E2 — Linux et Git | M1 | LNX-001, LNX-002, LNX-003, LNX-004 | 13 | 13 |
| E3 — Terraform | M2 | TF-001, TF-002, TF-003, TF-004, TF-005, TF-006, TF-007, TF-008 | 34 | 34 |
| E4 — Ansible et Nginx | M3 | ANS-001, ANS-002, ANS-003, ANS-004, ANS-005, ANS-006, ANS-007, ANS-008 | 31 | 31 |
| E5 — Applications Python et Go | M4 | APP-001, APP-002, APP-003, APP-004, APP-005, APP-006, APP-007, APP-008 | 33 | 33 |
| E6 — Kubernetes | M5 | K8S-001, K8S-002, K8S-003, K8S-004, K8S-005, K8S-006, K8S-007, K8S-008 | 32 | 32 |
| E7 — CI/CD et DevSecOps | M6 | CI-001, CI-002, CI-003, CI-004 | 18 | 18 |
| E8 — Red/Blue Team | M6 | SEC-001, SEC-002, SEC-003, SEC-004 | 18 | 18 |
| E9 — Documentation | Transverse | DOC-001, DOC-002, DOC-003 | 7 | 7 |
| E10 — Gouvernance des identités (bonus) | M7, optionnel | MID-001, MID-002, MID-003, MID-004, MID-005, MID-006 | 22 | démo du formateur |
| **Total hors bonus** | | | **230** | **222** |

## Plan de réalisation (30 jours)

Le projet se déroule sur **30 jours calendaires**, soit environ 22 jours ouvrés, découpés en **4 sprints d'une semaine** suivis d'une clôture. Cette fenêtre correspond aux 30 jours de l'essai Entra ID P2 : **activer l'essai le J1**, pas avant.

### Hypothèses de charge

- Un binôme à temps plein : 22 jours × 7 h ≈ 150 heures-binôme.
- Étalonnage : LAB-002 vaut 5 points pour une demi-journée, soit environ **0,8 heure-binôme par point**. Un binôme absorbe donc environ **180 points en 30 jours**.
- Le backlog des binômes compte **160 points P0** et 62 points P1 (hors tickets du formateur et hors bonus). Avec environ 180 points de capacité, **tous les P0 sont engagés**, plus une vingtaine de points de P1. Les autres P1 deviennent des pistes d'amélioration présentées au comité.
- Ordre de réalisation des P1, du plus utile au moins utile : APP-003 → ANS-007 → APP-008 → K8S-008 → K8S-005 → CI-004 → ID-005 → ID-006 → K8S-006 → TF-007 → SEC-004 → ID-008 → ID-007 → APP-005 → K8S-007 → APP-007 → ANS-006 → DOC-002.
- À temps partiel (par exemple une demi-journée par jour), garder les P0 seulement et fournir un kit de démarrage (squelettes de modules Terraform, de rôles Ansible et de l'API).
- Le module bonus midPoint (E10) n'entre pas dans les 30 jours des binômes : le formateur le montre en démonstration.

### Prérequis du formateur (avant le J1)

| Quand | Action | Ticket |
|---|---|---|
| J-15 | Demander l'augmentation du quota de comptes de l'AWS Organization | ID-001 |
| J-7 | Créer l'organisation, les OU, les comptes `audit-logs` et `platform`, les comptes `lab` et `dev` des binômes, les SCP, le trail et les budgets | ID-001 |
| J-7 | Créer le tenant Entra ID et les deux comptes d'urgence ; inviter les élèves | ID-002 (partie formateur) |
| J-2 | Vérifier le domaine Cloudflare et préparer le dépôt partagé `secureshop-identity` (Terraform d'identité, appliqué par le formateur) | TF-007, ID-002 |
| J1 | Activer l'essai Entra ID P2, puis configurer en démonstration le SSO et le SCIM vers IAM Identity Center | ID-003 |

### Sprints

Dans chaque binôme, une personne suit la piste **infrastructure** (Linux, Terraform, Ansible) et l'autre la piste **application** (Python, Go, Kubernetes) ; les deux se relaient pour les revues de code. Les tickets en *italique* sont des P1, à réaliser si la capacité le permet.

| Sprint | Jours | Objectif du sprint | Piste infrastructure | Piste application | Charge P0 | Démo de fin de sprint |
|---|---|---|---|---|---|---|
| 1 | J1 – J7 | Accès sécurisés et serveurs durcis à la main | LAB-001, SEC-001 (version initiale), ID-002, ID-004, LAB-003, LAB-002, LNX-001, LNX-002, LNX-003 | APP-001, APP-004 | 41 | Connexion SSO avec MFA vers les deux comptes ; serveur durci à la main |
| 2 | J8 – J14 | Infrastructure en code | LNX-004, TF-001, TF-002, TF-003, TF-004, TF-005, TF-006, TF-008, *ID-005*, *ID-006* | APP-002, CI-001, *APP-003*, *APP-005* | 44 | Lab recréé par `terraform apply` ; score Lynis de référence ; scénario de départ rejoué |
| 3 | J15 – J21 | Configuration automatisée et application sur Kubernetes | ANS-001, ANS-002, ANS-008, ANS-003, ANS-004, ANS-005, *ANS-006*, *ANS-007* | APP-006, CI-002, K8S-001, K8S-002, K8S-003, *APP-008*, *K8S-005*, *ID-008* | 46 | Edge durci par Ansible et testé par Molecule ; application déployée dans le lab |
| 4 | J22 – J28 | Pipeline complet, audit externe et preuves | CI-003, SEC-002 (en équipe rouge chez un autre binôme), SEC-003, *TF-007*, *CI-004* | K8S-004, *K8S-008*, *K8S-006*, *K8S-007*, *ID-007*, *SEC-004*, *APP-007* | 22 | Déploiement par le pipeline ; rapport d'audit et correctifs |
| Clôture | J29 – J30 | Décision et décommissionnement | DOC-001, DOC-003, LAB-004 | *DOC-002* | 7 | Comité de pilotage, puis destruction et révocation avant la fin de l'essai P2 |

La capacité d'un sprint est d'environ 44 points par binôme. Le sprint 4 est volontairement plus léger en P0 : il absorbe les retards et les P1 prioritaires, et l'audit (SEC-002) demande une journée entière.

### Chemin critique

La chaîne la plus longue en points est **la piste infrastructure** : ID-002 → ID-004 → LAB-003 → TF-001 → TF-002 → TF-003 → TF-004 → TF-006 → TF-008 → ANS-001 → ANS-002 → ANS-004 → CI-003 → SEC-002 → SEC-003 → DOC-003 → LAB-004, soit 70 points hors tickets du formateur. Un retard sur l'identité (sprint 1), sur Terraform (sprint 2) ou sur le rôle `hardening` (sprint 3) décale toute la fin du projet. Si un binôme prend du retard :

1. Le formateur fournit le rôle `hardening` de référence, et le binôme écrit seulement les tests Molecule.
2. TF-007 (Cloudflare) s'arrête à `terraform plan` et à la revue de code.
3. Les P1 du sprint 4 deviennent des pistes d'amélioration présentées au comité.

### Cérémonies (rythme d'entreprise)

- **Lundi :** planification du sprint (le binôme choisit ses P1 selon la capacité restante).
- **Chaque jour :** point de 10 minutes (fait, à faire, blocages).
- **Vendredi :** démo au « DSI » (le formateur), puis rétrospective courte.
- **Revue de code :** toute Pull Request est relue par l'autre membre du binôme avant fusion.
- **Comité de changement :** chaque promotion vers `dev` (CI-004) est approuvée par le formateur.

### Definition of Ready (avant de commencer un ticket)

- Les dépendances sont terminées (ou un contournement est convenu avec le formateur).
- Les critères d'acceptation sont compris, et le moyen de les prouver (test, capture, rapport) est identifié.
- Les accès nécessaires (compte AWS, groupe Entra ID, secrets) existent.

---

## E0 — Cadrage et lab AWS

> **Besoin métier :** Préparer un environnement de travail sûr et jetable avant tout test (constats 3 et 4) · **Sponsor :** la DSI.

### LAB-001 — Mettre en place le dépôt Git et les règles de branches
- **Type :** Tâche · **Priorité :** P0 · **Points :** 2
- **Description :** Créer le dépôt `secureshop` avec la structure définie dans la description du projet, protéger la branche `main` (PR obligatoire, CI verte), ajouter `.gitignore`, `README.md` et pre-commit (gitleaks). Le pipeline complet n'arrive qu'avec CI-001 : un workflow GitHub Actions minimal (`repo-checks`), qui exécute pre-commit sur chaque Pull Request, sert de contrôle obligatoire dès ce ticket.
- **Critères d'acceptation :**
  - [ ] Arborescence conforme à la description du projet.
  - [ ] Push direct sur `main` refusé.
  - [ ] Le hook pre-commit bloque un secret factice.

### LAB-002 — Construire le lab AWS et préparer le poste de travail
- **Type :** Tâche · **Priorité :** P0 · **Points :** 5 (une demi-journée)
- **Description :** Mettre en place l'environnement `lab`, la sandbox AWS isolée et jetable où s'exécutent tous les tests du projet (charge, scans, attaques, Red/Blue), et préparer le poste de travail. Aucune VM ni cluster local : les deux serveurs (`bastion` et `edge`) sont des instances EC2, créées à la main au module M1 (console ou AWS CLI), puis recréées par Terraform au module M2. Le détail des sous-tâches se trouve plus bas.
- **Critères d'acceptation :**
  - [ ] `aws sts get-caller-identity --profile lab` retourne le compte (ou l'identité) du lab, pas celui de `dev`.
  - [ ] Le VPC `lab` (`10.30.0.0/16`) existe, sans peering ni route vers le VPC `dev`.
  - [ ] Les instances `bastion` et `edge` tournent, avec volumes chiffrés, IMDSv2 obligatoire et tags `owner`, `project`, `env=lab`.
  - [ ] `ssh bastion` fonctionne ; `ssh edge` fonctionne uniquement à travers `bastion` (`ProxyJump`) et le port 22 de `edge` n'est ouvert qu'au groupe de sécurité du bastion.
  - [ ] Aucune règle `0.0.0.0/0` sur le port 22 ; le bastion n'accepte que l'IP d'administration.
  - [ ] Les outils du poste sont installés et `scripts/check-lab.sh` affiche « OK » pour chaque contrôle.
  - [ ] Une alerte budgétaire est active (LAB-003) et la procédure d'arrêt des instances est documentée.
- **Dépendances :** LAB-001, LAB-003, ID-004

#### Détail de LAB-002

**Principe :** le poste de travail ne contient que des outils. Tout ce qui est serveur, réseau ou cluster vit sur AWS.

| Élément | Où | Remarque |
|---|---|---|
| Git, AWS CLI v2, Terraform, Ansible, kubectl, client SSH | Poste de travail | Sous Windows, utiliser WSL2 (Ansible ne tourne pas nativement sur Windows) |
| Docker | Optionnel sur le poste | Les images sont construites par le CI ; Docker local sert aux essais rapides |
| `bastion`, `edge` | EC2 du lab | Créés à la main en M1, recréés par Terraform en M2 |
| Cluster k3s, Redis, PostgreSQL | EC2 et conteneurs du lab | Créés par Terraform et Kubernetes (TF-006, TF-008, K8S-008) |

**A. Poste de travail (1 h)**
1. Installer Git, AWS CLI v2, Terraform, Ansible, kubectl et un client SSH.
2. Noter les versions (`terraform version`, `ansible --version`, `kubectl version --client`) dans `docs/versions.md`.

**B. Accès AWS (0,5 h)**
```bash
aws configure sso --profile lab        # connexion par le SSO de l'entreprise (ticket ID-003) ; aucune clé d'accès
aws sso login --profile lab
export AWS_PROFILE=lab
aws sts get-caller-identity
```
MFA obligatoire (portée par Entra ID), compte root jamais utilisé, aucune clé d'accès dans le dépôt (voir LAB-003 et ID-004).

**C. Réseau du lab (1 h, console ou CLI)**
- VPC `10.30.0.0/16`, un subnet public `10.30.0.0/24`, une Internet Gateway, une table de routage (le subnet privé et les autres éléments viendront avec Terraform au module M2).
- Deux groupes de sécurité :

| Groupe | Entrée | Sortie |
|---|---|---|
| `sg-lab-bastion` | TCP 22 depuis l'IP d'administration en `/32` | TCP 22 vers `sg-lab-edge`, TCP 443 |
| `sg-lab-edge` | TCP 22 depuis `sg-lab-bastion` ; TCP 80 et 443 depuis l'IP d'administration en `/32` | TCP 443 |

Le lab n'est jamais ouvert à tout Internet.

**D. Instances EC2 (1 h)**

| Instance | Type | Disque | Groupe de sécurité |
|---|---|---|---|
| `bastion` | t3.micro | 8 Go | `sg-lab-bastion` |
| `edge` | t3.small | 15 Go | `sg-lab-edge` |

Image : Ubuntu Server LTS officielle (utilisateur par défaut : `ubuntu`).
```bash
ssh-keygen -t ed25519 -f ~/.ssh/secureshop_lab -C lab-secureshop
aws ec2 import-key-pair --key-name secureshop-lab --public-key-material fileb://~/.ssh/secureshop_lab.pub

aws ec2 run-instances --image-id <AMI_UBUNTU_LTS> --instance-type t3.micro --key-name secureshop-lab \
  --subnet-id <SUBNET_PUBLIC> --security-group-ids <SG_BASTION> --associate-public-ip-address \
  --metadata-options HttpTokens=required \
  --block-device-mappings 'DeviceName=/dev/sda1,Ebs={VolumeSize=8,Encrypted=true}' \
  --tag-specifications 'ResourceType=instance,Tags=[{Key=Name,Value=bastion},{Key=owner,Value=<BINOME>},{Key=project,Value=secureshop},{Key=env,Value=lab}]'
```
Même commande pour `edge` (t3.small, 15 Go, `sg-lab-edge`, tag `Name=edge`). Les adresses IPv4 publiques sont facturées et changent à chaque arrêt/démarrage : relire l'adresse dans la console avant de se connecter.

Accès SSH par le bastion (`~/.ssh/config`) :
```
Host bastion
  HostName <IP_PUBLIQUE_DU_BASTION>
  User ubuntu
  IdentityFile ~/.ssh/secureshop_lab

Host edge
  HostName <IP_PRIVEE_DE_EDGE>
  User ubuntu
  IdentityFile ~/.ssh/secureshop_lab
  ProxyJump bastion
```
Valider : `ssh bastion hostname`, puis `ssh edge hostname`.

**E. Contrôle global (0,5 h)** : `scripts/check-lab.sh`
```bash
#!/usr/bin/env bash
FAIL=0
ok() { echo "OK     $1"; }
ko() { echo "ECHEC  $1"; FAIL=1; }

aws sts get-caller-identity --profile lab >/dev/null 2>&1 && ok "Accès AWS (profil lab)" || ko "Accès AWS (profil lab)"
for t in git terraform ansible kubectl; do
  command -v "$t" >/dev/null 2>&1 && ok "$t installé" || ko "$t installé"
done
ssh -o BatchMode=yes bastion true 2>/dev/null && ok "SSH bastion" || ko "SSH bastion"
ssh -o BatchMode=yes edge true 2>/dev/null && ok "SSH edge via bastion" || ko "SSH edge via bastion"
exit $FAIL
```

**Coûts et fin de séance**
- Estimer le coût avec le calculateur de prix AWS avant la séance.
- En fin de séance : arrêter les instances (`aws ec2 stop-instances --instance-ids <ID>`) ou détruire le lab (TF-008 une fois disponible).

**Pièges fréquents**

| Symptôme | Cause probable | Solution |
|---|---|---|
| `UnauthorizedOperation` ou `AccessDenied` | Mauvais profil ou droits IAM insuffisants | `aws sts get-caller-identity`, vérifier `AWS_PROFILE` |
| `Connection timed out` en SSH | IP d'administration changée ou groupe de sécurité incorrect | Mettre à jour la règle `/32` du bastion |
| `Permission denied (publickey)` | Mauvais utilisateur ou mauvaise clé | Utilisateur `ubuntu`, vérifier `IdentityFile` |
| `ssh edge` échoue mais `ssh bastion` marche | `ProxyJump` ou IP privée de `edge` incorrecte | Relire l'IP privée dans la console |
| `VcpuLimitExceeded` | Quota de vCPU d'un compte récent | Demander une hausse de quota ou réduire les types |
| Facture inattendue | Instances oubliées | Budgets (LAB-003), arrêt automatique (TF-008), détruire en fin de séance |
| `ansible` introuvable sous Windows | Nœud de contrôle non pris en charge nativement | Utiliser WSL2 |

### LAB-003 — Prendre en main les comptes AWS du binôme
- **Type :** Tâche · **Priorité :** P0 · **Points :** 3
- **Description :** Le formateur fournit, dans son AWS Organization (ticket ID-001), un compte `lab` et un compte `dev` par binôme. Le binôme prend ces comptes en main : accès par le SSO (profils `lab` et `dev`), jamais par le compte root, tags obligatoires (`owner`, `project`, `env`), budget avec alertes à 50 % et 80 %, région unique. Aucun utilisateur IAM local ni clé d'accès.
- **Critères d'acceptation :**
  - [ ] Les profils `lab` et `dev` pointent vers des comptes distincts (`aws sts get-caller-identity`).
  - [ ] AWS Budgets configuré avec alertes (50 % et 80 %) sur chaque compte.
  - [ ] Aucune clé d'accès longue durée stockée dans le dépôt ni créée dans les comptes.
  - [ ] Le compte root n'est pas utilisé.
- **Dépendances :** ID-001, ID-003, ID-004 (sans affectation de permission set, un profil SSO n'ouvre aucun compte)

### LAB-004 — Clôture : destruction, nettoyage et révocation des accès
- **Type :** Tâche · **Priorité :** P0 · **Points :** 2
- **Description :** À la fin du projet (J29–J30, avant la fin de l'essai Entra ID P2) : `terraform destroy` du lab, de `dev`, puis des dépôts ECR (`envs/registry`), nettoyage des comptes AWS (aws-nuke, en simulation d'abord) pour la session suivante, suppression des certificats de test, rotation ou suppression des secrets (token Cloudflare, jeton SCIM), désactivation des comptes de personnages et départ des invités dans Entra ID. C'est le décommissionnement d'un projet d'entreprise.
- **Critères d'acceptation :**
  - [ ] Aucune ressource facturable ne reste dans les comptes (Cost Explorer et recherche par tag).
  - [ ] Les secrets du projet sont révoqués et la liste est consignée.
  - [ ] Les accès des élèves aux comptes AWS sont retirés après la session (scénario de départ).
- **Dépendances :** DOC-003

---

## E1 — Identité et accès (M0)

> **Besoin métier :** constats 3 et 4 du scénario (anciens accès actifs, comptes partagés, preuves exigées par l'assureur) · **Sponsor :** le RSSI · Voir `scenario entreprise.md`.
> Azure ne sert qu'à l'identité (Microsoft Entra ID). Aucune charge applicative ne tourne sur Azure.
> **Licences :** le tenant Entra ID gratuit suffit pour les utilisateurs, les groupes, le SSO et les inscriptions d'application. En revanche, **l'affectation de groupes à une application d'entreprise** (donc à l'application AWS IAM Identity Center), l'accès conditionnel et PIM exigent Entra ID P1 ou P2. L'essai P2 (30 jours, non renouvelable) est donc activé **au début du module M0**, et les tickets ID-003 à ID-006 sont réalisés dans cette fenêtre. Pour la suite : quelques licences P1, ou la configuration de repli décrite au ticket ID-003.
> Dans la formation, les groupes sont déclinés par binôme (suffixe `-b01`, `-b02`…) pour que chaque squad n'administre que ses propres comptes AWS ; les personnages fictifs servent à valider le provisioning et les droits.

### ID-001 — Landing zone AWS : Organizations, comptes et garde-fous
- **Type :** Tâche · **Priorité :** P0 · **Points :** 3
- **Réalisé par :** le formateur, avant le J1 (prérequis ; points hors capacité des binômes). Les binômes en lisent le code et la documentation.
- **Description :** Dans l'AWS Organization du formateur (compte de gestion fourni) : unités d'organisation `Security`, `Lab` et `Dev` ; un compte `audit-logs` et un compte `platform` pour les outils partagés du formateur ; pour chaque binôme, un compte `lab` et un compte `dev`. Stratégies de contrôle des services (SCP) : régions non autorisées interdites, arrêt ou suppression de CloudTrail interdits, sortie de l'organisation interdite. Trail d'organisation vers un bucket privé et chiffré du compte `audit-logs`, conservé 12 mois. Politique de tags (`owner`, `project`, `env`) et budgets par compte (alertes à 50 % et 80 %). Compte root du compte de gestion protégé par MFA, sans clé d'accès, jamais utilisé. Aucune charge ne tourne dans le compte de gestion (les SCP ne s'y appliquent pas). **Quotas :** une organisation accepte 10 comptes par défaut (parfois moins pour une organisation récente) ; demander l'augmentation dans Service Quotas avant la formation (2 comptes par binôme, plus `audit-logs` et `platform`). Un compte créé doit exister 7 jours avant de pouvoir quitter l'organisation, et on ne peut fermer qu'environ 10 % des comptes membres par période de 30 jours : les comptes sont donc **réutilisés d'une session à l'autre** après nettoyage (par exemple avec aws-nuke, en mode simulation d'abord), et non fermés puis recréés.
- **Critères d'acceptation :**
  - [ ] Les OU et les comptes membres existent (Terraform `aws_organizations_*` ou procédure documentée).
  - [ ] Une tentative d'arrêt de CloudTrail ou d'utilisation d'une région interdite est refusée par une SCP (preuve conservée).
  - [ ] Le trail d'organisation écrit dans un bucket non public et chiffré du compte `audit-logs`.
  - [ ] Aucune clé d'accès pour le compte root ; MFA activée.
  - [ ] Le quota de comptes de l'organisation couvre tous les binômes (capture de Service Quotas) et la procédure de nettoyage entre deux sessions est documentée.

### ID-002 — Tenant Entra ID : utilisateurs et groupes en Terraform
- **Type :** Fonctionnalité · **Priorité :** P0 · **Points :** 5
- **Description :** Avec le provider Terraform `azuread` (authentification interactive par `az login`, aucun secret), créer dans le tenant les utilisateurs fictifs et les groupes du scénario : `grp-dsi`, `grp-rssi`, `grp-dpo`, `grp-platform`, `grp-dev`, `grp-sre`, `grp-secops`, `grp-support`, `grp-ext-audit`, `grp-ext-marketing`, ainsi que `grp-aws-dev-admin` (administration de `dev`, sans membre permanent), déclinés par binôme pour les groupes qui donnent accès à AWS. Groupes **plats** (pas d'imbrication : la synchronisation SCIM vers AWS ne lit pas les groupes imbriqués). Mots de passe initiaux produits par `random_password`, changement obligatoire à la première connexion ; l'état Terraform les contient, il est donc stocké dans un bucket S3 chiffré et privé (repris et expliqué au ticket TF-001). Les deux comptes d'urgence sont créés à la main par le formateur, hors dépôt. Code dans le dépôt partagé `secureshop-identity` (`entra/`). **Fonctionnement d'entreprise :** chaque binôme ne reçoit aucun rôle d'administration sur le tenant ; il propose ses utilisateurs et ses groupes (suffixe `-bNN`) par Pull Request, que le formateur, dans le rôle de l'équipe plateforme, relit et applique. Si le module bonus midPoint (E10) est suivi, midPoint prend en charge les utilisateurs et leurs appartenances aux groupes ; Terraform ne garde alors que la structure.
- **Critères d'acceptation :**
  - [ ] `terraform plan` ne propose aucun changement après `apply`.
  - [ ] Les appartenances aux groupes correspondent à la section 4 du scénario.
  - [ ] Aucun mot de passe ni secret dans le dépôt (gitleaks et Checkov verts).
  - [ ] Un script vérifie qu'aucun groupe n'est imbriqué dans un autre.
- **Dépendances :** ID-001

### ID-003 — Fédération SSO et provisioning SCIM vers AWS IAM Identity Center
- **Type :** Fonctionnalité · **Priorité :** P0 · **Points :** 5
- **Réalisé par :** le formateur, en démonstration le J1. Une organisation n'a qu'une instance IAM Identity Center et qu'une connexion SCIM : ce ticket ne peut pas être fait une fois par binôme. Les binômes reproduisent les vérifications et rédigent le runbook.
- **Description :** Activer IAM Identity Center (instance d'organisation) et choisir Entra ID comme source d'identité externe : application d'entreprise « AWS IAM Identity Center » (SAML) pour la connexion, puis provisioning automatique SCIM des utilisateurs et groupes. La configuration de l'application d'entreprise est faite dans le portail et documentée pas à pas dans `docs/identity/sso.md`. Une fois SCIM actif, les utilisateurs ne se créent ni ne se modifient plus dans IAM Identity Center : tout vient de l'annuaire. Le jeton SCIM expire : la procédure de rotation est consignée au runbook. Tester volontairement un groupe imbriqué pour constater qu'il n'est pas synchronisé. Le service de provisioning d'Entra ID fonctionne par cycles, en général toutes les 40 minutes : pour une démonstration, utiliser « Provision on demand » (un utilisateur, ou un groupe d'au plus cinq membres, en quelques secondes). **Licence :** affecter les groupes `grp-*` à l'application exige P1 ou P2 (essai actif). Repli sans licence, à valider dans le tenant avant la formation : affectation non obligatoire (« Assignment required » à Non) et périmètre de synchronisation « tous les utilisateurs et groupes » ; les droits restent alors portés par les affectations d'IAM Identity Center.
- **Critères d'acceptation :**
  - [ ] Un membre de `grp-dev-bNN` se connecte au portail d'accès AWS avec son compte Entra ID et son MFA.
  - [ ] Utilisateurs et groupes apparaissent dans IAM Identity Center sans création manuelle.
  - [ ] Le comportement avec un groupe imbriqué est documenté.
  - [ ] Le délai de synchronisation est mesuré (cycle normal et « Provision on demand ») et la stratégie après la fin de l'essai P2 est notée au runbook.
  - [ ] La date d'expiration du jeton SCIM et la procédure de rotation figurent au runbook ; le jeton n'est dans aucun fichier du dépôt.
- **Dépendances :** ID-001, ID-002

### ID-004 — Permission sets, affectations et accès sans clé permanente
- **Type :** Fonctionnalité · **Priorité :** P0 · **Points :** 5
- **Description :** Créer en Terraform (`aws_ssoadmin_permission_set`, `aws_ssoadmin_account_assignment`) les permission sets PlatformAdmin, Operator, Developer, SecurityAudit et BillingView avec des politiques minimales et une durée de session réfléchie, puis affecter les groupes aux comptes selon la matrice de la section 5 du scénario. Sur `dev`, PlatformAdmin est affecté au groupe `grp-aws-dev-admin-bNN`, sans membre permanent : tant que PIM n'est pas en place (ID-005, P1), le binôme demande l'élévation par Pull Request, le formateur ajoute le membre pour la séance, puis le retire. Configurer les profils `aws sso` du poste (`lab` et `dev`). Ouvrir les sessions sur les instances avec AWS Systems Manager Session Manager (profil d'instance dédié) en alternative aux clés SSH. Code dans le dépôt partagé `secureshop-identity` (`aws-sso/`). Les permission sets et les affectations vivent dans le compte de gestion, auquel les binômes n'ont pas accès : ils les proposent par Pull Request pour leurs propres comptes, et le formateur les applique. Les profils `aws sso` du poste et Session Manager sont configurés par le binôme.
- **Critères d'acceptation :**
  - [ ] La matrice groupe → permission set → compte est vérifiée par script (un `aws sts get-caller-identity` par rôle).
  - [ ] Un membre de `grp-dev` ne peut ni créer d'utilisateur IAM ni modifier un security group de `dev` (refus démontré).
  - [ ] Une élévation temporaire sur `dev` est accordée puis retirée, et le groupe `grp-aws-dev-admin-bNN` est vide hors séance.
  - [ ] Le rapport d'identifiants IAM (credential report) ne montre aucun utilisateur local ni clé d'accès longue durée.
  - [ ] Une session sur le bastion s'ouvre par Session Manager et l'événement apparaît dans CloudTrail.
- **Dépendances :** ID-003

### ID-005 — MFA, accès conditionnel et accès privilégié temporaire
- **Type :** Fonctionnalité · **Priorité :** P1 · **Points :** 5
- **Description :** À faire pendant l'essai Entra ID P2 (activé au début du module M0, voir l'en-tête de l'epic). Les politiques d'accès conditionnel sont communes au tenant : le formateur les applique, chaque binôme les teste et documente le résultat. Chaque binôme configure par Pull Request le PIM for Groups de son groupe `grp-aws-dev-admin-bNN`. Politiques d'accès conditionnel : MFA pour tous, authentification héritée bloquée, MFA renforcé ou blocage hors des pays autorisés pour les administrateurs, deux comptes d'urgence exclus avec alerte à chaque connexion. Accès privilégié : PIM ne gère pas directement les rôles AWS. On utilise **PIM for Groups**, qui remplace l'ajout manuel décrit dans ID-004 : l'appartenance au groupe `grp-aws-dev-admin-bNN`, affecté au permission set PlatformAdmin sur le compte `dev`, est éligible et non permanente ; l'activation demande une justification et dure au plus quelques heures. Comme la synchronisation SCIM vers AWS suit les cycles du provisioning, l'élévation n'est visible dans AWS qu'après un cycle (ou un « Provision on demand ») : ce délai est à mesurer et à expliquer. Sans l'essai P2, les paramètres de sécurité par défaut d'Entra ID fournissent le MFA et la démonstration se fait sur la configuration documentée. Les politiques sont exportées en JSON dans `docs/identity/` : elles ne sont pas supprimées automatiquement à l'expiration des licences, mais on ne peut plus les modifier sans licence.
- **Critères d'acceptation :**
  - [ ] Une connexion sans MFA est refusée (démonstration).
  - [ ] Un compte d'urgence est testé une fois et l'alerte est reçue.
  - [ ] Une activation PIM exige une justification, est limitée dans le temps et apparaît dans le journal d'audit.
  - [ ] Les politiques sont exportées dans le dépôt ; la date de fin de l'essai est notée avec la marche à suivre.
- **Dépendances :** ID-003

### ID-006 — Cycle de vie des identités et revues d'accès
- **Type :** Fonctionnalité · **Priorité :** P1 · **Points :** 3
- **Description :** Rejouer les scénarios d'arrivée, de mobilité et de départ de la section 6 du scénario. Créer des invités externes (`grp-ext-audit`, `grp-ext-marketing`) avec accès expirant, et lancer une revue d'accès sur les groupes sensibles, conduite par le « RSSI ». Produire un rapport de preuve (ce que montre un auditeur ou un assureur). Avec le module bonus midPoint (E10), arrivée, mobilité et départ sont pilotés par le fichier RH.
- **Critères d'acceptation :**
  - [ ] Après un départ : compte désactivé et sessions révoquées dans Entra ID, utilisateur absent d'IAM Identity Center après synchronisation ; le délai est mesuré.
  - [ ] Après une mobilité, aucun droit de l'ancien groupe ne subsiste.
  - [ ] Un invité externe a un accès limité à un compte, expirant au bout de 14 jours.
  - [ ] Une revue d'accès retire un membre injustifié ; le rapport est conservé dans `docs/identity/`.
- **Dépendances :** ID-004

### ID-007 — Kubernetes : connexion SSO (OIDC) et RBAC par groupes
- **Type :** Fonctionnalité · **Priorité :** P1 · **Points :** 3
- **Description :** Configurer le serveur d'API du cluster pour accepter les jetons OIDC du tenant Entra ID, avec les groupes dans les revendications, et connecter `kubectl` par un plugin OIDC (`kubelogin`). Créer des `RoleBinding` sur les groupes (par exemple `grp-sre` administre le namespace, `grp-dev` le lit). Points d'attention : les groupes arrivent sous forme d'identifiants d'objet (GUID), et le jeton ne les liste plus au-delà de 200 groupes ; limiter donc les groupes transmis à ceux de l'application.
- **Critères d'acceptation :**
  - [ ] `kubectl get pods` fonctionne après connexion SSO d'un membre de `grp-sre`, et est refusé pour un utilisateur hors groupe.
  - [ ] Aucun kubeconfig avec certificat client d'administrateur n'est distribué aux élèves.
  - [ ] `kubectl auth can-i` documente les droits de chaque groupe.
- **Dépendances :** ID-003, K8S-005

### ID-008 — Back-office : SSO Entra ID et rôles applicatifs
- **Type :** Fonctionnalité · **Priorité :** P1 · **Points :** 3
- **Description :** Inscrire l'application dans Entra ID avec trois rôles applicatifs (`support`, `catalog-manager`, `admin`), affectés aux groupes `grp-support`, `grp-ext-marketing` et `grp-platform`. L'API valide les jetons Entra ID (signature par les clés publiques du tenant, émetteur, audience, expiration) sur les endpoints d'administration. Les clients de la boutique gardent `/auth/login` et leur propre JWT.
- **Critères d'acceptation :**
  - [ ] Un jeton expiré, d'un mauvais émetteur ou d'une mauvaise audience est refusé (401), avec des tests pytest et des clés de test.
  - [ ] Un agent `support` lit une commande (200) mais ne peut pas modifier le catalogue (403).
  - [ ] Aucun secret client dans le dépôt (l'API ne fait que valider des jetons).
- **Dépendances :** ID-003, APP-002

---

## E2 — Linux et Git (M1)

> **Besoin métier :** Des serveurs administrés de façon traçable, sans compte partagé (constat 3) · **Sponsor :** le responsable exploitation.

### LNX-001 — Créer des utilisateurs et configurer sudo
- **Type :** Tâche · **Priorité :** P0 · **Points :** 2
- **Description :** Sur l'instance EC2 `edge` créée à la main en LAB-002 (elle sera détruite au module M2, puis recréée par Terraform et durcie par Ansible : c'est le but pédagogique), créer un compte d'administration non-root, un compte de service `deploy`, et configurer `sudo` avec le moindre privilège.
- **Critères d'acceptation :**
  - [ ] Connexion root en SSH impossible.
  - [ ] `deploy` ne peut exécuter que les commandes autorisées.
  - [ ] Les droits sont documentés dans le runbook.
- **Dépendances :** LAB-002

### LNX-002 — Durcir SSH
- **Type :** Tâche · **Priorité :** P0 · **Points :** 3
- **Description :** Authentification par clé uniquement, désactivation du mot de passe et de root, limitation des utilisateurs autorisés, délais d'inactivité.
- **Critères d'acceptation :**
  - [ ] `PasswordAuthentication no`, `PermitRootLogin no` vérifiés.
  - [ ] Une tentative par mot de passe est refusée (test sur le lab).
- **Dépendances :** LNX-001

### LNX-003 — Configurer le pare-feu et les services
- **Type :** Tâche · **Priorité :** P0 · **Points :** 3
- **Description :** Politique par défaut `deny`, ouverture des seuls ports nécessaires (22 depuis le bastion, 80/443), inventaire des services systemd actifs et désactivation de l'inutile.
- **Critères d'acceptation :**
  - [ ] `nmap` depuis le lab ne voit que les ports prévus.
  - [ ] Liste des services actifs documentée et justifiée.
- **Dépendances :** LNX-001

### LNX-004 — Journaux, sauvegarde et premier audit Lynis
- **Type :** Tâche · **Priorité :** P0 · **Points :** 5
- **Description :** Configurer `journald`/`rsyslog`, la rotation des logs, une sauvegarde planifiée (cron ou timer systemd) vers un bucket S3 privé du compte `lab` et lancer Lynis pour obtenir un score de référence.
- **Critères d'acceptation :**
  - [ ] Score Lynis initial consigné dans `docs/`.
  - [ ] Une sauvegarde est restaurée avec succès lors d'un test.
- **Dépendances :** LNX-002, LNX-003

---

## E3 — Terraform (M2)

> **Besoin métier :** Une plateforme reconstructible par le code, sans intervention manuelle · **Sponsor :** le responsable plateforme.

### TF-001 — Configurer le backend d'état distant
- **Type :** Tâche · **Priorité :** P0 · **Points :** 3
- **Description :** Bucket S3 versionné et chiffré pour le tfstate, avec verrouillage (`use_lockfile` ou table DynamoDB). Un état distinct par environnement (`lab`, `dev`) et un pour les dépôts ECR (`registry`).
- **Critères d'acceptation :**
  - [ ] `terraform init` utilise le backend distant.
  - [ ] Deux `apply` simultanés : le second est bloqué par le verrou.
  - [ ] Le bucket n'est pas public.
- **Dépendances :** LAB-003

### TF-002 — Module réseau (VPC)
- **Type :** Fonctionnalité · **Priorité :** P0 · **Points :** 5
- **Description :** Module paramétré par le CIDR (`10.20.0.0/16` pour `dev`, `10.30.0.0/16` pour le lab) : 2 subnets publics, 2 subnets privés « app », 2 subnets privés « data » sur deux zones de disponibilité, Internet Gateway, tables de routage. NAT : une seule NAT Gateway (ou une NAT instance) dans `dev`, aucune dans le lab (variable `enable_nat`). Point de terminaison de passerelle S3 (gratuit), qui sert aussi aux couches des images ECR et réduit le trafic facturé par la NAT.
- **Critères d'acceptation :**
  - [ ] Module réutilisable avec variables typées et outputs.
  - [ ] Les subnets « data » n'ont aucune route vers Internet.
  - [ ] `terraform validate` et `tflint` verts.
- **Dépendances :** TF-001

### TF-003 — Security groups en moindre privilège
- **Type :** Fonctionnalité · **Priorité :** P0 · **Points :** 3
- **Description :** SG `bastion` (SSH depuis l'IP d'administration), `edge` (sur `dev` : 443 depuis les plages IP Cloudflare, 80 fermé, la redirection HTTP vers HTTPS étant faite par Cloudflare ; sur le lab : 80 et 443 depuis l'IP d'administration, la redirection étant faite par Nginx ; SSH depuis `bastion` ; en sortie : port de l'ingress vers `k8s-nodes`, et 443 pour les mises à jour, Session Manager, SSM Parameter Store et CloudWatch Logs), `k8s-nodes` (port de l'ingress depuis `edge`, 6443 et 22 depuis `bastion`, trafic interne entre nœuds), `rds` (5432 depuis `k8s-nodes` uniquement). Les plages IP de Cloudflare viennent de la source de données Terraform du provider Cloudflare, et non d'une liste copiée à la main.
- **Critères d'acceptation :**
  - [ ] Aucune règle `0.0.0.0/0` sur le port 22.
  - [ ] Sur `dev`, le port 443 de `edge` n'est ouvert qu'aux plages IP Cloudflare et le port 80 est fermé ; sur le lab, 80 et 443 ne sont ouverts qu'à l'IP d'administration.
  - [ ] Checkov ne remonte aucune alerte critique sur les SG.
- **Dépendances :** TF-002

### TF-004 — Module compute (bastion et edge)
- **Type :** Fonctionnalité · **Priorité :** P0 · **Points :** 3
- **Description :** Deux instances EC2 (AMI Linux LTS), volumes chiffrés, IMDSv2 obligatoire avec une limite de sauts (`http_put_response_hop_limit`) à 1, profil IAM minimal (avec le droit d'ouvrir des sessions Session Manager), clé SSH publique fournie en variable.
- **Critères d'acceptation :**
  - [ ] Volumes chiffrés et IMDSv2 requis.
  - [ ] Aucune clé privée dans le code ou l'état.
- **Dépendances :** TF-003

### TF-005 — Module données (RDS PostgreSQL) et ECR
- **Type :** Fonctionnalité · **Priorité :** P0 · **Points :** 5
- **Description :** RDS PostgreSQL en subnet privé, chiffré, sauvegardes automatiques avec restauration à un instant donné (rétention d'au moins 7 jours), mot de passe principal géré par RDS dans Secrets Manager (`manage_master_user_password`). Dépôts ECR avec scan à l'envoi, tags immuables et politique de rétention. Les comptes `lab` et `dev` étant distincts, **les dépôts ECR vivent dans le compte `dev`** et une politique de dépôt autorise la lecture par le rôle des nœuds du compte `lab` : le CI publie une seule fois. Ils sont créés par un module `registry` et une racine Terraform séparée (`envs/registry`, avec son propre état), **conservée quand `dev` est détruit en fin de séance** : sinon le lab n'aurait plus d'images à télécharger. Le module RDS est désactivé dans le lab (variable `enable_rds`), où PostgreSQL tourne en conteneur.
- **Critères d'acceptation :**
  - [ ] `publicly_accessible = false`.
  - [ ] Mot de passe géré via Secrets Manager ou variable sensible, jamais en clair.
  - [ ] Scan ECR activé, tags immuables ; le cluster du lab tire une image du compte `dev` sans identifiant statique.
  - [ ] Après un `terraform destroy` de `envs/dev`, les dépôts ECR et leurs images sont toujours là.
  - [ ] Test de restauration chronométré (restauration à un instant donné vers une nouvelle instance) : il prouve l'objectif de 15 minutes de perte et de 2 heures de rétablissement du scénario.
- **Dépendances :** TF-002, TF-003

### TF-006 — Cluster Kubernetes (EKS ou k3s) et tests IaC
- **Type :** Fonctionnalité · **Priorité :** P0 · **Points :** 5
- **Description :** Provisionner le cluster (k3s sur EC2 par défaut, EKS en option), écrire des tests `terraform test` sur les modules (avec des providers simulés, sans rien créer sur AWS) et intégrer Checkov. Installation de k3s par cloud-init (`user_data`), avec une version épinglée (`INSTALL_K3S_VERSION`) et un fichier de configuration versionné. Pour k3s : un serveur et au moins un agent (t3.medium) dans `dev`, sinon le HPA n'a qu'un nœud pour placer ses pods ; chiffrement des Secrets au repos (`--secrets-encryption`) ; Traefik et metrics-server fournis par k3s ; accès à ECR par le fournisseur d'identifiants du kubelet (`ecr-credential-provider`, options `--image-credential-provider-config` et `--image-credential-provider-bin-dir`) avec le profil d'instance du nœud, sans identifiants stockés ; IMDSv2 avec limite de sauts à 1 pour que les pods ne puissent pas emprunter le rôle du nœud. L'API (6443) n'est joignable que par le bastion ou par une redirection de port Session Manager.
- **Critères d'acceptation :**
  - [ ] API du cluster joignable uniquement par le bastion ou Session Manager.
  - [ ] Un pod ne peut pas lire les identifiants du nœud depuis le service de métadonnées (test documenté).
  - [ ] Les images privées d'ECR se téléchargent sans `imagePullSecrets` ni identifiant stocké.
  - [ ] Au moins un test `terraform test` par module.
  - [ ] Checkov exécuté sans alerte critique.
- **Dépendances :** TF-002, TF-003, TF-004

### TF-007 — Module Cloudflare (DNS, TLS, WAF, cache)
- **Type :** Fonctionnalité · **Priorité :** P1 · **Points :** 5
- **Description :** Avec le provider Terraform Cloudflare : enregistrements DNS proxifiés vers l'edge, TLS en mode « Full (strict) », règles WAF (chemins internes `/metrics` et `/healthz` bloqués, méthodes inattendues, rate limiting sur `POST /auth/login`), règles de cache (fichiers statiques et `GET /products` mis en cache, bypass pour `/auth/*`, `/orders*` et `Authorization`). Certificat d'origine émis par Cloudflare Origin CA (exigé par le mode « Full (strict) »), stocké dans SSM Parameter Store (SecureString) et installé sur l'edge par Ansible ; Authenticated Origin Pulls activé sur la zone ; TLS 1.2 minimum. Sur le plan gratuit : seul le « Free Managed Ruleset » est disponible (pas le jeu de règles OWASP de Cloudflare), une seule règle de rate limiting (à réserver à `POST /auth/login`), et le score de bot n'est pas disponible (utiliser le Bot Fight Mode). Le token API a une portée minimale (zone concernée) et est fourni en variable sensible. Prérequis : un domaine géré dans Cloudflare ; sans domaine, le ticket s'arrête à `terraform validate` et à la revue de code.
- **Critères d'acceptation :**
  - [ ] Aucun token dans le dépôt.
  - [ ] `terraform validate` et `terraform plan` propres, Checkov sans alerte critique.
  - [ ] Les plages IP Cloudflare sont exposées en sortie du module pour alimenter `sg-edge`.
  - [ ] Les règles WAF et de cache sont décrites en code et documentées dans `docs/`.
- **Dépendances :** TF-001, TF-003, TF-004

### TF-008 — Environnement lab : isolation, arrêt automatique et destruction
- **Type :** Fonctionnalité · **Priorité :** P0 · **Points :** 5
- **Description :** Instancier les modules Terraform deux fois : `envs/lab` (VPC `10.30.0.0/16`) et `envs/dev` (VPC `10.20.0.0/16`), avec un état distinct par environnement. Le lab n'a ni peering ni route vers `dev`, n'utilise ni Cloudflare ni RDS (PostgreSQL et Redis en conteneurs) et place le cluster k3s dans un subnet public protégé par des groupes de sécurité restrictifs (pas de NAT Gateway, pour limiter le coût). Ajouter un arrêt automatique des instances le soir (EventBridge Scheduler) et une commande `make lab-destroy`.
- **Critères d'acceptation :**
  - [ ] `terraform apply` crée un lab complet ; `terraform destroy` le supprime sans reste (contrôle par le tag `env=lab`).
  - [ ] Aucun peering ni routage entre les VPC `lab` et `dev`.
  - [ ] Les instances du lab s'arrêtent automatiquement à l'heure fixée.
  - [ ] Les tags `owner`, `project` et `env` sont appliqués par défaut (`default_tags`).
  - [ ] Les instances créées à la main au module M1 sont supprimées (aucune ressource orpheline sans tag).
- **Dépendances :** TF-002, TF-004, TF-006

---

## E4 — Ansible et Nginx (M3)

> **Besoin métier :** Fermer l'accès aux attaques de type bourrage d'identifiants (constat 1) · **Sponsor :** le responsable exploitation.

### ANS-001 — Inventaire et playbook de base
- **Type :** Tâche · **Priorité :** P0 · **Points :** 2
- **Description :** Inventaire (lab et dev), `ansible.cfg`, connexion via le bastion (ProxyJump), playbook d'amorçage.
- **Critères d'acceptation :**
  - [ ] `ansible all -m ping` répond sur le lab.
  - [ ] Aucun mot de passe en clair (utilisation d'Ansible Vault si nécessaire).
- **Dépendances :** LAB-002, TF-008

### ANS-002 — Rôle `hardening`
- **Type :** Fonctionnalité · **Priorité :** P0 · **Points :** 5
- **Description :** Automatiser les mesures de LNX-001 et LNX-002 : utilisateurs, `sudo`, durcissement SSH. Le pare-feu, `sysctl`, les mises à jour et les services sont traités dans ANS-008 (ticket découpé, 8 points étant trop gros pour un seul ticket).
- **Critères d'acceptation :**
  - [ ] Idempotent : la 2ᵉ exécution affiche 0 changement.
  - [ ] Score Lynis supérieur au score de LNX-004.
  - [ ] `ansible-lint` sans erreur.
- **Dépendances :** ANS-001, LNX-004

### ANS-003 — Rôles `fail2ban` et `auditd`
- **Type :** Fonctionnalité · **Priorité :** P0 · **Points :** 5
- **Description :** Protection contre le brute force SSH et règles d'audit sur les fichiers sensibles et l'usage de `sudo`. Envoi des journaux (authentification, auditd, Nginx) vers CloudWatch Logs par l'agent CloudWatch, avec une rétention de 30 jours.
- **Critères d'acceptation :**
  - [ ] Après plusieurs échecs SSH sur le lab, l'IP est bannie.
  - [ ] Les modifications de `/etc/ssh/sshd_config` sont tracées par auditd.
- **Dépendances :** ANS-002

### ANS-004 — Rôle `nginx` (reverse proxy)
- **Type :** Fonctionnalité · **Priorité :** P0 · **Points :** 5
- **Description :** Installer Nginx, configurer le reverse proxy vers l'ingress (au module M3, l'application n'est pas encore déployée : on vise le Traefik fourni par k3s avec un service de test `whoami`), TLS (certificat auto-signé sur le lab, certificat Cloudflare Origin CA sur `dev`, lu dans SSM Parameter Store au déploiement), redirection HTTP→HTTPS sur le lab, rate limiting, `server_tokens off`.
- **Critères d'acceptation :**
  - [ ] Headers HSTS, `X-Content-Type-Options`, `X-Frame-Options`, CSP présents.
  - [ ] Seuls TLS 1.2 et 1.3 acceptés.
  - [ ] Le rate limiting renvoie 429 au-delà du seuil (test sur le lab).
- **Dépendances :** ANS-002, TF-006

### ANS-005 — Tests Molecule et testinfra
- **Type :** Tâche · **Priorité :** P0 · **Points :** 5
- **Description :** Scénario Molecule pour chaque rôle (converge, idempotence, verify avec testinfra), exécuté avec le driver Docker dans le CI (aucune VM locale).
- **Critères d'acceptation :**
  - [ ] `molecule test` vert pour les 4 rôles.
  - [ ] Les tests vérifient au moins ports, services, fichiers de configuration.
- **Dépendances :** ANS-002, ANS-008, ANS-003, ANS-004

### ANS-006 — Audit de conformité avant/après
- **Type :** Tâche · **Priorité :** P1 · **Points :** 1
- **Description :** Comparer les scores Lynis avant et après durcissement et analyser les recommandations restantes.
- **Critères d'acceptation :**
  - [ ] Tableau avant/après dans `docs/`.
  - [ ] Au moins 3 recommandations restantes expliquées (corrigées ou justifiées).
- **Dépendances :** ANS-002, ANS-008

### ANS-007 — Nginx : verrouillage sur Cloudflare et WAF sur le lab
- **Type :** Fonctionnalité · **Priorité :** P1 · **Points :** 5
- **Description :** Dans le rôle `nginx` : restaurer l'IP réelle du client (`set_real_ip_from` avec les plages Cloudflare, `real_ip_header CF-Connecting-IP`), exiger le certificat client de Cloudflare (Authenticated Origin Pulls, `ssl_verify_client on`). Pour le lab, qui n'a pas Cloudflare : une CA de test du binôme simule le certificat client de Cloudflare ; seuls les clients autorisés (tests du CI, équipe rouge selon les règles d'engagement) reçoivent un certificat client signé par cette CA. Toujours pour le lab : ModSecurity ou Coraza avec OWASP CRS en mode blocage, et un `proxy_cache` qui simule le CDN (bypass sur `/auth/*`, `/orders*` et `Authorization`). Clés privées de la CA hors du dépôt.
- **Critères d'acceptation :**
  - [ ] Une requête sans certificat client valide est refusée par l'edge (sur le lab, avec la CA de test).
  - [ ] L'IP réelle du visiteur apparaît dans les logs et alimente le rate limiting.
  - [ ] Une charge SQLi de test reçoit un 403 sur le lab.
  - [ ] Les réponses de `/orders` ne sont jamais mises en cache.
  - [ ] Scénarios Molecule étendus et verts.
- **Dépendances :** ANS-004

### ANS-008 — Rôle `hardening` : pare-feu, noyau, mises à jour et services
- **Type :** Fonctionnalité · **Priorité :** P0 · **Points :** 3
- **Description :** Compléter le rôle `hardening` avec les mesures de LNX-003 : pare-feu (nftables ou ufw, politique par défaut `deny`), paramètres noyau (`sysctl`), mises à jour de sécurité automatiques, désactivation des services inutiles.
- **Critères d'acceptation :**
  - [ ] Idempotent : la 2ᵉ exécution affiche 0 changement.
  - [ ] `nmap` depuis le lab ne voit que les ports prévus.
  - [ ] Score Lynis supérieur au score de LNX-004 (avec ANS-002).
- **Dépendances :** ANS-002

---

## E5 — Applications Python et Go (M4)

> **Besoin métier :** Tenir la charge du Black Friday et détecter les échecs de connexion (constats 1 et 2) · **Sponsor :** le responsable développement.

### APP-001 — API FastAPI : authentification
- **Type :** Fonctionnalité · **Priorité :** P0 · **Points :** 5
- **Description :** Endpoints `/auth/register`, `/auth/login` et `/auth/logout`, hachage argon2/bcrypt, JWT à durée courte (15 minutes au plus), validation Pydantic. Contre le bourrage d'identifiants (constat 1) : message d'erreur identique pour un e-mail inconnu et un mauvais mot de passe, ralentissement progressif par compte et par IP, événement `LoginFailed` émis. Révocation : une colonne `token_version` dans `users`, incluse dans le jeton et vérifiée à chaque requête ; la déconnexion ou un changement de mot de passe l'incrémente. La révocation ne dépend donc pas de Redis, qui peut évincer des clés ou être indisponible.
- **Critères d'acceptation :**
  - [ ] Mot de passe jamais stocké ni journalisé en clair.
  - [ ] Token expiré, falsifié ou révoqué (après `/auth/logout`) rejeté (401), y compris quand Redis est arrêté.
  - [ ] La réponse de connexion ne permet pas de savoir si un e-mail existe.
  - [ ] Tests pytest sur les cas nominal et d'erreur.

### APP-002 — API FastAPI : catalogue et commandes
- **Type :** Fonctionnalité · **Priorité :** P0 · **Points :** 5
- **Description :** Endpoints `/products` (liste, création), `/products/{id}` (modification) et `/orders`, modèles SQLAlchemy, contrôle d'accès (un utilisateur ne lit que ses commandes), requêtes paramétrées. Schéma de base géré par des migrations Alembic versionnées, et jeu de données de démonstration (catalogue fictif).
- **Critères d'acceptation :**
  - [ ] Accès à la commande d'un autre utilisateur refusé (403/404).
  - [ ] Aucune requête SQL construite par concaténation.
  - [ ] Couverture ≥ 70 %.
  - [ ] `alembic upgrade head` crée le schéma sur une base vide, et `downgrade` fonctionne.
- **Dépendances :** APP-001

### APP-003 — API : sondes de santé et métriques
- **Type :** Fonctionnalité · **Priorité :** P1 · **Points :** 2
- **Description :** `/healthz` (le processus répond), `/readyz` (l'application est initialisée et peut servir) et `/metrics` Prometheus. Une panne de la base ne doit pas rendre tous les pods « non prêts » d'un coup (le catalogue reste servi depuis le cache) : elle est signalée par une métrique et une alerte.
- **Critères d'acceptation :**
  - [ ] Le comportement de `/readyz` en cas de panne de la base est documenté et testé (pas de panne en cascade).
  - [ ] `/metrics` n'est pas exposé via l'ingress public.
- **Dépendances :** APP-002

### APP-004 — Service Go `collector`
- **Type :** Fonctionnalité · **Priorité :** P0 · **Points :** 5
- **Description :** Endpoints `/events`, `/metrics`, `/healthz`. Validation stricte du JSON, limite de taille de corps, arrêt propre (graceful shutdown).
- **Critères d'acceptation :**
  - [ ] Événement invalide rejeté (400), corps trop gros rejeté (413).
  - [ ] Compteurs Prometheus par type d'événement.
  - [ ] Tests `go test` sur les handlers.

### APP-005 — Émission d'événements par l'API
- **Type :** Fonctionnalité · **Priorité :** P1 · **Points :** 3
- **Description :** L'API envoie `LoginSucceeded`, `LoginFailed` et `OrderCreated` au collector, sans bloquer la requête si le collector est indisponible (timeout court).
- **Critères d'acceptation :**
  - [ ] Une panne du collector ne casse pas l'API.
  - [ ] Test d'intégration vérifiant l'incrémentation des compteurs.
- **Dépendances :** APP-001, APP-004

### APP-006 — Dockerfiles sécurisés
- **Type :** Tâche · **Priorité :** P0 · **Points :** 5
- **Description :** Images multi-stage, utilisateur non-root, versions de base épinglées, `.dockerignore`, image Go minimale.
- **Critères d'acceptation :**
  - [ ] Hadolint sans erreur.
  - [ ] Trivy : aucune CVE critique.
  - [ ] Conteneur lancé sans privilèges root.
- **Dépendances :** APP-002, APP-004

### APP-007 — Analyse statique et tests de charge
- **Type :** Tâche · **Priorité :** P1 · **Points :** 3
- **Description :** Exécuter Bandit, Semgrep et `govulncheck`, corriger les alertes, puis écrire un scénario k6 ou Locust (exécuté sur le lab, charge bornée conformément à la politique AWS).
- **Critères d'acceptation :**
  - [ ] Aucune alerte haute non traitée.
  - [ ] Rapport de charge de référence dans `docs/` (latence p95, taux d'erreur).
- **Dépendances :** APP-006

### APP-008 — Cache Redis dans l'API
- **Type :** Fonctionnalité · **Priorité :** P1 · **Points :** 5
- **Description :** Client Redis avec timeout court, cache-aside sur `GET /products`, invalidation à chaque création ou modification de produit, en-têtes `Cache-Control` (`public, max-age` sur le catalogue ; `private, no-store` sur `/auth/*` et `/orders*`). Option : compteurs de rate limiting applicatif sur la connexion ; leur perte (éviction, redémarrage) est acceptable car Nginx et Cloudflare limitent aussi. Aucune donnée de sécurité qui doit survivre (révocation de jetons) n'est stockée dans Redis. Métriques `cache_hits_total`, `cache_misses_total`, `cache_errors_total`.
- **Critères d'acceptation :**
  - [ ] Tests de réussite, d'absence, d'expiration et d'invalidation du cache (Redis en conteneur, en CI ou sur le lab).
  - [ ] L'API répond normalement quand Redis est arrêté (lecture en base).
  - [ ] Aucune commande ni donnée personnelle n'est stockée dans Redis.
  - [ ] Les métriques sont exposées sur `/metrics`.
- **Dépendances :** APP-002, APP-003

---

## E6 — Kubernetes (M5)

> **Besoin métier :** Absorber les pics de trafic et isoler les services (constat 2) · **Sponsor :** le responsable exploitation.

### K8S-001 — Namespace, Deployments et Services
- **Type :** Fonctionnalité · **Priorité :** P0 · **Points :** 5
- **Description :** Manifests (Kustomize ou Helm) pour `api-python` et `collector-go` : 2 replicas répartis sur les nœuds (`topologySpreadConstraints`), PodDisruptionBudget, requests/limits, sondes liveness/readiness, `securityContext` restrictif (non-root, `seccompProfile: RuntimeDefault`, capacités supprimées).
- Les migrations Alembic s'exécutent dans un `Job` Kubernetes avant le déploiement de l'API.
- **Critères d'acceptation :**
  - [ ] `kubectl rollout status` OK sur le cluster du lab.
  - [ ] Pods en non-root, `readOnlyRootFilesystem` quand possible.
  - [ ] `kubeconform` vert.
- **Dépendances :** APP-006, TF-008

### K8S-002 — Configuration et secrets
- **Type :** Fonctionnalité · **Priorité :** P0 · **Points :** 3
- **Description :** ConfigMaps pour la configuration, Secrets pour `DB_URL`, la clé JWT et le mot de passe Redis (jamais committés en clair). Source de vérité : SSM Parameter Store (SecureString) ; création des Secrets par le pipeline ou, en option, par External Secrets Operator. Secrets chiffrés au repos dans le cluster (`--secrets-encryption` de k3s, ou chiffrement KMS sur EKS). Montage en fichiers de préférence aux variables d'environnement.
- **Critères d'acceptation :**
  - [ ] Aucun secret en clair dans le dépôt.
  - [ ] Procédure de rotation documentée.
- **Dépendances :** K8S-001

### K8S-003 — Ingress avec Traefik
- **Type :** Fonctionnalité · **Priorité :** P0 · **Points :** 3
- **Description :** Installer Traefik (contrôleur Ingress ou Gateway API ; ingress-nginx n'est plus maintenu depuis mars 2026 et ne doit pas être utilisé), exposer l'API, ne pas exposer `/metrics`, TLS sur le lab.
- **Critères d'acceptation :**
  - [ ] L'API répond via l'ingress sur le lab.
  - [ ] `/metrics` renvoie 404/403 depuis l'extérieur.
- **Dépendances :** K8S-001

### K8S-004 — NetworkPolicies
- **Type :** Fonctionnalité · **Priorité :** P0 · **Points :** 5
- **Description :** Politique `default-deny` (entrée et sortie), puis autorisations explicites : Traefik → api, api → collector, api → Redis (6379), api → base (conteneur sur le lab ; sur `dev`, `ipBlock` des subnets « data » sur 5432), namespace de Prometheus → ports de métriques, DNS (53 UDP et TCP vers CoreDNS). Les NetworkPolicies ne filtrent pas par nom de domaine : pour la validation des jetons Entra ID (ID-008), autoriser la sortie 443 vers Internet en excluant les plages privées, ou précharger les clés publiques. k3s applique les NetworkPolicies nativement ; sur EKS, activer la prise en charge dans le CNI.
- **Critères d'acceptation :**
  - [ ] Un pod de test non autorisé ne joint pas l'API.
  - [ ] Tests de connectivité automatisés dans `tests/k8s/`.
- **Dépendances :** K8S-001, K8S-003

### K8S-005 — RBAC et Pod Security
- **Type :** Fonctionnalité · **Priorité :** P1 · **Points :** 5
- **Description :** `ServiceAccount` dédié par service sans token monté inutilement, rôles minimaux, Pod Security Admission `restricted` sur le namespace.
- **Critères d'acceptation :**
  - [ ] Un pod privilégié est refusé par l'admission.
  - [ ] `kubectl auth can-i` documente les droits de chaque `ServiceAccount`.
- **Dépendances :** K8S-001

### K8S-006 — Autoscaling et observabilité
- **Type :** Fonctionnalité · **Priorité :** P1 · **Points :** 5
- **Description :** HPA sur l'API (metrics-server), Prometheus, Alertmanager et Grafana (tableau de bord : requêtes, erreurs, `LoginFailed`, taux de réussite du cache). Règles d'alerte versionnées : pic de `LoginFailed`, taux d'erreur 5xx, base injoignable, mémoire Redis.
- **Critères d'acceptation :**
  - [ ] Le HPA monte à plus de 2 replicas lors du test de charge sur le lab.
  - [ ] Dashboard Grafana versionné dans le dépôt.
  - [ ] Une alerte « pic d'échecs de connexion » se déclenche pendant un test borné sur le lab.
- **Dépendances :** APP-003, APP-004, K8S-001

### K8S-007 — Audit du cluster et politiques d'admission
- **Type :** Tâche · **Priorité :** P1 · **Points :** 3
- **Description :** Exécuter kube-bench, analyser le rapport, écrire 2 politiques Kyverno (ou OPA) : interdire `latest` et exiger `runAsNonRoot`.
- **Critères d'acceptation :**
  - [ ] Rapport kube-bench commenté.
  - [ ] Les 2 politiques bloquent un manifeste non conforme.
- **Dépendances :** K8S-005

### K8S-008 — Redis en conteneur
- **Type :** Fonctionnalité · **Priorité :** P1 · **Points :** 3
- **Description :** Deployment Redis (image officielle épinglée, non-root, `maxmemory` avec `allkeys-lru`, sans persistance), Service ClusterIP, ACL avec utilisateur dédié à l'API et mot de passe en Secret, NetworkPolicy n'autorisant que `api-python` sur le port 6379, exporter Redis pour Prometheus.
- **Critères d'acceptation :**
  - [ ] Redis n'est pas joignable depuis un pod non autorisé.
  - [ ] `FLUSHALL` et `CONFIG` sont refusés pour l'utilisateur de l'API.
  - [ ] Aucun mot de passe en clair dans le dépôt.
  - [ ] Mémoire, évictions et taux de réussite visibles dans Grafana.
- **Dépendances :** K8S-002, K8S-004

---

## E7 — CI/CD et DevSecOps (M6)

> **Besoin métier :** Livrer vite et sans vulnérabilité critique, avec preuves (constat 4) · **Sponsors :** le responsable plateforme ; la DSI approuve les mises en production.

### CI-001 — Pipeline de qualité et de tests
- **Type :** Fonctionnalité · **Priorité :** P0 · **Points :** 5
- **Description :** Workflow GitHub Actions : lint (ruff, golangci-lint, ansible-lint, tflint), tests (pytest, go test, terraform test, molecule). Ses jobs s'ajoutent au contrôle `repo-checks` de LAB-001 dans les contrôles obligatoires de `main`.
- **Critères d'acceptation :**
  - [ ] Pipeline déclenché sur chaque PR.
  - [ ] Merge impossible si un job échoue.
- **Dépendances :** LAB-001

### CI-002 — Scans de sécurité bloquants
- **Type :** Fonctionnalité · **Priorité :** P0 · **Points :** 5
- **Description :** Intégrer gitleaks, Bandit, Semgrep, Checkov, Hadolint et Trivy (images) avec seuil de blocage sur sévérité critique.
- **Critères d'acceptation :**
  - [ ] Un secret factice fait échouer le pipeline.
  - [ ] Une image avec CVE critique est refusée.
  - [ ] Les rapports sont publiés comme artefacts.
- **Dépendances :** CI-001

### CI-003 — Build, publication et déploiement dans le lab
- **Type :** Fonctionnalité · **Priorité :** P0 · **Points :** 5
- **Description :** Build des images, scans, push vers ECR (tags par SHA), création d'un **lab éphémère propre au pipeline** par Terraform (`envs/lab` avec une clé d'état distincte `lab-ci/<identifiant du run>`, un préfixe de noms et le CIDR `10.31.0.0/16`), déploiement, smoke tests et ZAP baseline contre ce lab, puis destruction. Les tests du WAF (ANS-007) et du cache (APP-008, K8S-008) s'ajoutent au pipeline quand ces tickets P1 sont réalisés ; ils ne bloquent pas ce ticket P0. Le lab de travail des élèves (état `lab`) n'est jamais touché par le pipeline. Un seul pipeline à la fois par binôme (`concurrency` de GitHub Actions). Les runners hébergés par GitHub n'ont ni adresse fixe ni accès aux subnets privés : l'accès à l'API du cluster passe par une redirection de port Session Manager (rôle OIDC autorisé à `ssm:StartSession` sur l'instance concernée seulement). Les contrôles qui ne créent aucun serveur (lint, tests unitaires, Molecule avec conteneurs Docker, `terraform validate`) tournent dans le CI.
- **Critères d'acceptation :**
  - [ ] Les tests dynamiques ne ciblent que le lab créé par le pipeline, jamais `dev`.
  - [ ] Le lab éphémère est détruit à la fin du pipeline, même en cas d'échec ou d'annulation (étape `if: always()`), et un nettoyage planifié supprime les restes (tag `env=lab-ci`).
  - [ ] Le lab de travail des élèves est intact après un pipeline (état distinct).
  - [ ] Images taguées par SHA de commit (jamais `latest`).
  - [ ] Les tests respectent la politique d'AWS (pas de déni de service ni de saturation).
- **Dépendances :** CI-002, TF-005, TF-008, K8S-002, K8S-003, ANS-004

### CI-004 — Promotion vers AWS dev
- **Type :** Fonctionnalité · **Priorité :** P1 · **Points :** 3
- **Description :** `terraform plan` en PR, `apply` (AWS et Cloudflare) après validation manuelle, déploiement Kubernetes sur AWS dev, contrôle `rollout status`. Authentification par OIDC vers AWS (pas de clés statiques) : un rôle par compte, dont la politique de confiance limite la revendication `sub` au dépôt et à l'environnement GitHub (`repo:<org>/<dépôt>:environment:dev`), l'environnement `dev` exigeant une approbation. Déploiement sur le cluster par redirection de port Session Manager.
- **Critères d'acceptation :**
  - [ ] Aucune clé AWS stockée dans les secrets du dépôt.
  - [ ] Un workflow lancé depuis une autre branche ou un fork ne peut pas obtenir le rôle de `dev` (test de la condition `sub`).
  - [ ] `apply` conditionné à une approbation.
  - [ ] Le token API Cloudflare est stocké dans les secrets du CI, jamais dans le dépôt.
- **Dépendances :** CI-003, TF-005, TF-006, TF-007

---

## E8 — Red/Blue Team (M6)

> **Besoin métier :** Vérifier par un audit externe que les correctifs tiennent (constats 1 et 4) · **Sponsor :** le RSSI.

### SEC-001 — Modèle de menaces
- **Type :** Tâche · **Priorité :** P0 · **Points :** 3
- **Description :** Rédiger un modèle de menaces STRIDE simplifié (actifs, flux, menaces, contre-mesures) à partir des schémas d'architecture. Version initiale au sprint 1 (sécurité dès la conception), mise à jour au sprint 4 avec les constats de l'audit.
- **Critères d'acceptation :**
  - [ ] Au moins 8 menaces identifiées avec contre-mesure associée.
  - [ ] Une seconde version datée intègre les constats de SEC-002.
- **Dépendances :** LAB-001

### SEC-002 — Attaque du lab d'un autre binôme (Red Team)
- **Type :** Tâche · **Priorité :** P0 · **Points :** 8 (timeboxé : une journée, au sprint 4)
- **Description :** Sur l'environnement `lab` du binôme cible (jamais sur `dev`, sur le domaine protégé par Cloudflare ni sur une cible tierce) : reconnaissance (nmap), ZAP baseline, quelques tentatives de connexion SSH et de login pour vérifier fail2ban et le rate limiting (sans saturation), test d'autorisation sur `/orders`, recherche de secrets exposés. Le binôme cible ouvre temporairement ses groupes de sécurité à l'IP de l'équipe rouge et, s'il a réalisé ANS-007 (P1), lui remet un certificat client de sa CA de test (révoqué après la séance) ; les tests restent dans la limite de la politique AWS (pas de déni de service ni de saturation).
- **Critères d'acceptation :**
  - [ ] Périmètre et règles d'engagement signés avant de commencer.
  - [ ] Chaque constat : description, preuve, sévérité, recommandation.
- **Dépendances :** SEC-001, CI-003, K8S-004, ANS-003

### SEC-003 — Correction des failles (Blue Team) et rapport
- **Type :** Tâche · **Priorité :** P0 · **Points :** 4
- **Description :** Corriger les vulnérabilités remontées dans le dépôt, ajouter un test de non-régression pour chacune, et rédiger le rapport final.
- **Critères d'acceptation :**
  - [ ] Chaque faille corrigée a un test qui l'empêche de revenir.
  - [ ] Rapport final : constats, corrections, risques résiduels.
- **Dépendances :** SEC-002

### SEC-004 — Tests WAF, cache et origine sur le lab
- **Type :** Tâche · **Priorité :** P1 · **Points :** 3
- **Description :** Scripter (curl ou pytest) et exécuter sur le lab : charges SQLi et XSS bloquées par le WAF du lab, tentative de web cache deception (par exemple `/orders/ID/style.css`) non mise en cache, tentative de cache poisoning via `X-Forwarded-Host` sans effet, accès direct à l'edge sans certificat client de la CA de test refusé, Redis inaccessible hors `api-python`.
- **Critères d'acceptation :**
  - [ ] Chaque scénario est scripté, avec le résultat attendu documenté.
  - [ ] Aucune requête n'est envoyée vers `dev`, le domaine réel ni une cible tierce.
  - [ ] Les échecs donnent lieu à un correctif et à un test de non-régression.
- **Dépendances :** ANS-007, APP-008, K8S-008

---

## E9 — Documentation

> **Besoin métier :** Ne dépendre d'aucune personne seule ; fournir les preuves à l'assureur · **Sponsor :** la DSI.

### DOC-001 — README et runbooks
- **Type :** Tâche · **Priorité :** P0 · **Points :** 3
- **Description :** README du dépôt (démarrage rapide du lab et de dev), runbooks : durcissement d'un serveur, déploiement, restauration d'une sauvegarde, réponse à un incident.
- **Critères d'acceptation :**
  - [ ] Un tiers reproduit le lab en suivant uniquement le README.
- **Dépendances :** LAB-001

### DOC-002 — Architecture Decision Records
- **Type :** Tâche · **Priorité :** P1 · **Points :** 2
- **Description :** Rédiger au moins 4 ADR (EKS vs k3s, Kustomize vs Helm, Checkov vs tfsec, stratégie de secrets).
- **Critères d'acceptation :**
  - [ ] Chaque ADR contient contexte, options, décision, conséquences.
- **Dépendances :** LAB-001

### DOC-003 — Comité de pilotage : présentation finale
- **Type :** Tâche · **Priorité :** P0 · **Points :** 2
- **Description :** Préparer et présenter en 10 minutes au « DSI » et au « RSSI » (le formateur) : architecture livrée et ADR, preuves des indicateurs du scénario, rapport de l'audit subi et de l'audit réalisé, risques résiduels (dont les points uniques de défaillance) et plan d'amélioration avec les P1 non réalisés.
- **Critères d'acceptation :**
  - [ ] Chaque indicateur du scénario est appuyé par une preuve (rapport, capture, journal).
  - [ ] Le comité rend une décision : validé, validé avec réserves ou refusé.
- **Dépendances :** SEC-003, DOC-001

---

## E10 — Gouvernance des identités avec midPoint (M7, bonus)

> **Besoin métier :** constats 3 et 4 du scénario : des revues d'accès régulières et un cycle de vie piloté par les RH, sans dépendre d'une licence payante · **Sponsor :** le RSSI.
> **Module optionnel.** Format de 5 jours : le formateur réalise MID-001 à MID-004 en démonstration. Format de 3 semaines ou de 6 demi-journées : les binômes en avance réalisent MID-002 à MID-006.
> midPoint est une plateforme open source de gouvernance des identités (IGA). Il se place au-dessus d'Entra ID : le SSO et le SCIM vers AWS (ID-003) ne changent pas.
> **Instance partagée :** le formateur héberge une seule instance midPoint dans le compte `platform` (voir ID-001), et chaque binôme travaille dans sa propre unité d'organisation, avec des utilisateurs portant le suffixe du binôme (par exemple `claire.moreau.b03`). L'application Microsoft Graph de midPoint a des droits d'écriture sur le tenant : c'est le risque à discuter au ticket MID-006.
> **Partage des rôles avec Terraform :** si ce module est suivi, midPoint gère les utilisateurs et leurs appartenances aux groupes ; Terraform ne garde que la structure (groupes, applications, politiques).
> Tests : comme partout, uniquement dans le tenant et les comptes fictifs du projet.

### MID-001 — Déployer et sécuriser midPoint (démonstration du formateur)
- **Type :** Tâche · **Priorité :** P2 · **Points :** 3
- **Description :** Déployer midPoint avec Docker Compose et son dépôt PostgreSQL natif sur une instance EC2 dédiée du compte `platform` (version épinglée après vérification sur le site de l'éditeur, jamais `latest`). Aucune exposition publique : accès par Session Manager (redirection de port) ; groupe de sécurité sans entrée depuis Internet. Mot de passe administrateur initial changé, secrets fournis à l'exécution (jamais dans le dépôt), sauvegarde de la base PostgreSQL, volumes chiffrés. Code dans le dépôt partagé `secureshop-identity` (`midpoint/`).
- **Critères d'acceptation :**
  - [ ] L'interface d'administration n'est joignable que par Session Manager ; aucun port ouvert vers Internet.
  - [ ] Le mot de passe administrateur par défaut est changé, aucun secret dans le dépôt (gitleaks vert).
  - [ ] Une sauvegarde de la base est restaurée avec succès.
  - [ ] Trivy ne remonte aucune vulnérabilité critique sur les images utilisées.
- **Dépendances :** ID-001, ID-004

### MID-002 — Source de vérité RH : import du fichier CSV et modèle d'organisation
- **Type :** Fonctionnalité · **Priorité :** P2 · **Points :** 3
- **Description :** Importer dans midPoint le fichier RH fictif (colonnes : identifiant, prénom, nom, service, fonction, responsable, date d'arrivée, date de départ, statut ; aucune donnée personnelle réelle) avec le connecteur CSV fourni par midPoint. Créer l'organisation (un service par équipe du scénario) et les utilisateurs midPoint, avec le suffixe du binôme. Les fichiers de configuration (objets midPoint exportés) sont versionnés dans le dépôt partagé `secureshop-identity` (`midpoint/`).
- **Critères d'acceptation :**
  - [ ] Les utilisateurs du fichier apparaissent dans midPoint, rattachés au bon service.
  - [ ] Une réconciliation relancée ne crée aucun doublon.
  - [ ] Le fichier ne contient aucune donnée réelle ni aucun mot de passe.
- **Dépendances :** MID-001, ID-002

### MID-003 — Connecteur Entra ID (Microsoft Graph)
- **Type :** Fonctionnalité · **Priorité :** P2 · **Points :** 5
- **Description :** Inscrire dans Entra ID l'application utilisée par le connecteur Microsoft Graph de midPoint, avec le minimum de droits d'application nécessaires ; authentification par certificat plutôt que par secret partagé quand c'est possible. Configurer le connecteur, le schéma, le filtrage (midPoint ne gère que les comptes issus du fichier RH : les comptes d'urgence et les administrateurs du formateur restent hors périmètre) et la réconciliation. Documenter dans `docs/identity/midpoint.md` la décision de partage avec Terraform (ID-002).
- **Critères d'acceptation :**
  - [ ] Un utilisateur du fichier RH est créé dans Entra ID par midPoint, avec le bon suffixe.
  - [ ] Les comptes d'urgence et les comptes non issus du fichier RH ne sont ni modifiés ni supprimés (test de non-régression).
  - [ ] Le certificat ou le secret de l'application n'est dans aucun fichier du dépôt ; sa date d'expiration est notée au runbook.
  - [ ] Les droits de l'application sont justifiés un par un (principe du moindre privilège).
- **Dépendances :** MID-002

### MID-004 — Modèle de rôles et cycle de vie piloté par le fichier RH
- **Type :** Fonctionnalité · **Priorité :** P2 · **Points :** 5
- **Description :** Créer un rôle midPoint par groupe d'accès (`grp-dev`, `grp-sre`, `grp-secops`, etc.) et des règles d'attribution selon le service et la fonction. Rejouer les scénarios d'arrivée, de mobilité et de départ de la section 6 du scénario en modifiant uniquement le fichier RH. Utiliser la simulation de midPoint pour prévoir l'effet d'un changement de règle avant de l'appliquer.
- **Critères d'acceptation :**
  - [ ] Arrivée : une nouvelle ligne du fichier RH crée l'utilisateur dans Entra ID avec les bons groupes, puis il apparaît dans IAM Identity Center après synchronisation.
  - [ ] Mobilité : un changement de service dans le fichier retire les anciens groupes et ajoute les nouveaux, sans action manuelle.
  - [ ] Départ : une date de départ désactive le compte dans Entra ID ; le délai jusqu'à la disparition dans IAM Identity Center est mesuré.
  - [ ] Une simulation montre l'effet d'une règle modifiée avant son application (capture ou export).
- **Dépendances :** MID-003, ID-004

### MID-005 — Campagne de certification (revue d'accès) avec midPoint
- **Type :** Fonctionnalité · **Priorité :** P2 · **Points :** 3
- **Description :** Lancer une campagne de certification sur les groupes sensibles (`grp-platform`, `grp-secops`, accès d'audit externe). Le « RSSI » (joué par le formateur ou par un autre binôme) certifie ou retire chaque accès ; produire le rapport qui sert de preuve à l'assureur.
- **Critères d'acceptation :**
  - [ ] Une campagne couvre au moins deux groupes sensibles et tous leurs membres.
  - [ ] Un accès injustifié est retiré par la campagne et la suppression est propagée jusqu'à Entra ID.
  - [ ] Le rapport (décisions, dates, décideurs) est conservé dans `docs/identity/`.
- **Dépendances :** MID-004

### MID-006 — Sécuriser le compte de service d'identité et superviser midPoint
- **Type :** Tâche · **Priorité :** P2 · **Points :** 3
- **Description :** midPoint et son application Graph détiennent des droits d'écriture sur l'annuaire : ce sont des cibles de choix. Analyser le risque dans le modèle de menaces (STRIDE), puis mettre en place des mesures : rotation du certificat, alertes sur les connexions de l'application dans Entra ID, journalisation des actions de midPoint, accès à l'interface par SSO (OIDC Entra ID) avec MFA, séparation des rôles d'administration.
- **Critères d'acceptation :**
  - [ ] Au moins trois menaces propres à midPoint sont documentées avec contre-mesure (par exemple vol du certificat, abus de l'interface, modification de règles).
  - [ ] Les connexions de l'application dans Entra ID sont visibles dans les journaux, et une alerte est testée.
  - [ ] L'accès administrateur à midPoint passe par le SSO avec MFA.
- **Dépendances :** MID-003
