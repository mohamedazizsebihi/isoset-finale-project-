# Préparation du sprint 1

Version du 10/12/2026, **en attente de validation par le formateur**. Rien de ce qui est décrit ici n'est implémenté.

## 1. Ordre proposé

| # | Ticket | Points | Fichiers à créer | Tests lancés en local par l'agent | Ce que le formateur exécute |
|---|---|---|---|---|---|
| 1 | LAB-001 Dépôt et branches | 2 | Voir la section 2 | pre-commit, secret factice bloqué | Création du dépôt GitHub, push, protection de `main` |
| 2 | SEC-001 Modèle de menaces (version initiale) | 3 | `docs/security/threat-model.md` | Relecture : au moins 8 menaces, chacune avec sa contre-mesure et sa vérification | Validation dans le rôle du RSSI |
| 3 | APP-001 API : authentification | 5 | `apps/api-python/` : `pyproject.toml`, `app/` (configuration, modèle `User`, schémas, sécurité, routes), `tests/` | ruff, pytest sur PostgreSQL en conteneur, Bandit | Revue de la Pull Request |
| 4 | APP-004 Collecteur Go | 5 | `apps/collector-go/` : `go.mod`, `cmd/collector/`, `internal/` (handlers, métriques), tests | `go vet`, `go test -race`, govulncheck | Revue de la Pull Request |
| — | *ID-001 Landing zone (formateur)* | *3* | *Code ou procédure, si tu veux que l'agent les prépare* | *`terraform validate`* | *Tout, avant ID-002* |
| 5 | ID-002 Utilisateurs et groupes Entra ID | 5 | Dépôt `secureshop-identity`, `entra/` : providers, variables, utilisateurs, groupes, sorties, tests, script de contrôle des groupes plats | `terraform validate`, `terraform test` avec `azuread` et `random` simulés, tflint, Checkov | `az login`, création du bucket d'état, `init`, `plan`, `apply`, second `plan` vide |
| — | *ID-003 SSO et SCIM (formateur)* | *5* | *`docs/identity/sso.md`, à préparer* | *Aucun* | *Tout, dans les portails* |
| 6 | ID-004 Permission sets et affectations | 5 | Dépôt `secureshop-identity`, `aws-sso/` : permission sets, politiques, affectations, tests, script de vérification de la matrice | `terraform validate`, `terraform test` avec `aws` simulé, Checkov, shellcheck | `plan`, `apply` dans le compte de gestion, script de matrice, refus démontrés, élévation temporaire sur `dev` |
| 7 | LAB-003 Prise en main des comptes | 3 | `docs/runbooks/aws-accounts.md` | Relecture | `aws configure sso`, `aws sts get-caller-identity`, contrôle des budgets |
| 8 | LAB-002 Lab AWS et poste | 5 | `scripts/check-lab.sh`, `docs/runbooks/lab-access.md`, mise à jour de `docs/versions.md` | shellcheck, exécution du script avec des commandes simulées | VPC, groupes de sécurité, clés, instances, `check-lab.sh` |
| 9 | LNX-001 Utilisateurs et sudo | 2 | `docs/runbooks/server-hardening.md`, modèle de fichier sudoers | `visudo -cf` dans un conteneur | Commandes sur `edge`, preuve du refus de root et des limites de `deploy` |
| 10 | LNX-002 Durcir SSH | 3 | Suite du runbook, modèle de configuration `sshd` | `sshd -t` dans un conteneur | Application avec une seconde session ouverte, connexion par mot de passe refusée |
| 11 | LNX-003 Pare-feu et services | 3 | Suite du runbook, modèle nftables, inventaire des services | `nft -c -f` dans un conteneur | Application, nmap depuis le lab |

Total : 41 points, comme dans le plan. Les tickets 1 à 4 ne demandent ni AWS ni Entra ID : ils peuvent avancer pendant que le formateur prépare ID-001.

## 2. Plan détaillé de LAB-001

**Branche :** `chore/LAB-001-structure-depot`

### Étapes

