# SecureShop Platform — instructions pour les agents

Dans ce fichier, « tu » désigne l'agent ; « je », « moi » et « le formateur » désignent la personne qui pilote le projet.

## 1. Le projet en bref

Solution de référence du projet fil rouge d'une formation DevOps et cybersécurité, construite ticket par ticket. SecureShop SAS (entreprise fictive) reconstruit sa boutique sur AWS après un audit : c'est le Projet Phoenix.

| Document | À lire quand |
|---|---|
| [ticket.md](docs/projet/ticket.md) | Tu commences un ticket : description, critères d'acceptation, dépendances |
| [architecture.html](docs/projet/architecture.html) | Tu touches au réseau, aux flux, au cache, au modèle de données, ou tu cherches un ADR |
| [ADR-23-offre-gratuite.md](docs/adr/ADR-23-offre-gratuite.md) | Tu touches à l'infrastructure, à l'identité AWS ou aux coûts |
| [discription de projet.md](<docs/projet/discription de projet.md>) | Tu cherches une exigence de sécurité ou de test, ou une différence entre `lab` et `dev` |
| [scenario entreprise.md](<docs/projet/scenario entreprise.md>) | Tu touches aux utilisateurs, aux groupes, aux droits ou aux indicateurs |
| [revue technique.md](<docs/projet/revue technique.md>) | Avant tout choix technique : ces erreurs sont déjà corrigées, ne les réintroduis pas |
| [backlog-status.md](docs/backlog-status.md) | Tu cherches le prochain ticket ou l'état d'une dépendance |
| [preparation-sprint-1.md](docs/preparation-sprint-1.md) | Tu prends un ticket du sprint 1, ou tu trouves une contradiction entre documents : elle y est peut-être déjà, avec une proposition |
| [versions.md](docs/versions.md) | Tu lances un outil ou tu épingles une version |

`docs/projet/` est une copie des originaux du formateur, en lecture seule, y compris la faute dans `discription de projet.md`. Signale une contradiction au formateur ; ces fichiers ne changent qu'à sa demande explicite.

## 2. L'architecture en dix points

Ces décisions ne changent que par un nouvel ADR approuvé par le formateur. Les numéros renvoient à la section 10 d'`architecture.html` ; les ADR-23 et 24 sont dans `docs/adr/`.

