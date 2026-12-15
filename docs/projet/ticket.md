# SecureShop Platform — Backlog de tickets

> Backlog du projet fil rouge, organisé par epics (un epic = un module de la formation).
> Estimation en points : 1 (très simple) · 2 · 3 · 5 · 8 (le plus complexe).
> Priorité : **P0** indispensable · **P1** important · **P2** bonus.
> Version du 15/12/2026 : applique l'ADR-23 (infrastructure limitée aux offres gratuites d'AWS et d'Azure) et l'ADR-24 (haute disponibilité de l'entrée, du NAT et du cluster, images sur ECR).

## Contexte d'entreprise

Ces tickets sont les demandes de la direction de **SecureShop SAS** dans le cadre du **Projet Phoenix** (reconstruction de la plateforme sur AWS après un incident de sécurité). Le scénario complet (constats, personnages, modèle d'accès, calendrier, indicateurs) est décrit dans `scenario entreprise.md`. Chaque epic indique le besoin métier et le sponsor concerné.

**Contrainte de coût (ADR-23, `docs/adr/ADR-23-offre-gratuite.md`, et ADR-24, `docs/adr/ADR-24-haute-disponibilite.md`) :** le projet tient dans les offres gratuites. Côté AWS, **un seul compte sur l'offre gratuite « Free plan »** (crédits valables 6 mois, aucune facture possible) héberge `lab` et `dev`, isolés par VPC, par état Terraform et par le tag `env`. Côté Azure, le tenant Entra ID gratuit sert uniquement à l'identité, fédérée par SAML vers des rôles IAM. Sont exclus : AWS Organizations, IAM Identity Center, EKS, RDS par défaut, AWS WAF, CloudFront, les répartiteurs de charge de type Network et Gateway, les points de terminaison VPC d'interface et tout type d'instance non éligible. L'ADR-24 ajoute la haute disponibilité, qui consomme des crédits sans faire quitter l'offre gratuite : un ALB devant deux edges Nginx en Auto Scaling, une NAT Gateway par zone, trois serveurs k3s, et des images privées sur ECR. Un environnement démarré coûte environ 0,30 $ par heure ; l'ALB et les NAT Gateways coûtent tant qu'ils existent, même instances arrêtées : **`lab` et `dev` sont détruits par `terraform destroy` à la fin de chaque séance**. La variante de production (un compte par environnement, IAM Identity Center avec SCIM, RDS Multi-AZ, trois serveurs k3s sur trois zones ou EKS) est présentée au comité, sans être déployée.

## Règles communes

**Definition of Done (valable pour tous les tickets)**

- [ ] Le code ou la configuration est dans Git, via une Pull Request relue.
- [ ] Les tests associés passent dans le lab et en CI.
- [ ] Les scans de sécurité concernés ne remontent aucune alerte critique.
- [ ] Aucun secret dans le dépôt (gitleaks vert).
- [ ] Les accès humains passent par le SSO ; aucune clé d'accès longue durée n'est créée.
- [ ] La documentation (README, runbook ou ADR) est mise à jour.

**Règle de test :** tout test de charge, scan de vulnérabilités ou attaque s'exécute contre l'environnement **`lab`** (sandbox AWS isolée et jetable) ou contre le cluster éphémère du CI (k3d dans le runner GitHub Actions), jamais contre `dev`, ni contre le domaine protégé par Cloudflare, ni contre une cible tierce. Les tests respectent la politique d'AWS : pas de déni de service, pas de saturation de ports, de protocoles ou de requêtes (y compris sur la connexion), et une charge bornée.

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

Le projet se déroule sur **30 jours calendaires**, soit environ 22 jours ouvrés, découpés en **4 sprints d'une semaine** suivis d'une clôture. Cette fenêtre tient largement dans les 6 mois du compte AWS Free plan. L'essai Entra ID P2 (30 jours) est optionnel : s'il est utilisé, il couvre exactement le projet, donc **activer l'essai le J1**, pas avant.

### Hypothèses de charge

- Un binôme à temps plein : 22 jours × 7 h ≈ 150 heures-binôme.
- Étalonnage : LAB-002 vaut 5 points pour une demi-journée, soit environ **0,8 heure-binôme par point**. Un binôme absorbe donc environ **180 points en 30 jours**.
- Le backlog des binômes compte **160 points P0** et 62 points P1 (hors tickets du formateur et hors bonus). Avec environ 180 points de capacité, **tous les P0 sont engagés**, plus une vingtaine de points de P1. Les autres P1 deviennent des pistes d'amélioration présentées au comité.
- Ordre de réalisation des P1, du plus utile au moins utile : APP-003 → ANS-007 → APP-008 → K8S-008 → K8S-005 → CI-004 → ID-005 → ID-006 → K8S-006 → TF-007 → SEC-004 → ID-008 → ID-007 → APP-005 → K8S-007 → APP-007 → ANS-006 → DOC-002.
- À temps partiel (par exemple une demi-journée par jour), garder les P0 seulement et fournir un kit de démarrage (squelettes de modules Terraform, de rôles Ansible et de l'API).
- Le module bonus midPoint (E10) n'entre pas dans les 30 jours des binômes : le formateur le montre en démonstration.
- Crédits AWS : un environnement démarré coûte environ 0,30 $ par heure (ADR-24, section 6). Avec 30 séances de 8 heures sur `lab` et `dev` démarré pendant la moitié d'entre elles, et la destruction obligatoire des deux environnements après chaque séance, le projet consomme environ 115 $ : plus que les 100 $ de crédits initiaux. Les activités guidées de la console, qui donnent jusqu'à 100 $ de plus (200 $ au total, marge d'environ 85 $), sont donc un prérequis du J1. Un environnement oublié coûte environ 7 $ par jour.

### Prérequis du formateur (avant le J1)

Il n'y a ni AWS Organization, ni quota de comptes à demander : chaque binôme a un seul compte AWS Free plan.

| Quand | Action | Ticket |
|---|---|---|
| J-15 | Faire ouvrir un compte AWS sur l'offre gratuite « Free plan » par binôme (adresse e-mail dédiée, root protégé par MFA) ; vérifier que le plan affiché est « Free » et noter le solde des crédits | ID-001, LAB-003 |
| J-7 | Appliquer le socle de chaque compte : bucket d'état Terraform, piste CloudTrail, garde-fous, alerte de connexion root, budgets (mensuel de 150 $, quotidien de 8 $) ; vérifier le quota de vCPU à la demande (un environnement complet en demande 14, `lab` et `dev` ensemble 28) | ID-001 |
| J-7 | Créer le tenant Entra ID gratuit (abonnement Azure gratuit) et les deux comptes d'urgence ; inviter les élèves | ID-002 (partie formateur) |
| J-2 | Vérifier si un domaine est géré dans Cloudflare (sinon TF-007 s'arrête au provider simulé) et préparer le dépôt partagé `secureshop-identity` (Terraform d'identité, appliqué par le formateur) | TF-007, ID-002 |
| J1 | Activer l'essai Entra ID P2 s'il est utilisé, puis configurer en démonstration la fédération SAML « AWS Single-Account Access » et ses rôles applicatifs | ID-003 |
| J1 | Faire réaliser par chaque binôme les activités guidées de la console (jusqu'à 100 $ de crédits en plus, 200 $ au total) et noter le nouveau solde : sans elles, les crédits ne couvrent pas le projet (ADR-24) | LAB-003 |

### Sprints

Dans chaque binôme, une personne suit la piste **infrastructure** (Linux, Terraform, Ansible) et l'autre la piste **application** (Python, Go, Kubernetes) ; les deux se relaient pour les revues de code. Les tickets en *italique* sont des P1, à réaliser si la capacité le permet.

| Sprint | Jours | Objectif du sprint | Piste infrastructure | Piste application | Charge P0 | Démo de fin de sprint |
|---|---|---|---|---|---|---|
| 1 | J1 – J7 | Accès sécurisés et serveurs durcis à la main | LAB-001, SEC-001 (version initiale), ID-002, ID-004, LAB-003, LAB-002, LNX-001, LNX-002, LNX-003 | APP-001, APP-004 | 41 | Connexion SSO avec MFA vers les rôles IAM du compte (`lab` et `dev`) ; serveur durci à la main |
| 2 | J8 – J14 | Infrastructure en code | LNX-004, TF-001, TF-002, TF-003, TF-004, TF-005, TF-006, TF-008, *ID-005*, *ID-006* | APP-002, CI-001, *APP-003*, *APP-005* | 44 | Lab recréé par `terraform apply`, puis détruit en fin de séance ; score Lynis de référence ; scénario de départ rejoué |
| 3 | J15 – J21 | Configuration automatisée et application sur Kubernetes | ANS-001, ANS-002, ANS-008, ANS-003, ANS-004, ANS-005, *ANS-006*, *ANS-007* | APP-006, CI-002, K8S-001, K8S-002, K8S-003, *APP-008*, *K8S-005*, *ID-008* | 46 | Edge durci par Ansible et testé par Molecule ; application déployée dans le lab |
| 4 | J22 – J28 | Pipeline complet, audit externe et preuves | CI-003, SEC-002 (en équipe rouge chez un autre binôme), SEC-003, *TF-007*, *CI-004* | K8S-004, *K8S-008*, *K8S-006*, *K8S-007*, *ID-007*, *SEC-004*, *APP-007* | 22 | Déploiement par le pipeline ; rapport d'audit et correctifs |
| Clôture | J29 – J30 | Décision et décommissionnement | DOC-001, DOC-003, LAB-004 | *DOC-002* | 7 | Comité de pilotage sur `dev` reconstruit par `terraform apply` le jour même, puis destruction, export des preuves et révocation des accès |

La capacité d'un sprint est d'environ 44 points par binôme. Le sprint 4 est volontairement plus léger en P0 : il absorbe les retards et les P1 prioritaires, et l'audit (SEC-002) demande une journée entière.

### Chemin critique

La chaîne la plus longue en points part de **la piste infrastructure** puis passe par Kubernetes : ID-002 → ID-004 → LAB-003 → TF-001 → TF-002 → TF-003 → TF-004 → TF-006 → TF-008 → K8S-001 → K8S-003 → CI-003 → SEC-002 → SEC-003 → DOC-003 → LAB-004, soit 66 points hors tickets du formateur. La branche Ansible (TF-008 → ANS-001 → ANS-002 → ANS-003 → SEC-002) n'a qu'un point de moins. Un retard sur l'identité (sprint 1), sur Terraform (sprint 2), sur les manifestes Kubernetes ou sur le rôle `hardening` (sprint 3) décale toute la fin du projet. Si un binôme prend du retard :

1. Le formateur fournit le rôle `hardening` de référence, et le binôme écrit seulement les tests Molecule.
2. TF-007 (Cloudflare) s'arrête à `terraform validate`, à `terraform test` avec un provider simulé et à la revue de code.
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
- Les accès nécessaires (compte AWS Free plan avec des crédits restants, rôle IAM affecté dans Entra ID, secrets) existent.
- Le ticket n'utilise aucun service exclu par l'ADR-23 ou l'ADR-24 et seulement des types d'instance éligibles au Free plan.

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
- **Description :** Mettre en place l'environnement `lab`, la sandbox AWS isolée et jetable où s'exécutent tous les tests du projet (charge, scans, attaques, Red/Blue), et préparer le poste de travail. Le lab vit dans le compte AWS Free plan du binôme, à côté de `dev`, dans son propre VPC. Aucune VM ni cluster local : les deux serveurs (`bastion` et `edge`) sont des instances EC2, créées à la main au module M1 (console ou AWS CLI), puis recréées par Terraform au module M2. Le lab manuel du module M1 n'a **aucune NAT** (ni NAT Gateway, ni instance NAT) : seul le subnet public existe, et les deux instances y sortent par l'Internet Gateway avec leur IPv4 publique. Au module M2, Terraform applique l'architecture de l'ADR-24 : un ALB public devant deux edges Nginx en Auto Scaling, en subnets privés « app » sans IPv4 publique (TF-004), une NAT Gateway par zone (TF-002), et un bastion qui ne sert plus que de point d'entrée SSH de secours. Le cluster k3s (trois serveurs et un agent en t3.small) arrive au module M2 dans les subnets privés « app », sans IPv4 publique (TF-006). Seuls les types d'instance éligibles au Free plan sont utilisés : t3.micro et t3.small. Le détail des sous-tâches se trouve plus bas.
- **Critères d'acceptation :**
  - [ ] `aws sts get-caller-identity --profile lab` retourne un rôle fédéré (`assumed-role/<rôle>/<UPN>`), jamais le root ni un utilisateur IAM.
  - [ ] Le VPC `lab` (`10.30.0.0/16`) existe, sans peering ni route vers le VPC `dev`.
  - [ ] Les instances `bastion` (t3.micro) et `edge` (t3.small) tournent, avec volumes chiffrés, IMDSv2 obligatoire et tags `owner`, `project`, `env=lab` ; aucune instance d'un type non éligible.
  - [ ] Le contrôle source/destination reste actif sur les deux instances (`SourceDestCheck` à `true`) ; aucune NAT Gateway ni instance NAT n'est créée au module M1 (les NAT Gateways arrivent avec TF-002).
  - [ ] `ssh bastion` fonctionne ; `ssh edge` fonctionne uniquement à travers `bastion` (`ProxyJump`) et le port 22 de `edge` n'est ouvert qu'au groupe de sécurité du bastion.
  - [ ] Aucune règle `0.0.0.0/0` sur le port 22 ; le bastion n'accepte que l'IP d'administration.
  - [ ] Les outils du poste sont installés et `scripts/check-lab.sh` affiche « OK » pour chaque contrôle.
  - [ ] Les alertes budgétaires sont actives (LAB-003) et la procédure de fin de séance est documentée : arrêt des instances au module M1, `terraform destroy` obligatoire dès TF-008.
- **Dépendances :** LAB-001, LAB-003, ID-004

#### Détail de LAB-002

**Principe :** le poste de travail ne contient que des outils. Tout ce qui est serveur, réseau ou cluster vit sur AWS.

| Élément | Où | Remarque |
|---|---|---|
| Git, AWS CLI v2, Terraform, Ansible, kubectl, client SSH | Poste de travail | Sous Windows, utiliser WSL2 (Ansible ne tourne pas nativement sur Windows) |
| Docker | Optionnel sur le poste | Les images sont construites par le CI ; Docker local sert aux essais rapides |
| `bastion`, `edge` | EC2 du lab | Créés à la main en M1 ; en M2, Terraform crée un bastion d'administration seul, et deux edges en Auto Scaling derrière un ALB (ADR-24) |
| Cluster k3s, Redis, PostgreSQL | EC2 (subnets privés « app ») et conteneurs du lab | Créés par Terraform et Kubernetes (TF-005, TF-006, TF-008, K8S-008) |

**A. Poste de travail (1 h)**
1. Installer Git, AWS CLI v2, Terraform, Ansible, kubectl et un client SSH.
2. Noter les versions (`terraform version`, `ansible --version`, `kubectl version --client`) dans `docs/versions.md`.

**B. Accès AWS (0,5 h)**
La console s'ouvre depuis le portail My Apps d'Entra ID (application « AWS Single-Account Access », ticket ID-003). Sans IAM Identity Center, `aws configure sso` n'existe pas. Pour la CLI, l'outil de connexion SAML choisi et épinglé dans LAB-003 (de type saml2aws) échange l'assertion SAML contre des identifiants STS temporaires d'une heure au plus. À défaut, AWS CloudShell (gratuit) s'ouvre depuis la console fédérée. Le profil `lab` ouvre le rôle d'écriture sur `lab`, le profil `dev` un rôle de lecture sur `dev` (matrice d'ID-004).
```bash
# après connexion SAML (MFA) avec l'outil retenu, qui écrit les profils lab et dev
export AWS_PROFILE=lab
aws sts get-caller-identity      # attendu : arn:aws:sts::<compte>:assumed-role/<rôle>/<UPN>
```
MFA obligatoire (portée par Entra ID), compte root jamais utilisé, aucune clé d'accès dans le dépôt (voir LAB-003 et ID-004).

**C. Réseau du lab (1 h, console ou CLI)**
- VPC `10.30.0.0/16`, un subnet public `10.30.0.0/24`, une Internet Gateway, une table de routage (les subnets privés, les NAT Gateways, l'ALB et les autres éléments viendront avec Terraform au module M2, ADR-24). Aucune NAT au module M1 : ni NAT Gateway, ni instance NAT.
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
Même commande pour `edge` (t3.small, 15 Go, `sg-lab-edge`, tag `Name=edge`). Seuls t3.micro et t3.small sont autorisés : un autre type est refusé par les garde-fous du compte (ID-001). Le contrôle source/destination reste actif sur les deux instances : au module M2, la sortie Internet des subnets privés passe par une NAT Gateway par zone (TF-002), jamais par le bastion (ADR-24).

Les adresses IPv4 publiques consomment des crédits et changent à chaque arrêt/démarrage : relire l'adresse dans la console avant de se connecter. Au module M1, deux au plus (bastion et edge) ; au module M2, seuls le bastion, l'ALB et les NAT Gateways en ont. Aucune Elastic IP non attachée.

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
- Estimer le coût avec le calculateur de prix AWS avant la séance (environ 0,30 $ par heure pour un environnement complet créé par Terraform, ADR-24 ; bien moins pour les deux instances du module M1) et vérifier le solde des crédits sur la page « Free Tier » de la console.
- En fin de séance : au module M1, arrêter les instances (`aws ec2 stop-instances --instance-ids <ID>`) ; dès TF-008, détruire le lab par `terraform destroy`, obligatoirement, car l'ALB et les NAT Gateways coûtent même instances arrêtées.

**Pièges fréquents**

| Symptôme | Cause probable | Solution |
|---|---|---|
| `UnauthorizedOperation` ou `AccessDenied` | Mauvais profil ou droits IAM insuffisants | `aws sts get-caller-identity`, vérifier `AWS_PROFILE` |
| `Connection timed out` en SSH | IP d'administration changée ou groupe de sécurité incorrect | Mettre à jour la règle `/32` du bastion |
| `Permission denied (publickey)` | Mauvais utilisateur ou mauvaise clé | Utilisateur `ubuntu`, vérifier `IdentityFile` |
| `ssh edge` échoue mais `ssh bastion` marche | `ProxyJump` ou IP privée de `edge` incorrecte | Relire l'IP privée dans la console |
| `VcpuLimitExceeded` | Quota de vCPU d'un compte récent (un environnement complet en demande 14, `lab` et `dev` ensemble 28) | Demander une hausse de quota dans Service Quotas ; ne pas démarrer `lab` et `dev` en même temps |
| Lancement refusé (`AccessDenied` sur `ec2:RunInstances`) | Type d'instance non éligible au Free plan, ou mauvais tag `env` | t3.micro ou t3.small uniquement ; vérifier le tag `env=lab` |
| Crédits qui fondent | Environnement oublié (l'ALB et les NAT Gateways coûtent même instances arrêtées, environ 7 $ par jour) | `terraform destroy` en fin de séance (TF-008) ; budget quotidien de 8 $ (LAB-003) |
| `ansible` introuvable sous Windows | Nœud de contrôle non pris en charge nativement | Utiliser WSL2 |

### LAB-003 — Prendre en main le compte AWS (offre gratuite)
- **Type :** Tâche · **Priorité :** P0 · **Points :** 3
- **Description :** Chaque binôme dispose d'**un seul compte AWS sur l'offre gratuite « Free plan »**, ouvert avant le J1 et doté du socle d'ID-001. `lab` et `dev` y cohabitent, isolés par VPC, par état Terraform et par le tag `env`. Le binôme prend ce compte en main : accès par les rôles fédérés, jamais par le compte root. Sans IAM Identity Center, `aws configure sso` n'existe pas : le binôme **choisit et épingle** dans `docs/versions.md` un outil de connexion SAML en ligne de commande (de type saml2aws), qui crée les profils `lab` et `dev` avec des identifiants STS temporaires ; AWS CloudShell, ouvert depuis la console fédérée, sert de solution de secours. Les choix et les contrôles sont consignés dans le runbook `docs/runbooks/aws-account.md`. Autres règles : région unique `us-east-1` ; tags obligatoires (`owner`, `project`, `env`) ; aucun utilisateur IAM ni clé d'accès. Il suit les crédits : 100 $ à l'ouverture, jusqu'à 100 $ de plus en réalisant les activités guidées, valables 6 mois ; le compte se ferme quand les crédits sont épuisés ou au bout de 6 mois. Le projet consomme environ 115 $ (ADR-24, section 6) : **les activités guidées de la console sont réalisées dès le J1**. Il vérifie les budgets créés par ID-001 (mensuel de 150 $ avec alertes à 50 %, 80 % et 100 % ; quotidien de 8 $ avec alerte à 100 %, qui signale un environnement oublié dès le lendemain), active les alertes de l'offre gratuite et consulte la page « Free Tier » de la console à chaque séance. **Règle absolue :** ne jamais activer AWS Organizations ni AWS Control Tower, ne souscrire aucune offre AWS Marketplace, aucune réservation ni aucun Savings Plan, et ne jamais passer manuellement à l'offre payante : chacune de ces actions fait quitter l'offre gratuite et supprime les crédits.
- **Critères d'acceptation :**
  - [ ] Les profils `lab` et `dev` ouvrent des rôles fédérés du même compte (`aws sts get-caller-identity` : `assumed-role/<rôle>/<UPN>`), jamais le root ni un utilisateur IAM.
  - [ ] L'outil de connexion SAML est choisi, sa version est épinglée dans `docs/versions.md`, et ses identifiants expirent en une heure au plus ; le recours à CloudShell est documenté.
  - [ ] Le solde des crédits et la date de fin de l'offre gratuite sont notés dans `docs/runbooks/aws-account.md` (capture de la page « Free Tier »).
  - [ ] Les activités guidées de la console sont réalisées au J1 et le nouveau solde (jusqu'à 200 $) est noté au runbook.
  - [ ] AWS Budgets : budget mensuel de 150 $ avec alertes à 50 %, 80 % et 100 %, et budget quotidien de 8 $ avec alerte à 100 % ; alertes de l'offre gratuite activées.
  - [ ] Le plan du compte est toujours « Free » et AWS Organizations n'a jamais été activé (capture de la console).
  - [ ] Aucune clé d'accès longue durée stockée dans le dépôt ni créée dans le compte.
  - [ ] Le compte root n'est pas utilisé (aucune connexion root dans CloudTrail hors facturation et amorçage d'ID-001).
- **Dépendances :** ID-001, ID-003, ID-004 (sans rôle applicatif affecté dans Entra ID, la connexion SAML n'ouvre aucun rôle IAM)

### LAB-004 — Clôture : destruction, nettoyage et révocation des accès
- **Type :** Tâche · **Priorité :** P0 · **Points :** 2
- **Description :** À la fin du projet (J29–J30) : `terraform destroy` de `lab` et de `dev`, puis de l'état `registry` (dépôts ECR, gardés jusque-là entre les séances), recherche des ressources restantes par tag (`project=secureshop`), suppression des certificats de test, rotation ou suppression des secrets (token Cloudflare si un domaine existe, paramètres SSM Parameter Store, certificats clients de la CA de test). Le compte Free plan se ferme au bout de 6 mois ou à l'épuisement des crédits, et ses données disparaissent avec lui : **les preuves d'audit (journaux CloudTrail, rapports, captures) sont exportées hors du compte avant sa fermeture.** Côté Entra ID : retrait des affectations de l'application « AWS Single-Account Access » (rôles applicatifs), désactivation des comptes de personnages et départ des invités. Si l'essai P2 est actif, ces retraits se font avant sa fin. C'est le décommissionnement d'un projet d'entreprise.
- **Critères d'acceptation :**
  - [ ] Hors socle d'ID-001 (bucket d'état, piste CloudTrail et son bucket), aucune ressource ne reste dans le compte : ni dépôt ECR, ni ALB, ni NAT Gateway, ni Elastic IP (recherche par tag, page « Free Tier » sans consommation nouvelle).
  - [ ] Les journaux CloudTrail et les preuves du projet sont exportés hors du compte, avec une empreinte SHA-256 de l'archive notée au runbook.
  - [ ] Les secrets du projet sont révoqués et la liste est consignée.
  - [ ] Les affectations de l'application Entra ID sont retirées : un élève ne peut plus ouvrir de rôle AWS (scénario de départ rejoué).
- **Dépendances :** DOC-003

---

## E1 — Identité et accès (M0)

> **Besoin métier :** constats 3 et 4 du scénario (anciens accès actifs, comptes partagés, preuves exigées par l'assureur) · **Sponsor :** le RSSI · Voir `scenario entreprise.md`.
> Azure ne sert qu'à l'identité (Microsoft Entra ID). Aucune charge applicative ne tourne sur Azure.
> **Licences :** le tenant Entra ID gratuit suffit pour les utilisateurs, les groupes, l'application SAML « AWS Single-Account Access », ses rôles applicatifs et le MFA (*security defaults*). En revanche, **l'affectation de groupes à une application d'entreprise**, l'accès conditionnel, PIM et les revues d'accès exigent Entra ID P1 ou P2. Sans licence, les rôles applicatifs s'affectent aux utilisateurs, un par un ; le groupe reste la référence de la matrice des droits. L'essai P2 (30 jours, non renouvelable) est **optionnel** : s'il est utilisé, il est activé au début du module M0 et les tickets ID-003 à ID-006 sont réalisés dans cette fenêtre. Sinon, la configuration de repli décrite au ticket ID-003 s'applique.
> Dans la formation, chaque binôme a son propre compte AWS Free plan, et les groupes qui donnent accès à AWS sont déclinés par binôme (suffixe `-b01`, `-b02`…) ; les personnages fictifs servent à valider les affectations et les droits.

### ID-001 — Socle du compte AWS : offre gratuite, état Terraform, CloudTrail et garde-fous
- **Type :** Tâche · **Priorité :** P0 · **Points :** 3
- **Réalisé par :** le formateur, avant le J1 (prérequis ; points hors capacité des binômes). Les binômes en lisent le code et la documentation.
- **Description :** Sur le compte AWS Free plan (un seul compte, région `us-east-1`, qui héberge aussi les services globaux), poser le socle commun. Il n'y a ni AWS Organization, ni compte de gestion, ni compte `audit-logs` ou `platform`, ni SCP : **ne jamais activer AWS Organizations**, ni aucun autre déclencheur de l'offre payante listé dans l'ADR-23 (section 1), qui ferait quitter l'offre gratuite sans retour possible. **Qui applique quoi :** pour la solution de référence, le formateur applique `aws-iam/`. Pour une promotion, chaque binôme ouvre son propre compte Free plan et y applique le même code `aws-iam/`, par Pull Request relue par le formateur.
  - **Bucket d'état Terraform :** un bucket S3 chiffré, versionné, accès public bloqué, accès en TLS uniquement. Il reçoit les états `lab`, `dev` et `registry` (TF-001, CI-003) et ceux du dépôt `secureshop-identity` (`identity/entra`, `identity/aws-iam`). Verrouillage natif `use_lockfile`, sans table DynamoDB.
  - **CloudTrail :** une seule piste des événements de gestion (la première copie est gratuite), vers un bucket S3 privé et chiffré, conservée 12 mois. Le compte ne vivant que 6 mois, les preuves sont exportées avant sa fermeture (LAB-004).
  - **Garde-fous à la place des SCP :** une politique `secureshop-guardrails`, attachée comme *permission boundary* et en refus explicite à chaque rôle fédéré (ID-004) et aux deux rôles OIDC du CI (`ci-publish` de CI-003, rôle de déploiement de CI-004). Elle refuse toute région autre que `us-east-1` (sauf les services globaux) ; l'arrêt, la suppression ou la modification de CloudTrail ; la création d'utilisateurs IAM et de clés d'accès ; toute action `organizations:*` et `controltower:*`, l'acceptation d'un accord dans AWS Artifact (`artifact:AcceptAgreement`, HIPAA ou SEC) et l'abonnement à AWS Marketplace ; les réservations, les Savings Plans et les instances d'un type non éligible (condition `ec2:InstanceType`) ; la création de cluster EKS, de point de terminaison VPC d'interface et de répartiteur de charge de type Network ou Gateway. Depuis l'ADR-24, les NAT Gateways et les Application Load Balancers sont permis ; si IAM ne permet pas de filtrer `elasticloadbalancing:CreateLoadBalancer` par type, le refus des répartiteurs Network et Gateway passe par Checkov et la revue de code.
  - **Root = compte d'urgence :** MFA, aucune clé d'accès, utilisé seulement pour la facturation et en cas d'urgence. Une règle EventBridge envoie un e-mail (SNS) à chaque connexion root ; elle vit en `us-east-1`, la région du projet, où AWS publie ces connexions.
  - **Crédits (ADR-24, section 6) :** dans AWS Budgets, un budget mensuel de 150 $ avec alertes à 50 %, 80 % et 100 %, et un budget quotidien de 8 $ avec alerte à 100 %, qui signale un environnement oublié dès le lendemain ; alertes de l'offre gratuite activées.
  - **Amorçage :** faute d'utilisateur IAM, la toute première application (bucket d'état, fournisseur SAML et rôle `PlatformAdmin` d'ID-003 et ID-004) se fait depuis AWS CloudShell, avec la session root, sans créer de clé d'accès. Cette connexion déclenche l'alerte root, ce qui la trace. Ensuite, tout passe par les rôles fédérés.
  - Code dans le dépôt partagé `secureshop-identity` (`aws-iam/`, état `identity/aws-iam`), qui porte aussi le fournisseur SAML, les rôles fédérés et les rôles OIDC du CI (ID-004) ; le numéro de compte vient d'un `*.tfvars` non versionné.
- **Critères d'acceptation :**
  - [ ] Le bucket d'état est chiffré, versionné, non public et refuse les accès sans TLS.
  - [ ] La piste CloudTrail écrit dans un bucket non public et chiffré, avec une règle de cycle de vie à 12 mois.
  - [ ] Les refus des garde-fous (arrêt de CloudTrail, autre région, création d'utilisateur IAM ou de clé d'accès, `organizations:*`, `controltower:*`, `artifact:AcceptAgreement`, type d'instance non éligible, cluster EKS, point de terminaison VPC d'interface) sont prouvés avec le simulateur de politiques IAM, puis rejoués avec un rôle fédéré (preuves conservées).
  - [ ] Une NAT Gateway et un Application Load Balancer ne sont plus refusés ; un répartiteur de type Network ou Gateway est refusé par la politique (simulateur) ou, si IAM ne peut pas filtrer par type, par une règle Checkov bloquante (preuve).
  - [ ] Aucune clé d'accès pour le compte root ; MFA activée ; une connexion root déclenche l'e-mail d'alerte (preuve).
  - [ ] Les budgets mensuel (150 $) et quotidien (8 $) et les alertes de l'offre gratuite sont actifs ; le plan du compte est toujours « Free ».

### ID-002 — Tenant Entra ID : utilisateurs et groupes en Terraform
- **Type :** Fonctionnalité · **Priorité :** P0 · **Points :** 5
- **Description :** Avec le provider Terraform `azuread` (authentification interactive par `az login`, aucun secret), créer dans le tenant les utilisateurs fictifs et les groupes du scénario : `grp-dsi`, `grp-rssi`, `grp-dpo`, `grp-platform`, `grp-dev`, `grp-sre`, `grp-secops`, `grp-support`, `grp-ext-audit`, `grp-ext-marketing`, ainsi que `grp-aws-dev-admin` (administration de `dev`, sans membre permanent), déclinés par binôme pour les groupes qui donnent accès à AWS. Groupes **plats** (pas d'imbrication : l'affectation d'un groupe à une application d'entreprise ne s'étend pas aux membres des groupes imbriqués). Mots de passe initiaux produits par `random_password`, changement obligatoire à la première connexion ; l'état Terraform les contient, il est donc stocké dans le bucket d'état chiffré et privé créé par ID-001 (clé `identity/entra`, principe repris au ticket TF-001). Les deux comptes d'urgence sont créés à la main par le formateur, hors dépôt. Code dans le dépôt partagé `secureshop-identity` (`entra/`). **Fonctionnement d'entreprise :** chaque binôme ne reçoit aucun rôle d'administration sur le tenant ; il propose ses utilisateurs et ses groupes (suffixe `-bNN`) par Pull Request, que le formateur, dans le rôle de l'équipe plateforme, relit et applique. Si le module bonus midPoint (E10) est suivi, midPoint prend en charge les utilisateurs et leurs appartenances aux groupes ; Terraform ne garde alors que la structure.
- **Critères d'acceptation :**
  - [ ] `terraform plan` ne propose aucun changement après `apply`.
  - [ ] Les appartenances aux groupes correspondent à la section 4 du scénario.
  - [ ] Aucun mot de passe ni secret dans le dépôt (gitleaks et Checkov verts).
  - [ ] Un script vérifie qu'aucun groupe n'est imbriqué dans un autre.
- **Dépendances :** ID-001

### ID-003 — Fédération SAML d'Entra ID vers les rôles IAM du compte
- **Type :** Fonctionnalité · **Priorité :** P0 · **Points :** 5
- **Réalisé par :** le formateur, en démonstration le J1. L'application d'entreprise et ses rôles applicatifs se configurent dans le tenant partagé, où les binômes n'ont aucun rôle d'administration. Pour une promotion, le formateur crée **une application SAML par compte de binôme** dans son tenant (code `entra/`) ; côté AWS, chaque binôme crée le fournisseur SAML de son compte avec `aws-iam/` (ID-004). Les binômes reproduisent les vérifications et rédigent le runbook.
- **Description :** Ajouter l'application de la galerie **« AWS Single-Account Access »** et fédérer le tenant au compte AWS par SAML : un fournisseur d'identité SAML IAM, créé à partir du fichier de métadonnées de l'application, et des rôles IAM que l'on endosse par `sts:AssumeRoleWithSAML` (rôles créés par ID-004). Tout cela est gratuit et ne demande pas AWS Organizations. Il n'y a ni IAM Identity Center, ni SCIM, ni permission set, et aucun utilisateur n'est créé côté AWS : l'attribut `RoleSessionName` reçoit l'UPN, ce qui garde la trace nominative dans CloudTrail ; l'attribut `SessionDuration` est réglé à une heure au plus. Les rôles AWS sont déclarés comme **rôles applicatifs** de l'application, **saisis à la main** sous la forme `arn:aws:iam::<compte>:role/<rôle>,arn:aws:iam::<compte>:saml-provider/<fournisseur>`. L'import automatique des rôles par provisioning est **interdit** : il exige une clé d'accès IAM. Le numéro de compte n'apparaît dans aucun fichier versionné : la documentation utilise `<compte>`. « Assignment required » est à Oui : un utilisateur sans affectation ne peut pas se connecter. La configuration est documentée pas à pas dans `docs/identity/sso.md`. **Licence :** affecter les rôles applicatifs aux groupes `grp-*` exige P1 ou P2 (essai actif). **Configuration de repli sans licence :** affectation des rôles applicatifs utilisateur par utilisateur, selon le groupe de la personne ; MFA par les *security defaults* ; élévation manuelle (ID-004).
- **Critères d'acceptation :**
  - [ ] Un membre de `grp-dev-bNN` se connecte depuis le portail My Apps avec son compte Entra ID et son MFA, et arrive dans la console AWS avec le rôle `Developer` ; CloudTrail montre son UPN comme nom de session.
  - [ ] Un utilisateur sans affectation est refusé par Entra ID avant d'atteindre AWS.
  - [ ] Les rôles applicatifs et le fournisseur SAML existent ; aucune clé d'accès IAM n'a été créée pour la fédération (rapport d'identifiants IAM).
  - [ ] Aucun numéro de compte ni identifiant de tenant dans le dépôt (gitleaks et recherche dans le code).
  - [ ] La configuration de repli sans licence et la stratégie après l'essai P2 (s'il est utilisé) sont notées au runbook ; la date d'expiration du certificat de signature SAML et sa procédure de renouvellement y figurent aussi.
- **Dépendances :** ID-001, ID-002

### ID-004 — Rôles IAM fédérés, garde-fous et accès sans clé permanente
- **Type :** Fonctionnalité · **Priorité :** P0 · **Points :** 5
- **Description :** Créer en Terraform (`aws_iam_role` avec une politique de confiance SAML limitée au fournisseur d'ID-003 et à l'audience `https://signin.aws.amazon.com/saml`) les rôles fédérés de la matrice de l'ADR-23, qui adapte la section 5 du scénario à un seul compte :

| Groupe Entra ID | Rôle IAM | Droits |
|---|---|---|
| `grp-platform` | `PlatformAdmin` | Administration de `lab` ; lecture de `dev` |
| `grp-aws-dev-admin` (aucun membre permanent) | `DevAdmin` | Administration de `dev`, session d'une heure au plus, par élévation |
| `grp-sre` | `Operator` | Exploitation de `lab` et `dev` (instances, Session Manager), aucun droit IAM |
| `grp-dev` | `Developer` | Écriture sur `lab`, lecture sur `dev` |
| `grp-secops`, `grp-rssi` | `SecurityAudit` | Lecture des journaux CloudTrail et de la configuration |
| `grp-dsi` | `BillingView` | Lecture de la facturation et des crédits |
| `grp-ext-audit` | `SecurityAudit` limité à `lab` | Invité, retiré après 14 jours |

  Dans la formation, ces groupes sont déclinés par binôme (suffixe `-bNN`). `lab` et `dev` partageant le compte, les droits sont cloisonnés par le tag `env` (conditions `aws:ResourceTag/env` et `aws:RequestTag/env`). Chaque rôle porte la *permission boundary* `secureshop-guardrails` (ID-001) et des politiques minimales ; `DevAdmin` a `MaxSessionDuration = 3600`. **Élévation sur `dev` :** tant que PIM n'est pas en place (ID-005, P1), le binôme la demande par Pull Request ; le formateur affecte le rôle applicatif `DevAdmin` le temps d'une séance (au groupe pendant l'essai P2, sinon à l'utilisateur), puis le retire. La trace est dans les journaux d'audit d'Entra ID et dans CloudTrail. Créer aussi les **deux rôles OIDC du CI** (fournisseur OIDC de GitHub, même permission boundary, ADR-24) : `ci-publish`, utilisé uniquement par CI-003, qui n'a que `ecr:GetAuthorizationToken` et les actions d'envoi d'images sur les dépôts ECR `secureshop-api` et `secureshop-collector`, avec une confiance limitée au dépôt et à la branche `main` ; et le rôle de déploiement, utilisé uniquement par CI-004, avec une confiance limitée au dépôt et à l'environnement GitHub `dev`. Configurer les profils `lab` et `dev` de la CLI (outil SAML retenu par LAB-003). Ouvrir les sessions sur les instances avec AWS Systems Manager Session Manager (profil d'instance dédié) en alternative aux clés SSH. Code dans le dépôt partagé `secureshop-identity` (`aws-iam/`). **Qui applique :** pour la solution de référence, le formateur ; pour une promotion, chaque binôme applique `aws-iam/` dans son propre compte, par Pull Request relue par le formateur, dans le rôle de l'équipe plateforme. Les affectations des rôles applicatifs dans Entra ID restent faites par le formateur. Les profils de la CLI et Session Manager sont configurés par le binôme.
- **Critères d'acceptation :**
  - [ ] La matrice groupe → rôle IAM est vérifiée par script (un `aws sts get-caller-identity` par rôle, avec l'UPN comme nom de session).
  - [ ] Un membre de `grp-dev` agit sur une ressource taguée `env=lab`, mais ne peut ni créer d'utilisateur IAM ni modifier un security group tagué `env=dev` (refus démontré).
  - [ ] Une élévation `DevAdmin` est accordée puis retirée ; la session dure une heure au plus ; aucune affectation `DevAdmin` ne subsiste hors séance.
  - [ ] Chaque rôle fédéré, et chacun des deux rôles OIDC du CI, porte la permission boundary `secureshop-guardrails` (contrôle par script).
  - [ ] Le rôle `ci-publish` ne s'obtient que depuis la branche `main` du dépôt (test de la condition `sub`) et ne peut que pousser des images sur les deux dépôts ECR (simulateur de politiques IAM).
  - [ ] Le rapport d'identifiants IAM (credential report) ne montre aucun utilisateur IAM ni clé d'accès longue durée.
  - [ ] Une session sur le bastion s'ouvre par Session Manager et l'événement apparaît dans CloudTrail.
- **Dépendances :** ID-003

### ID-005 — MFA, accès conditionnel et accès privilégié temporaire
- **Type :** Fonctionnalité · **Priorité :** P1 · **Points :** 5
- **Description :** À faire pendant l'essai Entra ID P2 (optionnel, activé au début du module M0, voir l'en-tête de l'epic). Les politiques d'accès conditionnel sont communes au tenant : le formateur les applique, chaque binôme les teste et documente le résultat. Chaque binôme configure par Pull Request le PIM for Groups de son groupe `grp-aws-dev-admin-bNN`. Politiques d'accès conditionnel : MFA pour tous, authentification héritée bloquée, MFA renforcé ou blocage hors des pays autorisés pour les administrateurs, deux comptes d'urgence exclus avec alerte à chaque connexion. Accès privilégié : PIM ne gère pas directement les rôles AWS. On utilise **PIM for Groups**, qui remplace l'affectation manuelle décrite dans ID-004 : l'appartenance au groupe `grp-aws-dev-admin-bNN`, affecté au rôle applicatif `DevAdmin`, est éligible et non permanente ; l'activation demande une justification et dure au plus une heure. Sans SCIM, il n'y a pas de cycle de synchronisation : l'élévation est visible dès la connexion SAML suivante, et la session AWS ouverte dure au plus une heure après la fin de l'activation. Ce comportement est à mesurer et à expliquer. Sans l'essai P2, les paramètres de sécurité par défaut d'Entra ID fournissent le MFA et la démonstration se fait sur la configuration documentée. Les politiques sont exportées en JSON dans `docs/identity/` : elles ne sont pas supprimées automatiquement à l'expiration des licences, mais on ne peut plus les modifier sans licence.
- **Critères d'acceptation :**
  - [ ] Une connexion sans MFA est refusée (démonstration).
  - [ ] Un compte d'urgence est testé une fois et l'alerte est reçue.
  - [ ] Une activation PIM exige une justification, est limitée dans le temps et apparaît dans le journal d'audit.
  - [ ] Les politiques sont exportées dans le dépôt ; la date de fin de l'essai est notée avec la marche à suivre.
- **Dépendances :** ID-003

### ID-006 — Cycle de vie des identités et revues d'accès
- **Type :** Fonctionnalité · **Priorité :** P1 · **Points :** 3
- **Description :** Rejouer les scénarios d'arrivée, de mobilité et de départ de la section 6 du scénario. Aucun utilisateur n'existe côté AWS, donc il n'y a rien à synchroniser (pas de SCIM) : un départ consiste à désactiver l'utilisateur dans Entra ID, qui ne peut alors plus ouvrir de session SAML. Les sessions AWS déjà ouvertes durent au plus une heure ; pour une coupure immédiate, utiliser « Revoke active sessions » sur les rôles concernés (politique de refus sur `aws:TokenIssueTime`). Créer des invités externes (`grp-ext-audit`, `grp-ext-marketing`) avec un accès retiré au bout de 14 jours, et lancer une revue d'accès sur les groupes sensibles, conduite par le « RSSI » : revue d'accès Entra ID pendant l'essai P2 (optionnel), sinon revue manuelle sur l'export des affectations de l'application AWS. Produire un rapport de preuve (ce que montre un auditeur ou un assureur). Avec le module bonus midPoint (E10), arrivée, mobilité et départ sont pilotés par le fichier RH.
- **Critères d'acceptation :**
  - [ ] Après un départ : compte désactivé et sessions révoquées dans Entra ID, nouvelle connexion SAML refusée, session AWS en cours coupée par « Revoke active sessions » (refus démontré) ; le délai est mesuré.
  - [ ] Après une mobilité, l'ancien rôle IAM n'est plus proposé à la connexion et aucun droit de l'ancien groupe ne subsiste.
  - [ ] Un invité externe n'obtient que le rôle d'audit limité à `lab`, et son accès est retiré au bout de 14 jours.
  - [ ] Une revue d'accès retire un membre injustifié ; le rapport est conservé dans `docs/identity/`.
- **Dépendances :** ID-004

### ID-007 — Kubernetes : connexion SSO (OIDC) et RBAC par groupes
- **Type :** Fonctionnalité · **Priorité :** P1 · **Points :** 3
- **Description :** Configurer le serveur d'API des trois serveurs k3s (fichier de configuration de TF-006) pour accepter les jetons OIDC du tenant Entra ID, avec les groupes dans les revendications, et connecter `kubectl` par un plugin OIDC (`kubelogin`). Créer des `RoleBinding` sur les groupes (par exemple `grp-sre` administre le namespace, `grp-dev` le lit). Points d'attention : les groupes arrivent sous forme d'identifiants d'objet (GUID), et le jeton ne les liste plus au-delà de 200 groupes ; limiter donc les groupes transmis à ceux de l'application.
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
- **Description :** Sur l'instance EC2 `edge` créée à la main en LAB-002 (elle sera détruite au module M2, puis remplacée par les edges en Auto Scaling créés par Terraform et durcis par Ansible : c'est le but pédagogique), créer un compte d'administration non-root, un compte de service `deploy`, et configurer `sudo` avec le moindre privilège.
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
- **Description :** Configurer `journald`/`rsyslog`, la rotation des logs, une sauvegarde planifiée (cron ou timer systemd) vers un bucket S3 privé du lab (tag `env=lab`) et lancer Lynis pour obtenir un score de référence.
- **Critères d'acceptation :**
  - [ ] Score Lynis initial consigné dans `docs/`.
  - [ ] Une sauvegarde est restaurée avec succès lors d'un test.
- **Dépendances :** LNX-002, LNX-003

---

## E3 — Terraform (M2)

> **Besoin métier :** Une plateforme reconstructible par le code, sans intervention manuelle · **Sponsor :** le responsable plateforme.

### TF-001 — Configurer le backend d'état distant
- **Type :** Tâche · **Priorité :** P0 · **Points :** 3
- **Description :** Configurer le backend S3 de `envs/lab` et `envs/dev` dans le bucket d'état créé par ID-001 (versionné, chiffré, non public). Verrouillage natif par fichier de verrou dans le bucket (`use_lockfile = true`, Terraform 1.10 ou plus, imposé par `required_version`) : **aucune table DynamoDB**. Un état distinct par environnement : `lab` et `dev`. Le même backend sert à l'état `registry` (`envs/registry`, dépôts ECR, CI-003), qui n'est jamais détruit après les séances (ADR-24). Le nom du bucket vient d'un fichier de configuration partielle du backend non versionné, avec un exemple factice.
- **Critères d'acceptation :**
  - [ ] `terraform init` utilise le backend distant, avec `use_lockfile = true` et `encrypt = true`.
  - [ ] Deux `apply` simultanés : le second est bloqué par le verrou (fichier `.tflock` visible dans le bucket).
  - [ ] Le bucket n'est pas public, il est versionné et chiffré.
  - [ ] Aucune ressource ni configuration DynamoDB dans le code ; seuls les états `lab`, `dev` et `registry` sont déclarés dans ce dépôt.
- **Dépendances :** LAB-003

### TF-002 — Module réseau (VPC)
- **Type :** Fonctionnalité · **Priorité :** P0 · **Points :** 5
- **Description :** Module paramétré par le CIDR (`10.20.0.0/16` pour `dev`, `10.30.0.0/16` pour le lab), même topologie pour les deux : 2 subnets publics, 2 subnets privés « app », 2 subnets privés « data » sur deux zones de disponibilité, Internet Gateway, tables de routage. **Une NAT Gateway publique par zone** (ADR-24), dans chaque subnet public, chacune avec son adresse Elastic IP toujours attachée. Chaque subnet privé « app » a sa propre table de routage, avec `0.0.0.0/0` vers la NAT Gateway **de sa zone** : la perte d'une zone ne coupe pas la sortie de l'autre. Le bastion n'est plus une instance NAT. Les edges et les nœuds k3s sont répartis sur les deux zones ; le trafic entre zones est facturé (environ 0,01 $ par Go dans chaque sens) et reste limité. Point de terminaison de passerelle S3 (gratuit) ; aucun point de terminaison VPC d'interface (payant, refusé par les garde-fous).
- **Critères d'acceptation :**
  - [ ] Module réutilisable avec variables typées et outputs.
  - [ ] Les subnets « data » n'ont aucune route vers Internet ; chaque subnet « app » sort uniquement par la NAT Gateway de sa zone (`terraform test` avec provider simulé).
  - [ ] Deux ressources `aws_nat_gateway`, une par subnet public, chacune avec une Elastic IP attachée ; aucune route vers une interface du bastion ni aucun point de terminaison VPC d'interface dans le code (recherche dans le dépôt, consignée dans la Pull Request).
  - [ ] `terraform validate` et `tflint` verts.
- **Dépendances :** TF-001

### TF-003 — Security groups en moindre privilège
- **Type :** Fonctionnalité · **Priorité :** P0 · **Points :** 3
- **Description :** Groupes de sécurité de l'architecture de l'ADR-24 :
  - `alb` (`sg-alb`) : sur `dev` avec un domaine Cloudflare, 443 depuis les plages IP Cloudflare et 80 fermé, la redirection HTTP vers HTTPS étant faite par Cloudflare ; sur le lab, et sur `dev` sans domaine, 80 et 443 depuis l'IP d'administration, la redirection étant faite par l'écouteur 80 de l'ALB ; en sortie, 443 vers `edge` uniquement.
  - `bastion` : SSH depuis l'IP d'administration ; **aucune entrée depuis les subnets privés** (il n'est plus une instance NAT) ; en sortie, 22 vers `edge` et `k8s-nodes`, 6443 vers `k8s-nodes`, 80 et 443 vers Internet pour ses mises à jour et Session Manager.
  - `edge` : 443 depuis `sg-alb` uniquement (rechiffrement entre l'ALB et Nginx) ; SSH depuis `bastion` ; en sortie, port de l'ingress vers `k8s-nodes`, et 80 et 443 vers Internet par la NAT Gateway de sa zone pour les mises à jour, `ansible-pull` (dépôt GitHub), Session Manager, SSM Parameter Store et CloudWatch Logs.
  - `k8s-nodes` : port de l'ingress depuis `edge`, 6443 et 22 depuis `bastion`, et trafic interne entre nœuds limité aux ports de k3s : 6443 des nœuds vers les serveurs, etcd (2379 et 2380) **entre les serveurs seulement**, VXLAN de flannel (8472/UDP) et kubelet (10250) entre nœuds ; en sortie, 80 et 443 vers Internet par la NAT Gateway de leur zone (ECR, mises à jour) et S3 par le point de terminaison de passerelle (snapshots etcd, `pg_dump`).
  - `rds` : 5432 depuis `k8s-nodes` uniquement, créé seulement si `enable_rds = true`.

  Les plages IP de Cloudflare viennent de la source de données Terraform du provider Cloudflare, et non d'une liste copiée à la main.
- **Critères d'acceptation :**
  - [ ] Aucune règle `0.0.0.0/0` sur le port 22.
  - [ ] Sur `dev` avec un domaine, le port 443 de `sg-alb` n'est ouvert qu'aux plages IP Cloudflare et le port 80 est fermé ; sur le lab (et sur `dev` sans domaine), 80 et 443 de `sg-alb` ne sont ouverts qu'à l'IP d'administration.
  - [ ] Les edges n'acceptent HTTPS que depuis `sg-alb` ; aucun port des edges ni des nœuds n'est ouvert à Internet.
  - [ ] Le bastion n'accepte aucun trafic entrant depuis les subnets privés ; les ports etcd (2379 et 2380) ne sont ouverts qu'entre les serveurs k3s.
  - [ ] Checkov ne remonte aucune alerte critique sur les SG.
- **Dépendances :** TF-002

### TF-004 — Module compute (bastion, ALB et edges en Auto Scaling)
- **Type :** Fonctionnalité · **Priorité :** P0 · **Points :** 3
- **Description :** L'entrée de l'ADR-24 : un ALB public devant deux edges Nginx en Auto Scaling, et un bastion réduit à l'administration.
  - **Bastion :** un t3.micro en subnet public a, point d'entrée SSH de secours ; l'administration normale passe par Session Manager. Contrôle source/destination actif (valeur par défaut), aucune règle NAT : sa compromission ne donne plus la sortie Internet du cluster.
  - **ALB** public (`internet-facing`) dans les deux subnets publics : écouteur HTTPS 443 avec la politique TLS `ELBSecurityPolicy-TLS13-1-2-2021-06` ; dans le lab et dans `dev` sans domaine, écouteur HTTP 80 qui redirige vers 443. Suppression des en-têtes invalides (`drop_invalid_header_fields`), protection contre la désynchronisation en mode le plus strict, journaux d'accès dans un bucket S3 chiffré (cycle de vie de 7 jours), protection contre la suppression désactivée (l'environnement est détruit après chaque séance). **Certificat de l'écouteur** importé dans ACM (l'import est gratuit) : certificat Cloudflare Origin CA sur `dev` avec un domaine (TF-007), certificat signé par la CA de test du binôme dans le lab et dans `dev` sans domaine ; la clé privée vient de SSM Parameter Store, jamais du dépôt. **Verrouillage de l'origine (ADR-10) :** TLS mutuel de l'ALB en mode `verify`, avec un *trust store* qui contient le certificat d'Authenticated Origin Pulls de Cloudflare (`dev` avec un domaine) ou la CA de test (lab, et `dev` sans domaine). La CA de test est créée par le binôme dans ce ticket, sa clé privée hors du dépôt ; ANS-007 et SEC-004 la réutilisent. Le groupe cible parle aux edges en HTTPS 443 (rechiffrement ; l'ALB ne valide pas le certificat autosigné des edges), avec un contrôle de santé sur le `/healthz` local de Nginx.
  - **Edges :** un modèle de lancement (t3.small) et un groupe Auto Scaling réparti sur les deux subnets privés « app » (minimum 2, maximum 3, suivi d'une cible de 60 % de CPU), **sans IPv4 publique**. Contrôle de santé de type ELB, délai de grâce de 300 secondes, *instance refresh* à chaque nouvelle version du modèle de lancement. Le *user data* lance `ansible-pull` sur le dépôt, à un commit épinglé (variable du modèle de lancement), avec le playbook de l'edge (ANS-004) ; aucun secret n'est nécessaire sur l'edge.
  - **Pour toutes les instances :** AMI Linux LTS, volumes EBS gp3 chiffrés avec la clé gérée par AWS (aucune clé KMS gérée par le client), IMDSv2 obligatoire avec une limite de sauts (`http_put_response_hop_limit`) à 1, profil IAM minimal (avec le droit d'ouvrir des sessions Session Manager), clé SSH publique fournie en variable, tag `role` (`bastion`, `edge`) pour l'inventaire dynamique d'Ansible (ANS-001). La variable du type d'instance n'accepte que les types éligibles au Free plan (bloc `validation`). Seuls le bastion, l'ALB et les NAT Gateways ont une IPv4 publique ; aucune Elastic IP non attachée.
- **Critères d'acceptation :**
  - [ ] Volumes chiffrés et IMDSv2 requis, sur le bastion comme dans le modèle de lancement des edges.
  - [ ] Le bastion garde le contrôle source/destination actif et n'a aucune règle NAT ; les edges n'ont aucune IPv4 publique.
  - [ ] L'écouteur HTTPS utilise `ELBSecurityPolicy-TLS13-1-2-2021-06`, supprime les en-têtes invalides et écrit ses journaux d'accès dans un bucket chiffré.
  - [ ] Une requête sans certificat client valide est refusée par l'ALB, une requête avec un certificat de la CA de test est servie (test sur le lab).
  - [ ] La terminaison d'un edge garde la boutique joignable par l'ALB, et l'Auto Scaling recrée un edge configuré par `ansible-pull`, sans intervention manuelle (test sur le lab, délai mesuré).
  - [ ] Un type non éligible (par exemple t3.medium) est refusé par la validation de la variable (`terraform test` avec provider simulé).
  - [ ] Aucune clé privée dans le code ; la clé SSH n'est pas dans l'état. La clé du certificat importé dans ACM, lue dans SSM, est marquée sensible et n'apparaît que dans l'état chiffré et privé (ID-001).
- **Dépendances :** TF-003

### TF-005 — Module données : PostgreSQL en conteneur et module RDS optionnel
- **Type :** Fonctionnalité · **Priorité :** P0 · **Points :** 5
- **Description :** Dans `lab` comme dans `dev`, PostgreSQL tourne **en conteneur** (StatefulSet dans le cluster k3s, image officielle épinglée, non-root, Service ClusterIP uniquement). Ses données sont sur le volume EBS chiffré du nœud ; la réplique unique est **épinglée en zone a**, parce que son volume EBS est lié à une zone. PostgreSQL reste le dernier point unique de défaillance de la plateforme (ADR-24) ; variante de production : RDS Multi-AZ. Le mot de passe vient de SSM Parameter Store (SecureString) et arrive dans un Secret Kubernetes (K8S-002), jamais en clair. Comme `lab` et `dev` sont détruits après chaque séance, les données sont rechargées depuis le jeu de données de démonstration (APP-002). **Sauvegarde (RPO de 15 minutes) :** un timer systemd d'un serveur k3s de la zone a lance `pg_dump` toutes les 15 minutes et dépose la sauvegarde dans un bucket S3 chiffré, versionné, avec un cycle de vie de 7 jours, en utilisant le rôle de l'instance. Les pods n'ont aucun identifiant AWS (IMDSv2, limite de sauts à 1). La restauration se teste dans le lab. Le **module RDS** reste dans le code (`modules/data`) mais il est désactivé par défaut (`enable_rds = false`) : RDS consommerait les crédits à chaque séance. Il est validé uniquement par `terraform test` avec des providers simulés. Activé, il crée une instance en subnet « data », chiffrée, non publique, avec des sauvegardes automatiques et une restauration à un instant donné (rétention d'au moins 7 jours), qui remplace alors le `pg_dump` ; le mot de passe principal est géré par RDS (`manage_master_user_password`, donc Secrets Manager, réservé à cette variante). Les dépôts ECR ne relèvent pas de ce module : ils vivent dans l'état `registry` (CI-003, ADR-24).
- **Critères d'acceptation :**
  - [ ] PostgreSQL tourne en StatefulSet non-root dans le lab, épinglé en zone a ; aucun Service `NodePort` ni `LoadBalancer` ne l'expose.
  - [ ] Mot de passe lu dans SSM Parameter Store ou en variable sensible, jamais en clair dans le dépôt ni dans l'état.
  - [ ] Le `terraform plan` de `envs/lab` et de `envs/dev` ne contient aucune ressource RDS avec les valeurs par défaut.
  - [ ] `terraform test` (providers simulés) vérifie que le module RDS activé impose `publicly_accessible = false`, le chiffrement et une rétention d'au moins 7 jours.
  - [ ] Le timer `pg_dump` dépose une sauvegarde toutes les 15 minutes dans le bucket chiffré et versionné ; un pod ne peut pas lire les identifiants du nœud.
  - [ ] Test de restauration chronométré dans le lab (dernière sauvegarde vers une base vide) : il prouve l'objectif de 15 minutes de perte et de 2 heures de rétablissement du scénario.
- **Dépendances :** TF-002, TF-003

### TF-006 — Cluster k3s sur EC2 et tests IaC
- **Type :** Fonctionnalité · **Priorité :** P0 · **Points :** 5
- **Description :** Provisionner le cluster k3s sur EC2, écrire des tests `terraform test` sur les modules (avec des providers simulés, sans rien créer sur AWS) et intégrer Checkov. EKS n'est plus une option du projet : son control plane est facturé à l'heure. Installation de k3s par cloud-init (`user_data`), avec une version épinglée (`INSTALL_K3S_VERSION`) et un fichier de configuration versionné. Dans `lab` comme dans `dev` (ADR-24) : **trois serveurs k3s en etcd embarqué** (le premier avec `--cluster-init`), répartis en zone a, zone b et zone a, et **un agent** en zone b, tous en t3.small (8 Go de mémoire au total), dans les subnets privés « app », sans IPv4 publique, avec une sortie Internet par la NAT Gateway de leur zone. Le jeton du cluster est dans SSM Parameter Store (`SecureString`) ; les certificats de l'API portent l'IP privée de chaque serveur (`--tls-san`) ; l'agent connaît les trois serveurs, et le répartiteur intégré de k3s bascule tout seul, sans répartiteur de charge AWS. Chaque nœud porte le label `topology.kubernetes.io/zone` de sa zone, utilisé par les `topologySpreadConstraints` (K8S-001) et par l'épinglage de PostgreSQL (TF-005), ainsi que le tag `role` (`k3s-server`, `k3s-agent`) pour l'inventaire d'Ansible. **Snapshots etcd** vers un bucket S3 chiffré et versionné (`--etcd-s3`), toutes les 6 heures, conservés 7 jours. Chiffrement des Secrets au repos (`--secrets-encryption`) ; Traefik et metrics-server fournis par k3s. **Images privées sur ECR** (CI-003), référencées par digest : le kubelet s'authentifie avec le rôle de l'instance par le plugin `ecr-credential-provider`, dont la version est épinglée dans ce ticket, sans `imagePullSecrets` ni identifiant stocké. IMDSv2 avec limite de sauts à 1 pour que les pods ne puissent pas emprunter le rôle du nœud. L'API (6443) n'est **jamais exposée** : on la joint par le bastion ou par une redirection de port Session Manager vers un serveur. Risque résiduel, présenté au comité : la perte de la zone a fait perdre le quorum etcd (deux serveurs sur trois) ; le cluster continue de servir les pods déjà lancés, mais n'accepte plus de changement.
- **Critères d'acceptation :**
  - [ ] Les nœuds n'ont pas d'IPv4 publique et sortent sur Internet par la NAT Gateway de leur zone (test depuis un nœud de chaque zone).
  - [ ] API du cluster joignable uniquement par le bastion ou Session Manager.
  - [ ] Le cluster compte trois serveurs etcd sains et un agent ; l'arrêt d'un serveur garde l'API joignable et l'application servie (test sur le lab).
  - [ ] Un snapshot etcd apparaît dans le bucket S3 chiffré et versionné ; la procédure de restauration est au runbook.
  - [ ] Un pod ne peut pas lire les identifiants du nœud depuis le service de métadonnées (test documenté).
  - [ ] Les images se téléchargent depuis ECR avec le rôle de l'instance (`ecr-credential-provider`), sans `imagePullSecrets` ni identifiant stocké.
  - [ ] Les nœuds sont en t3.small ; un type non éligible est refusé par la validation des variables (`terraform test`).
  - [ ] Au moins un test `terraform test` par module.
  - [ ] Checkov exécuté sans alerte critique.
- **Dépendances :** TF-002, TF-003, TF-004

### TF-007 — Module Cloudflare (DNS, TLS, WAF, cache)
- **Type :** Fonctionnalité · **Priorité :** P1 · **Points :** 5
- **Description :** Avec le provider Terraform Cloudflare : enregistrements DNS proxifiés vers l'ALB (CNAME vers son nom DNS, ADR-24), TLS en mode « Full (strict) », règles WAF (chemins internes `/metrics` et `/healthz` bloqués, méthodes inattendues, rate limiting sur `POST /auth/login`), règles de cache (fichiers statiques et `GET /products` mis en cache, bypass pour `/auth/*`, `/orders*` et `Authorization`). Certificat d'origine émis par Cloudflare Origin CA (exigé par le mode « Full (strict) »), stocké dans SSM Parameter Store (SecureString) et importé dans ACM pour l'écouteur HTTPS de l'ALB (TF-004) ; Authenticated Origin Pulls activé sur la zone, et vérifié par le TLS mutuel de l'ALB, dont le *trust store* contient le certificat d'Authenticated Origin Pulls de Cloudflare ; TLS 1.2 minimum. Sur le plan gratuit : seul le « Free Managed Ruleset » est disponible (pas le jeu de règles OWASP de Cloudflare), une seule règle de rate limiting (à réserver à `POST /auth/login`), et le score de bot n'est pas disponible (utiliser le Bot Fight Mode). Le token API a une portée minimale (zone concernée) et est fourni en variable sensible. **Conditionnel au domaine :** le plan Cloudflare est gratuit, mais le domaine est payant. Sans domaine, le ticket s'arrête à `terraform validate` et à `terraform test` avec un provider simulé (`mock_provider "cloudflare"`), plus la revue de code ; `dev` n'a alors pas de Cloudflare, `sg-alb` reste limité à l'IP d'administration comme dans le lab, l'écouteur de l'ALB garde le certificat de la CA de test, et le verrouillage par Authenticated Origin Pulls est reporté. Le lab reproduit le WAF et le CDN dans tous les cas (ANS-007).
- **Critères d'acceptation :**
  - [ ] Aucun token dans le dépôt.
  - [ ] `terraform validate` et `terraform test` (provider simulé) verts, Checkov sans alerte critique ; avec un domaine, `terraform plan` propre.
  - [ ] Sans domaine, le module est désactivé par une variable et `envs/dev` se valide sans lui.
  - [ ] Les plages IP Cloudflare sont exposées en sortie du module pour alimenter `sg-alb`.
  - [ ] Avec un domaine : l'enregistrement proxifié pointe vers l'ALB, l'écouteur HTTPS porte le certificat Origin CA importé dans ACM, et le *trust store* de l'ALB contient le certificat d'Authenticated Origin Pulls (preuve par `terraform plan` et capture, sans test contre `dev`).
  - [ ] Les règles WAF et de cache sont décrites en code et documentées dans `docs/`.
- **Dépendances :** TF-001, TF-003, TF-004

### TF-008 — Environnement lab : isolation, destruction obligatoire et arrêt automatique
- **Type :** Fonctionnalité · **Priorité :** P0 · **Points :** 5
- **Description :** Instancier les modules Terraform deux fois, **dans le même compte AWS** : `envs/lab` (VPC `10.30.0.0/16`) et `envs/dev` (VPC `10.20.0.0/16`), avec la même topologie et un état distinct par environnement. L'isolation repose sur trois éléments : deux VPC sans peering ni route entre eux, deux états Terraform, et le tag `env` sur chaque ressource (les droits IAM sont cloisonnés par ce tag, ID-004). Elle est plus faible qu'avec deux comptes : ce risque résiduel est présenté au comité. Le lab n'utilise ni Cloudflare ni RDS (PostgreSQL et Redis en conteneurs) ; le cluster k3s est en subnets privés « app » et sort par la NAT Gateway de sa zone (ADR-24). **Destruction obligatoire :** l'ALB et les NAT Gateways ne s'arrêtent pas et coûtent tant qu'ils existent, même instances arrêtées (un environnement oublié coûte environ 7 $ par jour). `lab` et `dev` sont donc détruits par `terraform destroy` à la fin de chaque séance (commandes `make lab-destroy` et `make dev-destroy`), et reconstruits par `terraform apply` à la séance suivante. L'arrêt automatique du soir (EventBridge Scheduler pour les instances, action planifiée qui ramène le groupe Auto Scaling des edges à zéro, sans quoi il relancerait les edges arrêtés) reste un filet de sécurité qui ne suffit pas. Le budget quotidien de 8 $ (ID-001) signale un environnement oublié dès le lendemain. L'état `registry` (CI-003) n'est pas détruit après les séances.
- **Critères d'acceptation :**
  - [ ] `terraform apply` crée un lab complet ; `terraform destroy` le supprime sans reste, ALB, NAT Gateways et Elastic IP compris (contrôle par le tag `env=lab`).
  - [ ] Un `terraform destroy` de `lab` ne touche aucune ressource de `dev` ni de l'état `registry`, et inversement (états et tags distincts).
  - [ ] Aucun peering ni routage entre les VPC `lab` et `dev`.
  - [ ] La destruction en fin de séance est la règle du runbook ; l'arrêt automatique du soir arrête les instances du lab et ramène les edges à zéro à l'heure fixée.
  - [ ] Les tags `owner`, `project` et `env` sont appliqués par défaut (`default_tags`).
  - [ ] Les instances créées à la main au module M1 sont supprimées (aucune ressource orpheline sans tag).
- **Dépendances :** TF-002, TF-004, TF-006

---

## E4 — Ansible et Nginx (M3)

> **Besoin métier :** Fermer l'accès aux attaques de type bourrage d'identifiants (constat 1) · **Sponsor :** le responsable exploitation.

### ANS-001 — Inventaire et playbook de base
- **Type :** Tâche · **Priorité :** P0 · **Points :** 2
- **Description :** Inventaire dynamique `aws_ec2` (lab et dev), filtré par les tags `env` et `role`, sans liste d'adresses : les edges de l'Auto Scaling et les nœuds changent d'adresse à chaque reconstruction (ADR-24). `ansible.cfg`, connexion via le bastion (ProxyJump), playbook d'amorçage. `ansible-playbook` configure le bastion et les nœuds k3s ; les edges se configurent eux-mêmes par `ansible-pull` au démarrage (TF-004, ANS-004), et `ansible-playbook` ne sert sur eux qu'au diagnostic.
- **Critères d'acceptation :**
  - [ ] `ansible-inventory --graph` montre les groupes par `role` d'un seul `env`, sans adresse écrite en dur dans le dépôt.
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
- **Description :** Protection contre le brute force SSH et règles d'audit sur les fichiers sensibles et l'usage de `sudo`. Envoi des journaux (authentification, auditd, Nginx) vers CloudWatch Logs par l'agent CloudWatch, avec une rétention de 7 jours (offre gratuite de 5 Go, ADR-23).
- **Critères d'acceptation :**
  - [ ] Après plusieurs échecs SSH sur le lab, l'IP est bannie.
  - [ ] Les modifications de `/etc/ssh/sshd_config` sont tracées par auditd.
- **Dépendances :** ANS-002

### ANS-004 — Rôle `nginx` (reverse proxy)
- **Type :** Fonctionnalité · **Priorité :** P0 · **Points :** 5
- **Description :** Installer Nginx sur les edges, derrière l'ALB (ADR-24), et configurer le reverse proxy vers l'ingress (au module M3, l'application n'est pas encore déployée : on vise le Traefik fourni par k3s avec un service de test `whoami`). TLS entre l'ALB et Nginx (rechiffrement) : certificat autosigné généré au premier démarrage, que l'ALB ne valide pas ; le certificat public (Cloudflare Origin CA ou CA de test) est porté par l'écouteur de l'ALB (TF-004, TF-007), pas par Nginx. La redirection HTTP→HTTPS est faite par l'ALB (écouteur 80) sur le lab. IP réelle du client : `real_ip_header X-Forwarded-For` et `set_real_ip_from` limité au CIDR du VPC, pour que le rate limiting vise le client et non l'ALB. Rate limiting, `server_tokens off`, `/healthz` local pour le contrôle de santé de l'ALB. **Le playbook de l'edge doit pouvoir tourner par `ansible-pull`** (user data du modèle de lancement, commit épinglé) : il ne demande aucun secret, aucun Vault ni aucune connexion entrante.
- **Critères d'acceptation :**
  - [ ] Headers HSTS, `X-Content-Type-Options`, `X-Frame-Options`, CSP présents.
  - [ ] Seuls TLS 1.2 et 1.3 acceptés, sur Nginx comme sur l'écouteur de l'ALB.
  - [ ] Le rate limiting renvoie 429 au-delà du seuil et vise l'IP du client, pas celle de l'ALB (journal Nginx, test sur le lab).
  - [ ] `ansible-pull` configure un edge neuf sans secret ; `/healthz` répond 200 au contrôle de santé de l'ALB.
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

### ANS-007 — Verrouillage de l'origine sur l'ALB, IP réelle derrière Cloudflare et WAF sur le lab
- **Type :** Fonctionnalité · **Priorité :** P1 · **Points :** 5
- **Description :** Le verrouillage de l'origine (ADR-10) est porté par l'ALB depuis l'ADR-24, plus par Nginx : TLS mutuel en mode `verify` (TF-004), avec le certificat d'Authenticated Origin Pulls de Cloudflare dans le *trust store* sur `dev` quand un domaine existe (TF-007), et la CA de test du binôme dans le lab, qui n'a pas Cloudflare. Ce ticket règle et documente ce verrouillage, et gère les certificats clients de la CA de test : seuls les clients autorisés (tests sur le lab, équipe rouge selon les règles d'engagement) en reçoivent un, révocable. Dans le rôle `nginx`, sur `dev` avec un domaine : retrouver l'IP réelle du visiteur derrière Cloudflare et l'ALB (`real_ip_recursive on`, `set_real_ip_from` sur le CIDR du VPC et sur les plages Cloudflare). Pour le lab : ModSecurity ou Coraza avec OWASP CRS en mode blocage sur Nginx, et un `proxy_cache` qui simule le CDN (bypass sur `/auth/*`, `/orders*` et `Authorization`) ; chaque edge a son propre cache. Clés privées de la CA hors du dépôt.
- **Critères d'acceptation :**
  - [ ] Une requête sans certificat client valide est refusée par l'ALB (sur le lab, avec la CA de test) ; les edges n'ont aucune IPv4 publique et ne sont joignables que depuis `sg-alb`.
  - [ ] L'IP réelle du visiteur apparaît dans les logs et alimente le rate limiting.
  - [ ] Une charge SQLi de test reçoit un 403 sur le lab.
  - [ ] Les réponses de `/orders` ne sont jamais mises en cache.
  - [ ] Scénarios Molecule étendus et verts.
- **Dépendances :** ANS-004

### ANS-008 — Rôle `hardening` : pare-feu, noyau, mises à jour et services
- **Type :** Fonctionnalité · **Priorité :** P0 · **Points :** 3
- **Description :** Compléter le rôle `hardening` avec les mesures de LNX-003 : pare-feu (nftables ou ufw, politique par défaut `deny`), paramètres noyau (`sysctl`), mises à jour de sécurité automatiques, désactivation des services inutiles. Le bastion n'est plus une instance NAT (ADR-24) : `net.ipv4.ip_forward = 0`, aucune règle MASQUERADE ni aucun transfert ; il n'accepte que SSH depuis l'IP d'administration.
- **Critères d'acceptation :**
  - [ ] Idempotent : la 2ᵉ exécution affiche 0 changement.
  - [ ] Sur le bastion, `net.ipv4.ip_forward` vaut 0 et aucune règle de NAT n'existe (test Molecule) ; un nœud k3s sort sur Internet sans passer par le bastion (test sur le lab).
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
- **Description :** Manifests (Kustomize ou Helm) pour `api-python` et `collector-go` : 2 replicas répartis sur les deux zones puis sur les nœuds (`topologySpreadConstraints` sur `topology.kubernetes.io/zone` et `kubernetes.io/hostname`, ADR-24), PodDisruptionBudget, requests/limits, sondes liveness/readiness, `securityContext` restrictif (non-root, `seccompProfile: RuntimeDefault`, capacités supprimées). Images privées d'ECR, référencées par digest (CI-003), tirées par le kubelet avec le rôle du nœud (TF-006), sans `imagePullSecrets`. PostgreSQL (TF-005) reste une seule réplique épinglée en zone a.
- Les migrations Alembic s'exécutent dans un `Job` Kubernetes avant le déploiement de l'API.
- **Critères d'acceptation :**
  - [ ] `kubectl rollout status` OK sur le cluster du lab.
  - [ ] Les replicas de l'API et du collecteur tournent dans deux zones différentes (`kubectl get pods -o wide` et labels de zone des nœuds) ; un `kubectl drain` d'un nœud garde l'API servie (PodDisruptionBudget respecté).
  - [ ] Pods en non-root, `readOnlyRootFilesystem` quand possible.
  - [ ] `kubeconform` vert.
- **Dépendances :** APP-006, TF-008

### K8S-002 — Configuration et secrets
- **Type :** Fonctionnalité · **Priorité :** P0 · **Points :** 3
- **Description :** ConfigMaps pour la configuration, Secrets pour `DB_URL`, la clé JWT et le mot de passe Redis (jamais committés en clair). Source de vérité : SSM Parameter Store (SecureString) ; création des Secrets par le pipeline ou, en option, par External Secrets Operator. Secrets chiffrés au repos dans le cluster (`--secrets-encryption` de k3s). Montage en fichiers de préférence aux variables d'environnement.
- **Critères d'acceptation :**
  - [ ] Aucun secret en clair dans le dépôt.
  - [ ] Procédure de rotation documentée.
- **Dépendances :** K8S-001

### K8S-003 — Ingress avec Traefik
- **Type :** Fonctionnalité · **Priorité :** P0 · **Points :** 3
- **Description :** Installer Traefik (contrôleur Ingress ou Gateway API ; ingress-nginx n'est plus maintenu depuis mars 2026 et ne doit pas être utilisé), exposer l'API, ne pas exposer `/metrics`, TLS sur le lab. Traefik, fourni par k3s et réglé par `HelmChartConfig`, a deux répliques réparties sur les deux zones (ADR-24).
- **Critères d'acceptation :**
  - [ ] L'API répond via l'ingress sur le lab.
  - [ ] `/metrics` renvoie 404/403 depuis l'extérieur.
- **Dépendances :** K8S-001

### K8S-004 — NetworkPolicies
- **Type :** Fonctionnalité · **Priorité :** P0 · **Points :** 5
- **Description :** Politique `default-deny` (entrée et sortie), puis autorisations explicites : Traefik → api, api → collector, api → Redis (6379), api → base (conteneur PostgreSQL sur 5432, dans `lab` comme dans `dev` ; `ipBlock` des subnets « data » seulement si RDS est activé), namespace de Prometheus → ports de métriques, DNS (53 UDP et TCP vers CoreDNS). Les NetworkPolicies ne filtrent pas par nom de domaine : pour la validation des jetons Entra ID (ID-008), autoriser la sortie 443 vers Internet en excluant les plages privées, ou précharger les clés publiques. k3s applique les NetworkPolicies nativement, y compris dans le cluster k3d du CI (CI-003).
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
- **Description :** HPA sur l'API (metrics-server), Prometheus, Alertmanager et Grafana (tableau de bord : requêtes, erreurs, `LoginFailed`, taux de réussite du cache). Le cluster a 8 Go de mémoire sur quatre nœuds, dont une partie est prise par etcd et le control plane des trois serveurs (ADR-24) : Prometheus garde 24 heures de rétention et Grafana est optionnel dans le cluster si la mémoire manque. Les replicas ajoutés par le HPA restent répartis sur les deux zones (`topologySpreadConstraints` de K8S-001). Règles d'alerte versionnées : pic de `LoginFailed`, taux d'erreur 5xx, base injoignable, mémoire Redis, nœud ou serveur k3s indisponible.
- **Critères d'acceptation :**
  - [ ] Le HPA monte à plus de 2 replicas lors du test de charge sur le lab, répartis sur les deux zones.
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

### CI-003 — Build, publication sur ECR et déploiement dans un cluster éphémère du CI
- **Type :** Fonctionnalité · **Priorité :** P0 · **Points :** 5
- **Description :** Build des images et scans (Trivy). Le pipeline crée un **cluster k3d** (k3s dans Docker, version épinglée, nœuds avec des labels de zone pour les `topologySpreadConstraints`) dans le runner GitHub Actions, y importe les images qui viennent d'être construites (`k3d image import`, sans passer par un registre), y déploie l'overlay `lab` avec ces images, puis lance les smoke tests, les tests de NetworkPolicy (`tests/k8s/`, k3s applique les NetworkPolicies) et ZAP baseline contre ce cluster local au runner. **Publication (ADR-24) :** sur `main` seulement, et seulement si tout est vert, un job dédié pousse les images sur les dépôts **ECR privés** `secureshop-api` et `secureshop-collector` (`us-east-1`) avec le rôle OIDC `ci-publish` (créé par ID-004 dans `aws-iam/`, confiance limitée au dépôt et à la branche `main`, permission boundary `secureshop-guardrails`), qui n'a que `ecr:GetAuthorizationToken` et les actions d'envoi sur ces deux dépôts. Les images sont taguées par le SHA du commit et **référencées par digest** (`@sha256:…`) dans les overlays Kustomize : le digest renvoyé par ECR est celui que promeut CI-004. Les dépôts ECR (tags **immuables**, scan à l'envoi gratuit, chiffrement AES-256 géré par AWS sans clé KMS du client, cycle de vie : 20 images taguées gardées, images sans tag supprimées après 7 jours) vivent dans un état Terraform **`registry`** (`infra/terraform/envs/registry`), appliqué par le formateur et **jamais détruit après les séances** : les images survivent à la destruction de `lab` et de `dev`. Les jobs de build et de test n'ont **aucun rôle AWS** et ne créent aucune ressource cloud ; seul le job de publication reçoit `id-token: write`, les autres n'ont que `contents: read`. Le cluster k3d n'a ni ALB ni edge Nginx : les tests du WAF, du cache et du TLS mutuel ne font pas partie de ce ticket, ils relèvent de SEC-004, sur le lab. Les images d'outils tiers tirées de `ghcr.io` (gitleaks, uv…) ne changent pas. Le lab de travail des élèves n'est jamais touché par le pipeline ; le déploiement dans le lab est fait par le formateur, avec `kubectl` à travers une redirection de port Session Manager. Un seul pipeline à la fois par binôme (`concurrency` de GitHub Actions). Les contrôles qui ne créent aucun serveur (lint, tests unitaires, Molecule avec conteneurs Docker, `terraform validate`) tournent aussi dans le CI.
- **Critères d'acceptation :**
  - [ ] Les tests dynamiques (smoke tests, NetworkPolicies, ZAP baseline) ne ciblent que le cluster k3d du runner ; les jobs de build et de test n'obtiennent aucun identifiant AWS, et aucun job n'envoie de requête vers `dev` ni vers le lab.
  - [ ] Un pod de test non autorisé ne joint pas l'API dans le cluster k3d.
  - [ ] Images taguées par SHA de commit (jamais `latest`), poussées sur ECR uniquement depuis `main` et après des tests verts ; une Pull Request ou une autre branche ne publie rien (journal du workflow).
  - [ ] Seul le job de publication a `id-token: write` ; les autres jobs n'ont que `contents: read`.
  - [ ] Les dépôts ECR ont des tags immuables (un second envoi du même tag est refusé), le scan à l'envoi et la règle de cycle de vie (`terraform test` avec provider simulé sur l'état `registry`) ; le scan à l'envoi ne remonte aucune CVE critique.
  - [ ] Le lab de travail des élèves est intact après un pipeline.
- **Dépendances :** CI-002, K8S-002, K8S-003, ID-004

### CI-004 — Promotion vers AWS dev
- **Type :** Fonctionnalité · **Priorité :** P1 · **Points :** 3
- **Description :** Promouvoir vers `dev` l'image déjà testée par CI-003 et publiée sur ECR, avec le même digest ; les nœuds de `dev` la tirent d'ECR avec le rôle de leur instance (TF-006). Le workflow tourne dans l'environnement GitHub `dev`, qui exige une approbation manuelle du formateur (comité de changement). Authentification par OIDC vers AWS (pas de clés statiques) : le rôle OIDC de déploiement, distinct de `ci-publish`, créé par ID-004 dans `aws-iam/` et borné par la permission boundary `secureshop-guardrails`, a une politique de confiance qui limite la revendication `sub` au dépôt et à l'environnement GitHub (`repo:<org>/<dépôt>:environment:dev`). Le runner ouvre une redirection de port Session Manager vers l'API d'un serveur k3s (6443), puis lance `kubectl apply -k k8s/overlays/dev` et contrôle `rollout status`. L'API du cluster n'est jamais exposée. `dev` étant détruit après chaque séance (TF-008), la promotion a lieu pendant une séance où le formateur l'a reconstruit. **Le pipeline n'applique pas Terraform :** l'infrastructure de `dev` (`envs/dev`, et Cloudflare si un domaine existe) est appliquée par le formateur.
- **Critères d'acceptation :**
  - [ ] Aucune clé AWS stockée dans les secrets du dépôt.
  - [ ] Un workflow lancé depuis une autre branche, un fork ou hors de l'environnement `dev` ne peut pas obtenir le rôle (test de la condition `sub`).
  - [ ] Le déploiement est conditionné à une approbation.
  - [ ] Le rôle de déploiement ne peut qu'ouvrir une session Session Manager sur les serveurs k3s de `dev` et lire ce dont le déploiement a besoin : aucun droit de créer ou de modifier l'infrastructure, ni de pousser sur ECR.
  - [ ] `rollout status` est vert et l'image déployée a le même digest que celle testée par CI-003 et publiée sur ECR.
- **Dépendances :** CI-003, ID-004, TF-006, TF-008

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
- **Description :** Sur l'environnement `lab` du binôme cible (jamais sur `dev`, sur le domaine protégé par Cloudflare ni sur une cible tierce) : reconnaissance (nmap), ZAP baseline, quelques tentatives de connexion SSH et de login pour vérifier fail2ban et le rate limiting (sans saturation), test d'autorisation sur `/orders`, recherche de secrets exposés. Chaque binôme a son propre compte AWS Free plan : l'équipe rouge n'a aucun accès IAM au compte cible et attaque uniquement depuis Internet. Le binôme cible, titulaire du compte, autorise le test par écrit dans les règles d'engagement, ouvre temporairement `sg-alb` (et le SSH du bastion) à l'IP de l'équipe rouge et lui remet un certificat client de sa CA de test, exigé par le TLS mutuel de l'ALB (TF-004) et révoqué après la séance ; les edges et les nœuds, sans IPv4 publique, ne sont joignables qu'à travers l'ALB ; les tests restent dans la limite de la politique AWS (pas de déni de service ni de saturation).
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
- **Description :** Scripter (curl ou pytest) et exécuter sur le lab : charges SQLi et XSS bloquées par le WAF du lab, tentative de web cache deception (par exemple `/orders/ID/style.css`) non mise en cache, tentative de cache poisoning via `X-Forwarded-Host` sans effet ; tests de l'origine, qui visent l'ALB (ADR-24) : requête sans certificat client de la CA de test refusée par le TLS mutuel, accès direct à un edge impossible (aucune IPv4 publique, HTTPS ouvert seulement à `sg-alb`), en-tête `X-Forwarded-For` forgé sans effet sur le rate limiting ; Redis inaccessible hors `api-python`.
- **Critères d'acceptation :**
  - [ ] Chaque scénario est scripté, avec le résultat attendu documenté.
  - [ ] Une requête à l'ALB sans certificat client est refusée, et aucun edge n'est joignable directement depuis Internet (preuves conservées).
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
- **Description :** Préparer et présenter en 10 minutes au « DSI » et au « RSSI » (le formateur) : architecture livrée et ADR, preuves des indicateurs du scénario, rapport de l'audit subi et de l'audit réalisé, risques résiduels (dont PostgreSQL, dernier point unique de défaillance, et le quorum etcd perdu avec la zone a, ADR-24) et plan d'amélioration avec les P1 non réalisés. La démonstration se fait sur `dev`, reconstruit par `terraform apply` le jour même, puis détruit.
- **Critères d'acceptation :**
  - [ ] Chaque indicateur du scénario est appuyé par une preuve (rapport, capture, journal).
  - [ ] Le comité rend une décision : validé, validé avec réserves ou refusé.
- **Dépendances :** SEC-003, DOC-001

---

## E10 — Gouvernance des identités avec midPoint (M7, bonus)

> **Besoin métier :** constats 3 et 4 du scénario : des revues d'accès régulières et un cycle de vie piloté par les RH, sans dépendre d'une licence payante · **Sponsor :** le RSSI.
> **Module optionnel.** Il n'entre pas dans les 30 jours des binômes : le formateur réalise MID-001 à MID-004 en démonstration, et les binômes en avance peuvent réaliser MID-002 à MID-006.
> midPoint est une plateforme open source de gouvernance des identités (IGA). Il se place au-dessus d'Entra ID : la fédération SAML vers les rôles IAM (ID-003) ne change pas.
> **Instance :** le formateur fait tourner midPoint en Docker Compose sur son poste (MID-001), joignable seulement en local ; il n'y a plus de compte `platform`. Un binôme en avance lance sa propre instance de la même façon et travaille dans sa propre unité d'organisation, avec des utilisateurs portant le suffixe du binôme (par exemple `claire.moreau.b03`). L'application Microsoft Graph de midPoint a des droits d'écriture sur le tenant : c'est le risque à discuter au ticket MID-006.
> **Partage des rôles avec Terraform :** si ce module est suivi, midPoint gère les utilisateurs et leurs appartenances aux groupes ; Terraform ne garde que la structure (groupes, applications, politiques).
> Tests : comme partout, uniquement dans le tenant du projet et sur ses utilisateurs fictifs.

### MID-001 — Déployer et sécuriser midPoint (démonstration du formateur)
- **Type :** Tâche · **Priorité :** P2 · **Points :** 3
- **Description :** Déployer midPoint avec Docker Compose et son dépôt PostgreSQL natif **sur le poste du formateur** (version épinglée après vérification sur le site de l'éditeur, jamais `latest`). Aucune ressource AWS : plus d'instance EC2 ni de compte `platform`. Aucune exposition : **aucun port publié hors de `127.0.0.1`** (`127.0.0.1:<port>:<port>` dans le fichier Compose). Mot de passe administrateur initial changé, secrets fournis à l'exécution (jamais dans le dépôt), sauvegarde de la base PostgreSQL, données sur le disque chiffré du poste. Code dans le dépôt partagé `secureshop-identity` (`midpoint/`).
- **Critères d'acceptation :**
  - [ ] L'interface d'administration n'écoute que sur `127.0.0.1` (`docker compose ps` et liste des ports en écoute) ; aucun port publié sur une autre interface.
  - [ ] Le mot de passe administrateur par défaut est changé, aucun secret dans le dépôt (gitleaks vert).
  - [ ] Une sauvegarde de la base est restaurée avec succès.
  - [ ] Trivy ne remonte aucune vulnérabilité critique sur les images utilisées.
- **Dépendances :** ID-002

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
  - [ ] Arrivée : une nouvelle ligne du fichier RH crée l'utilisateur dans Entra ID avec les bons groupes, puis il ouvre par SAML le rôle IAM prévu pour son groupe.
  - [ ] Mobilité : un changement de service dans le fichier retire les anciens groupes et ajoute les nouveaux, sans action manuelle.
  - [ ] Départ : une date de départ désactive le compte dans Entra ID ; une nouvelle connexion SAML est refusée et le délai est mesuré.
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