1. **Commit d'amorçage sur `main` :** les fichiers de préparation de cette session. GitHub a besoin d'une branche `main` pour ouvrir la première Pull Request. C'est le seul commit direct.
2. **Arborescence :** celle de la section 10 de la description, avec un `.gitkeep` dans chaque dossier vide, plus `scripts/` (demandé par LAB-002).
3. **`.gitignore` :**
   - Terraform : `.terraform/`, `*.tfstate*`, `*.tfplan`, `*.tfvars` sauf `*.tfvars.example`. Le fichier `.terraform.lock.hcl` reste versionné.
   - Secrets : `.env*` sauf `.env.example`, `*.pem`, `*.key`, `*.p12`, `*.pfx`, `kubeconfig*`.
   - Python, Go, Node, éditeurs, rapports de test et de couverture.
4. **`.gitattributes` :** fins de ligne LF partout ; `docs/projet/**` en `-text` pour garder les copies identiques aux originaux.
5. **`README.md` :** but du projet, liens vers la documentation, prérequis, installation des hooks, règles de contribution, règle du lab. Le démarrage rapide complet relève de DOC-001.
6. **`.pre-commit-config.yaml` :** versions épinglées ; hooks gitleaks, `detect-private-key`, `check-added-large-files`, `check-merge-conflict`, `check-yaml`, `end-of-file-fixer`, `trailing-whitespace`. `docs/projet/` est exclu des hooks qui modifient les fichiers, mais reste scanné par gitleaks.
7. **`.gitleaks.toml` :** règles par défaut, aucune exception au départ.
8. **`.github/workflows/repo-checks.yml` :** un job `pre-commit` sur chaque Pull Request, plus un scan gitleaks des commits de la branche, car le hook ne lit que les fichiers en attente de commit. `permissions: contents: read`, actions épinglées par SHA.
9. **`.github/pull_request_template.md` :** ticket, changements, tests, critères, commandes à lancer, risques.

### Protection de `main`, à configurer sur GitHub par le formateur

- Pull Request obligatoire, conversations résolues.
- Contrôle `repo-checks` obligatoire, branche à jour avant fusion.
- Push forcé et suppression interdits, aucun contournement, même pour les administrateurs.
- Approbations : 1 pour les binômes. Seul sur le dépôt, on ne peut pas approuver sa propre Pull Request : 0 proposé pour la solution de référence (décision D2).
- Le dépôt est **public** et le reste (décision du formateur du 11/12/2026) : la protection de branche est disponible quelle que soit l'offre.
- À activer aussi, gratuit sur un dépôt public : *secret scanning* et *push protection*, en plus de gitleaks.

### Preuves des critères d'acceptation

| Critère | Preuve | Par |
|---|---|---|
| Arborescence conforme | Comparaison scriptée avec la liste de la description | Agent |
| Push direct sur `main` refusé | Sortie de `git push` refusée | Formateur |
| Le hook bloque un secret factice | Jeton aléatoire généré dans un clone temporaire, commit refusé. Les clés d'exemple de la documentation AWS ne conviennent pas : gitleaks les ignore | Agent |

## 3. Questions

Les dix incohérences annoncées le 10/12/2026 sont corrigées (section 6 de `revue technique.md`). Voici ce qui reste.

### A. Informations manquantes

1. **GitHub :** réglé le 11/12/2026. Dépôt public `mohamedazizsebihi/isoset-finale-project-`, qui le reste.
2. **Région AWS :** réglé le 12/12/2026. `us-east-1` (Virginie du Nord), la région la moins chère, qui héberge aussi les services globaux. Le lab ne contient que des données fictives : le RGPD n'impose donc pas de région européenne. Repli européen à un prix proche : `eu-north-1` (Stockholm). La SCP d'ID-001 n'autorise que cette région.
3. **Domaine Cloudflare :** lequel ? Sans domaine, TF-007 s'arrête à `terraform validate`.
4. **Tenant Entra ID :** existe-t-il, et quel est son nom en `.onmicrosoft.com` ?
5. **AWS Organization :** existe-t-elle ? Quels comptes sont déjà créés, et quel suffixe pour la solution de référence (proposition : `b00`) ?
6. **Dates :** quand commence la formation, et pour quand faut-il la solution de référence ?