1. **Chaîne d'entrée :** Cloudflare → ALB → deux Nginx sur EC2 (groupe Auto Scaling sur deux zones, subnets privés) → Traefik → `api-python`. Traefik remplace ingress-nginx, retiré depuis mars 2026 (ADR-1 modifié par l'ADR-24, ADR-8, 12).
2. **Cluster :** k3s sur EC2 seulement, trois serveurs (etcd embarqué, zones a, b, a) et un agent en t3.small, en subnets privés ; plus d'EKS. Kustomize avec les overlays `lab` et `dev` (ADR-2 modifié par les ADR-23 et 24, ADR-3).
3. **Clouds :** toute l'application est sur AWS, dans un seul compte sur l'offre gratuite (Free plan), région `us-east-1` ; Azure ne sert qu'à Entra ID (ADR-13, 17, 23).
4. **Environnements isolés dans ce compte, un état Terraform chacun :** `dev` `10.20.0.0/16`, `lab` `10.30.0.0/16`, sans peering ni route entre eux, cloisonnés par le tag `env`. Le CI ne crée rien sur AWS : il déploie dans un cluster k3d éphémère, dans le runner GitHub Actions, et ne fait que pousser les images sur ECR (ADR-4, 5, 23, 24). Un troisième état, `registry`, garde ECR entre les séances.
5. **Une NAT Gateway par zone, pas de RDS, dans `lab` comme dans `dev` :** le bastion ne sert plus qu'à l'administration de secours ; PostgreSQL tourne en conteneur, le module RDS existe mais reste désactivé. Le lab n'a pas de Cloudflare : ModSecurity ou Coraza avec OWASP CRS et `proxy_cache` reproduisent le WAF et le CDN ; une CA de test remplace le certificat client de Cloudflare (ADR-11, 23, 24).
6. **Origine verrouillée sur `dev`, si un domaine existe :** `sg-alb` limité aux plages IP de Cloudflare, lues par Terraform, et Authenticated Origin Pulls vérifié par le TLS mutuel de l'ALB ; les edges n'acceptent que l'ALB. Sans domaine, `dev` n'a pas de Cloudflare et `sg-alb` est limité à l'IP d'administration, comme dans le lab (ADR-10 modifié par les ADR-23 et 24).
7. **Redis en cache uniquement :** cache-aside, évinçable, et l'API fonctionne sans lui. La révocation des jetons passe par `users.token_version` en base, vérifié à chaque requête (ADR-9, 21).
8. **Images :** ECR privé (`secureshop-api`, `secureshop-collector`), tags immuables, scan à l'envoi, images taguées par le SHA du commit et référencées par digest (`@sha256:…`) dans les overlays ; publication par le rôle OIDC `ci-publish` sur `main`, téléchargement par le rôle des nœuds (ADR-24, qui remplace la section 4 de l'ADR-23).
9. **Identité :** humains par fédération SAML d'Entra ID vers des rôles IAM du compte, avec MFA ; groupes plats, aucun utilisateur IAM ni clé longue durée ; garde-fous par la permission boundary `secureshop-guardrails` ; administration de `dev` par élévation temporaire sur le rôle `DevAdmin` ; CI par OIDC (ADR-6, 15, 23, qui remplace l'ADR-14 et une partie de l'ADR-16).
10. **API du cluster :** jamais exposée ; joignable par le bastion ou par une redirection de port Session Manager, y compris pour la promotion vers `dev` (CI-004). IMDSv2 avec une limite de sauts à 1 sur les instances (ADR-23, qui remplace l'ADR-20 et garde son principe).

**Offre gratuite :** le compte reste sur le Free plan. Avant de proposer un service, un réglage de compte ou une action de facturation, vérifie qu'il n'est pas dans la liste des déclencheurs de l'offre payante (ADR-23, section 1 : AWS Organizations, Control Tower, accord HIPAA ou SEC dans AWS Artifact, etc.). N'utilise que des types d'instance éligibles au Free plan.

**Crédits (ADR-24) :** un environnement démarré coûte environ 0,30 $ par heure, et l'ALB et les NAT Gateways coûtent même instances arrêtées. Toute commande que tu prépares pour créer `lab` ou `dev` s'accompagne du `terraform destroy` de fin de séance.

## 3. La structure du dépôt

```
secureshop/
├── infra/terraform/
│   ├── modules/{network,compute,data,k8s,iam,cloudflare}/   # modules réutilisables, testés
│   └── envs/{lab,dev}/               # instanciation des modules, un état chacun
├── ansible/
│   ├── inventories/                  # lab et dev
│   ├── roles/{hardening,nginx,fail2ban,auditd}/   # rôles idempotents
│   ├── playbooks/
│   └── molecule/                     # scénarios de test des rôles
├── apps/
│   ├── api-python/                   # FastAPI et tests pytest
│   ├── collector-go/                 # service Go et tests
│   └── frontend-next/                # optionnel, fourni
├── k8s/
│   ├── base/                         # manifestes communs
│   └── overlays/{lab,dev}/           # différences par environnement
├── security/                         # configurations Checkov, Trivy, ZAP, politiques Kyverno
├── tests/{load,e2e,k8s}/             # charge, bout en bout, NetworkPolicies
├── scripts/                          # scripts d'exploitation (check-lab.sh)
├── .github/workflows/                # pipelines
└── docs/                             # runbooks, ADR, identité, rapports
```

Le code d'identité (`entra/`, `aws-iam/`, `midpoint/`) va dans un dépôt distinct, `secureshop-identity`, que seul le formateur applique.

## 4. Les commandes

Lance les commandes depuis Ubuntu sous WSL2, à la racine du dépôt. Une commande ne sert qu'une fois son dossier créé ; si l'outil manque (voir `docs/versions.md`), demande avant de l'installer.

Si ton shell tourne sous Windows, passe chaque commande par `wsl -d Ubuntu --exec bash -lc 'cd ~/secureshop && <commande>'`. Git pour Windows refuse le chemin `\\wsl.localhost\…` (« dubious ownership ») ; sans `--exec`, un premier shell développe les `$variables` avant `bash`, et elles arrivent vides.

### Tu peux les lancer (local uniquement)

| Contrôle | Commande |
|---|---|
| Hooks | `pre-commit run --all-files` |
| Secrets | `gitleaks git .` (historique) et `gitleaks dir .` (fichiers) |
| Terraform, format | `terraform fmt -check -recursive infra/terraform` |
| Terraform, validation | dans le dossier concerné : `terraform init -backend=false && terraform validate` |
| Terraform, tests | dans le module : `terraform test` |
| Terraform, lint et scan | `tflint --recursive` et `checkov -d infra/terraform` |
| Ansible | dans `ansible/` : `ansible-lint` et `molecule test` (driver Docker) |
| Python | dans `apps/api-python/` : `ruff check .`, `pytest --cov --cov-fail-under=70`, `bandit -r .` |
| Go | dans `apps/collector-go/` : `go vet ./...`, `go test -race ./...`, `golangci-lint run`, `govulncheck ./...` |
| Semgrep | `semgrep scan --metrics=off --config p/python --config p/golang apps/` |
| Kubernetes | `kubectl kustomize k8s/overlays/lab \| kubeconform -strict -summary` (idem pour `dev`) |
| Images | `hadolint <Dockerfile>`, `docker build`, `trivy image <image locale>`, `trivy config .` |

Pièges :

- `terraform test` crée de vraies ressources si un provider n'est pas simulé. Avant de le lancer, vérifie que chaque fichier de test déclare un `mock_provider` pour chacun des providers du module.
- Sous `/mnt/c`, Ansible ignore `ansible.cfg` si le dossier est accessible en écriture à tous : exporte `ANSIBLE_CONFIG` avec le chemin complet du fichier.

### Tu peux les lancer (GitHub)

Avec `git` et `gh`, sur le dépôt du projet uniquement :

- Pousser une branche de ticket, ouvrir et mettre à jour sa Pull Request (`gh pr create`, `gh pr edit`).
- Fusionner une Pull Request (`gh pr merge --squash --delete-branch`) quand tous les contrôles sont verts et que chaque critère d'acceptation a sa preuve.
- Configurer la protection de `main` et les environnements GitHub (`gh api`). Indique dans la Pull Request le réglage appliqué et son retour arrière.

Ne pousse jamais directement sur `main` et ne force jamais un push, sauf demande explicite de ma part. Ne modifie jamais un secret GitHub : je saisis les valeurs moi-même.

### Le formateur les lance

Tu fournis la commande exacte, son effet, le résultat attendu et le retour arrière.

- `terraform plan`, `apply`, `destroy`, `import`, et tout `init` avec le backend distant.
- `aws`, `az`, l'API Cloudflare, `ssh`, Session Manager, même en lecture.
- `ansible` et `ansible-playbook` sur un inventaire distant ; `kubectl` sur un cluster distant.
- `scripts/check-lab.sh`, smoke tests, nmap, ZAP, k6, Lynis, kube-bench.
- La saisie des valeurs des secrets GitHub.

## 5. Les conventions

- **Branche :** une par ticket, `<type>/<ID-ticket>-<sujet>`, par exemple `feat/TF-002-module-vpc`.
- **Commits :** Conventional Commits avec l'identifiant du ticket, par exemple `feat(TF-002): ajoute le module VPC`.
- **Auteur :** commits et Pull Requests uniquement sous mon compte Git. Aucune mention d'agent ou d'IA : ni ligne `Co-Authored-By`, ni « Generated with … » dans un commit, une Pull Request ou un commentaire.
- **Pull Request :** une par ticket.
- **Versions épinglées partout** (providers, images, actions GitHub, paquets, hooks), jamais `latest`.
- **Langue :** code et identifiants en anglais ; documentation et messages de commit en français.
- **Tags AWS :** `owner`, `project`, `env` sur toute ressource, par `default_tags`.
- **Région AWS :** `us-east-1` partout (providers, CLI, exemples), seule région permise par la politique `secureshop-guardrails` (ADR-23).
- **Dépôt GitHub public :** aucun identifiant de compte AWS, de tenant ou d'abonnement, ni l'IP d'administration en clair. Ces valeurs vont dans un `*.tfvars` non versionné (avec un `*.tfvars.example` factice) ou dans SSM Parameter Store.

## 6. Le déroulé d'un ticket

1. Relis le ticket, ses dépendances et les sections de documentation concernées ; vérifie la Definition of Ready.
2. Propose un plan court : fichiers, approche, tests, commandes que je lancerai. Attends mon accord si le ticket touche à l'infrastructure, à l'identité ou à la sécurité.
3. Crée la branche, implémente par petits commits, écris les tests en même temps que le code.
4. Lance les contrôles autorisés de la section 4 et corrige jusqu'à ce qu'ils passent tous.
5. Associe à chaque critère d'acceptation sa preuve (sortie de test, rapport, capture à faire par moi). Un critère qui exige le lab, AWS ou Entra ID reste à vérifier par moi.
6. Mets à jour la documentation (README, runbook ou ADR) et `docs/backlog-status.md`.
7. Rédige la description de la Pull Request (ticket, changements, tests, critères, commandes à lancer, risques), ouvre-la et attends que la CI soit verte. Fusionne-la quand chaque critère a sa preuve ; si un critère attend une preuve de ma part, laisse-la ouverte.
8. Passe un ticket à `terminé` seulement quand chaque critère a sa preuve. Un contrôle de sécurité qui échoue se corrige ; il ne se contourne pas.

## 7. Definition of Ready et Definition of Done

Reprises de `ticket.md`.

**Ready, avant de commencer**

- Les dépendances sont terminées (ou un contournement est convenu avec le formateur).
- Les critères d'acceptation sont compris, et le moyen de les prouver (test, capture, rapport) est identifié.
- Les accès nécessaires (compte AWS, groupe Entra ID, secrets) existent.

**Done, pour tous les tickets**

- [ ] Le code ou la configuration est dans Git, via une Pull Request relue.
- [ ] Les tests associés passent dans le lab et en CI.
- [ ] Les scans de sécurité concernés ne remontent aucune alerte critique.
- [ ] Aucun secret dans le dépôt (gitleaks vert).
- [ ] Les accès humains passent par le SSO ; aucune clé d'accès longue durée n'est créée.
- [ ] La documentation (README, runbook ou ADR) est mise à jour.

## 8. Les règles absolues

- **Tu n'exécutes aucun test, aucun scan et aucune requête vers les serveurs du projet.** Cela vaut pour le lab, `dev`, le domaine protégé par Cloudflare, le tenant Entra ID et toute cible tierce. Tout ce que tu exécutes toi-même tourne en local dans une sandbox : lint, tests unitaires, `terraform validate` et `terraform test` avec des providers simulés, Molecule avec des conteneurs Docker, conteneurs locaux.
- **Tu ne lances jamais** `terraform apply`, `terraform destroy`, `ansible-playbook` sur un inventaire distant, `kubectl apply` sur un cluster distant, `aws`, `az` ou une commande de l'API Cloudflare qui modifie quelque chose. Tu prépares la commande exacte, tu expliques son effet, et c'est moi qui l'exécute.
- **Aucun secret dans le dépôt :** ni clé, ni jeton, ni mot de passe, ni certificat privé, ni fichier `.tfstate`, ni `.env`. gitleaks doit rester vert. Si tu as besoin d'une valeur sensible, utilise une variable sensible, SSM Parameter Store ou un Secret Kubernetes, avec un exemple factice et marqué comme tel.
- **Tu ne touches jamais à l'utilisateur root du compte AWS, qui sert de compte d'urgence, ni aux politiques d'accès conditionnel.** Les tickets ID-001 et ID-003 sont les miens : tu peux préparer leur code ou leur documentation, mais tu n'exécutes rien.
- **Politique de tests :** les attaques et tests de charge se font uniquement sur le lab, par un humain, dans la limite des politiques de tests d'AWS et de Microsoft (pas de déni de service, pas de saturation).
- **En cas de doute sur une action risquée ou irréversible, tu t'arrêtes et tu me demandes.**