### B. Décisions à prendre

| # | Décision | Proposition |
|---|---|---|
| D1 | **Essai Entra ID P2 :** il dure 30 jours et n'est pas renouvelable. L'activer pour la solution de référence le consomme avant la formation | Un tenant distinct pour la solution de référence |
| D2 | Nombre d'approbations sur les Pull Requests de la solution de référence | 0, avec le contrôle `repo-checks` obligatoire |
| D3 | Outils à installer dans Ubuntu (voir `versions.md`) | pre-commit et gitleaks pour LAB-001, le reste au fil des tickets |
| D4 | La Definition of Done exige des tests « dans le lab et en CI », impossibles pour APP-001 et APP-004 au sprint 1 | Statut `à vérifier` jusqu'à CI-001 et K8S-001 |
| D5 | ID-004 exige une session sur le bastion, créé par LAB-002, qui dépend d'ID-004 | Déplacer ce critère dans LAB-002, et ajouter le profil d'instance à la commande de création |
| D6 | L'état Terraform d'ID-002 doit être dans S3, mais le bucket vient de TF-001 (sprint 2) | Un bucket d'amorçage créé par le formateur dans le compte `platform` |
| D7 | APP-001 : où stocker les compteurs de ralentissement par compte et par IP, Redis étant en P1 ? | PostgreSQL, partagé entre les replicas |
| D8 | APP-001 demande d'émettre `LoginFailed`, mais l'envoi au collecteur est dans APP-005 (P1) | Interface d'émission et journal structuré dans APP-001, envoi HTTP dans APP-005 |
| D9 | APP-001 cite le changement de mot de passe, sans endpoint prévu | Méthode de service testée, sans endpoint |
| D10 | APP-002 (P0) réserve l'écriture du catalogue aux rôles Entra ID, validés par ID-008 (P1) | Écriture refusée par défaut tant qu'ID-008 n'est pas fait ; catalogue rempli par le jeu de données |

### C. Incohérences restantes dans les documents

**Sprint 1**

1. Les budgets par compte sont créés deux fois : par le formateur (ID-001) et par le binôme (LAB-003).
2. Groupes de sécurité : la sortie Internet n'autorise que 443. Les miroirs Ubuntu par défaut utilisent HTTP, donc `apt` risque d'échouer sans le port 80 sortant ou des miroirs HTTPS. À vérifier sur l'AMI retenue.
3. Scénario de mobilité : Léa passe du développement à la SecOps, alors qu'elle est déjà analyste SecOps dans la liste des personnages.
4. Le diagramme de séquence de la commande ne vérifie pas `token_version`. **Corrigé le 11/12/2026** dans `architecture.html` (figure 12).

**Sprints suivants**

5. CI-003 a besoin d'un rôle OIDC pour ECR et le lab, mais l'OIDC n'est décrit que dans CI-004 et aucun ticket Terraform ne crée ces rôles.
6. Ordre des P1 : CI-004 passe avant TF-007, dont il dépend.
7. La purge ciblée du cache Cloudflare à chaque changement de produit (figure 13) n'est dans aucun ticket. Elle donnerait un jeton Cloudflare à l'API. **Retirée de la figure 13 le 11/12/2026** : le CDN se met à jour à l'expiration de ses 60 secondes. Décision à confirmer par le formateur.
8. TF-007 ne bloque pas `/readyz`, contrairement à l'architecture.

**Mineures**

9. Calendrier du scénario (section 7) : ANS-008, LAB-004 et DOC-003 manquent ; LNX-004 et SEC-001 ne sont pas dans la phase de leur sprint.
10. L'epic E10 cite encore les formats de 5 jours et de 3 semaines, remplacés par les 30 jours. **L'architecture est corrigée le 11/12/2026** (section midPoint) ; reste `ticket.md`.
11. `scripts/` et le `Makefile` manquent dans la structure du dépôt.
