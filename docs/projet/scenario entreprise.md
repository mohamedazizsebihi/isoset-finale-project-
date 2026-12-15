# SecureShop SAS — Scénario d'entreprise « Projet Phoenix »

> Cadre réaliste du projet fil rouge. L'entreprise, les personnes et les chiffres sont **fictifs** : ils servent à donner un contexte professionnel aux exercices.
> Version 1.2 — 15/12/2026 (haute disponibilité, ADR-24)

---

## 1. L'entreprise

**SecureShop SAS** est une place de marché française spécialisée dans les accessoires high-tech (claviers, écrans, câbles, périphériques). Fondée il y a huit ans, elle vend à des particuliers et à de petites entreprises.

| Élément | Valeur (fictive) |
|---|---|
| Effectif | 90 personnes (siège à Lyon, équipe support à distance) |
| Clients actifs | 40 000 |
| Volume | environ 15 000 commandes par mois, avec des pics multipliés par 6 pendant le Black Friday |
| Paiement | Délégué à un prestataire de paiement (redirection) : **aucune donnée de carte bancaire n'est stockée** par SecureShop |
| Hébergement actuel | Un monolithe sur deux serveurs dédiés chez un hébergeur classique, administré à la main par une seule personne |
| Données personnelles | Comptes clients, adresses, historique de commandes (soumis au RGPD) |

## 2. Le déclencheur : quatre constats

Un audit interne, lancé après un incident, a remis à la direction quatre constats.

| # | Constat | Impact | Cause racine | Exigence qui en découle |
|---|---|---|---|---|
| 1 | Une attaque par bourrage d'identifiants (credential stuffing) sur `/login` a compromis 312 comptes clients | Notification à la CNIL, perte de confiance, 3 jours de gestion de crise | Aucun WAF, aucun rate limiting, aucune alerte sur les échecs de connexion | CDN et WAF, rate limiting, métrique `LoginFailed` et alerte (modules M3, M4, M5) |
| 2 | Le dernier Black Friday a connu 3 heures d'indisponibilité | Environ 80 000 € de chiffre d'affaires perdu | Pas d'autoscaling, pas de cache, une seule machine | Cache Redis, Kubernetes avec HPA, tests de charge (M4, M5) |
| 3 | L'audit a trouvé un ancien salarié dont les accès étaient encore actifs 5 mois après son départ, et des mots de passe d'administration partagés dans un tableur | Risque d'intrusion et de fuite, impossible de savoir qui a fait quoi | Pas d'annuaire central, comptes partagés, aucun processus de départ | Identité centralisée, MFA, aucun compte partagé, revues d'accès (module identité M0) |
| 4 | L'assureur cyber conditionne le renouvellement de la police à des preuves : MFA partout, journaux d'audit conservés, revues d'accès documentées | Sans renouvellement, risque financier non couvert | Pratiques non formalisées | Traçabilité (CloudTrail), accès privilégiés limités dans le temps, rapports d'audit (M0, M6) |

La direction a lancé le **Projet Phoenix** : reconstruire la plateforme sur AWS, de façon automatisée et sécurisée, avant le prochain Black Friday.

## 3. La mission

Une **squad Phoenix** (les élèves) est mandatée par la direction des systèmes d'information pour livrer la nouvelle plateforme. Le périmètre correspond au projet décrit dans `discription de projet.md`.

**Objectifs mesurables**

- Aucun accès humain à AWS sans passer par l'annuaire central et le MFA.
- Disponibilité visée de 99,5 % par mois pour la boutique. L'architecture de formation supprime la plupart des points uniques de défaillance (ALB devant deux edges en Auto Scaling, une NAT Gateway par zone, trois serveurs k3s : ADR-24), mais il en reste : PostgreSQL en conteneur, épinglé en zone a, et le quorum etcd perdu avec cette zone, dans un seul compte AWS. La squad doit les présenter au comité comme risques résiduels, avec la variante de production (RDS Multi-AZ, trois serveurs k3s sur trois zones ou EKS, un compte par environnement).
- Perte de données maximale visée (RPO) de 15 minutes et temps de rétablissement visé (RTO) de 2 heures pour la base de données, démontrés par un test de restauration.
- Aucune vulnérabilité critique connue au moment d'une mise en production.
- Un déploiement reproductible par code : on peut reconstruire la plateforme sans intervention manuelle.

**Contraintes**

| Contrainte | Conséquence pour la squad |
|---|---|
| RGPD | Minimiser les données, ne rien mettre de personnel dans les logs ni dans le cache, tenir un registre des traitements avec la DPO |
| Assureur cyber | MFA, journaux d'audit conservés 12 mois, revues d'accès trimestrielles |
| Budget | Enveloppe cloud de production plafonnée (fictive : 1 500 € par mois) ; la phase Phoenix tient dans les crédits de l'offre gratuite d'AWS (environ 115 $ pour 200 $ de crédits, activités guidées comprises), à condition de détruire `lab` et `dev` à la fin de chaque séance ; suivi par AWS Budgets (150 $ par mois, 8 $ par jour) |
| Offre gratuite | Pour la phase Phoenix, un seul compte AWS sur l'offre gratuite « Free plan » : pas d'AWS Organizations (son activation fait passer le compte en offre payante), uniquement des services gratuits ou couverts par les crédits (dont l'ALB, les NAT Gateways et ECR depuis l'ADR-24). La séparation par comptes, IAM Identity Center et RDS Multi-AZ font partie de la variante de production présentée au comité |
| Délai | Livraison avant le Black Friday ; gel des changements les deux semaines précédentes |
| Équipe réduite | Tout est automatisé et documenté : la plateforme ne doit pas dépendre d'une seule personne |
| Séparation des environnements | Les attaques et tests de charge ne se font que dans l'environnement `lab`, jamais en production ni sur une cible tierce |

## 4. L'organisation et les personnages

Ces personnages sont les utilisateurs et groupes à créer dans le tenant Microsoft Entra ID (module d'identité). Les adresses prennent la forme `prenom.nom@<tenant>.onmicrosoft.com`.

| Personnage | Poste | Rôle dans le projet | Groupe Entra | Accès AWS |
|---|---|---|---|---|
| Claire Moreau | Directrice des systèmes d'information (DSI) | Sponsor du projet, valide les mises en production | `grp-dsi` | Lecture seule de la facturation et de la conformité |
| Karim Benali | Responsable de la sécurité (RSSI) | Définit la politique d'accès, valide les revues d'accès | `grp-rssi` | Audit de sécurité en lecture sur `lab` et `dev` |
| Nadia Lefèvre | Déléguée à la protection des données (DPO) | Valide les traitements de données personnelles | `grp-dpo` | Aucun |
| Hugo Martin | Responsable plateforme (Platform Engineering) | Pilote Terraform, le socle du compte AWS et l'identité | `grp-platform` | Administration de `lab` ; lecture de `dev`, administration par élévation temporaire |
| Sophie Durand | Responsable développement | Pilote l'API Python et le collecteur Go | `grp-dev` | Écriture dans le `lab`, lecture dans `dev` ; publication des images par le CI uniquement |
| Thomas Petit | Responsable exploitation (SRE) | Pilote Ansible, Nginx, Kubernetes, l'observabilité | `grp-sre` | Exploitation du `lab` et de `dev`, administration des clusters |
| Léa Garcia | Analyste sécurité opérationnelle (SecOps, Blue Team) | Surveille, détecte, corrige | `grp-secops` | Audit de sécurité et lecture des journaux |
| Julien Roux | Agent du support client | Consulte les commandes dans le back-office | `grp-support` | Aucun accès AWS ; rôle `support` dans l'application |
| Cabinet CyberAudit | Auditeur externe (invité) | Audit de configuration et test d'intrusion de fin de projet | `grp-ext-audit` | Audit en lecture seule limité à `lab`, expiré après 14 jours |
| Agence Pixel | Prestataire marketing (invité) | Met à jour le catalogue | `grp-ext-marketing` | Aucun accès AWS ; rôle `catalog-manager` dans l'application |

**Rôles du formateur.** Il joue la DSI et le comité de changement (il valide les promotions vers `dev`), le RSSI (il signe les règles d'engagement) et la DPO (elle pose des questions sur les données personnelles).

**Rôles des élèves.** Chaque binôme est une squad Phoenix. Pour la finale, un binôme joue le **cabinet d'audit externe** face au lab d'un autre binôme, et les rôles s'inversent ensuite.

## 5. Le modèle d'accès cible

Le principe : une seule identité par personne dans Entra ID, des groupes qui reflètent l'organisation, et des droits AWS accordés aux groupes, jamais aux personnes. Entra ID est fédéré au compte AWS par SAML (application « AWS Single-Account Access ») : chaque groupe correspond à un rôle IAM, et aucun utilisateur n'est créé côté AWS. La session porte le nom de la personne, ce qui garde la traçabilité dans CloudTrail.

| Groupe Entra | Rôle IAM | Environnements | Remarque |
|---|---|---|---|
| `grp-platform` | PlatformAdmin | `lab` (administration), `dev` (lecture) | Administration de `dev` par élévation, avec `grp-aws-dev-admin` |
| `grp-aws-dev-admin` | DevAdmin | `dev` | Aucun membre permanent : affectation par le formateur le temps d'une séance (ID-004), puis PIM for Groups pendant l'essai P2 (ID-005) ; session d'une heure au plus |
| `grp-sre` | Operator | `lab`, `dev` | Instances et Session Manager ; pas de droits IAM |
| `grp-dev` | Developer | `lab` (écriture), `dev` (lecture) | Les images arrivent en production par le pipeline, pas à la main |
| `grp-secops` | SecurityAudit | `lab`, `dev` | Lecture des journaux CloudTrail et de la configuration |
| `grp-rssi` | SecurityAudit et gestion des revues d'accès | `lab`, `dev` | |
| `grp-dsi` | BillingView | compte | Lecture de la facturation et des crédits de l'offre gratuite |
| `grp-ext-audit` | SecurityAudit limité à `lab` | `lab` | Invité, accès retiré après 14 jours |

Sans licence Entra ID P1, les rôles s'affectent aux utilisateurs un par un ; pendant l'essai P2, ils s'affectent aux groupes. Le groupe reste la référence de la matrice dans les deux cas.

Règles transverses : aucun utilisateur IAM local, aucune clé d'accès longue durée, accès à la console et à la CLI par SSO, MFA obligatoire, comptes d'urgence « break-glass » (deux, protégés et surveillés) en cas de panne de l'annuaire. Côté AWS, l'utilisateur root sert de compte d'urgence : MFA, aucune clé d'accès, alerte à chaque connexion. Une politique de garde-fous, attachée comme permission boundary à chaque rôle fédéré et au rôle du CI, interdit les régions non autorisées, la désactivation de CloudTrail, la création d'utilisateurs IAM et de clés d'accès, et les services hors offre gratuite.

**Un compte unique pour la phase Phoenix.** Pour tenir dans l'offre gratuite d'AWS, SecureShop SAS regroupe `lab` et `dev` dans un seul compte. Les deux environnements restent isolés : deux VPC sans route entre eux, deux états Terraform, le tag `env` et des droits IAM cloisonnés par ce tag. Cette isolation est plus faible qu'avec deux comptes ; la squad la présente au comité comme risque résiduel. La cible de production est la variante multi-comptes : AWS Organizations avec un compte par environnement, IAM Identity Center avec synchronisation SCIM, et des stratégies de contrôle des services (SCP).

**Dans la formation,** chaque binôme dispose de son propre compte AWS sur l'offre gratuite, qui contient `lab` et `dev`. Les groupes qui donnent accès à AWS sont donc déclinés par binôme (`grp-platform-b01`, `grp-dev-b01`, etc.) et les élèves réels en sont membres, tandis que les personnages fictifs restent des utilisateurs de test.

Dans l'application, trois rôles applicatifs sont portés par Entra ID : `support` (lecture des commandes), `catalog-manager` (création et mise à jour des produits) et `admin`.

## 6. Cycle de vie des identités : quatre scénarios

Chaque scénario est un exercice à rejouer de bout en bout et à prouver par les journaux.

**Arrivée (joiner).** Samir rejoint l'équipe de développement.
1. La DSI demande la création du compte ; Hugo le crée dans Entra ID (par Terraform) avec un mot de passe initial à changer à la première connexion.
2. Samir est ajouté à `grp-dev` ; le rôle Developer de l'application AWS lui est affecté (par le groupe pendant l'essai P2, sinon à son nom). Aucun utilisateur n'est créé dans AWS.
3. Samir enregistre son MFA, se connecte à AWS par le SSO (portail Mes applications) et vérifie qu'il n'ouvre que le rôle Developer, avec une session à son nom dans CloudTrail.

**Mobilité (mover).** Léa quitte la sécurité opérationnelle pour l'équipe plateforme.
1. Elle quitte `grp-secops` et rejoint `grp-platform`.
2. À sa connexion SSO suivante, ses droits AWS changent sans aucune action dans AWS : elle ouvre le rôle PlatformAdmin et plus le rôle SecurityAudit.
3. Une revue d'accès confirme qu'elle n'a gardé aucun droit de son ancien poste.

**Départ (leaver).** Un administrateur quitte l'entreprise.
1. Son compte est désactivé dans Entra ID et ses sessions sont révoquées.
2. Il ne peut plus ouvrir de session SAML vers AWS. Aucun utilisateur n'existe côté AWS : il n'y a rien à supprimer.
3. Point à discuter : les sessions AWS déjà ouvertes durent jusqu'à leur expiration, une heure au plus ; pour une coupure immédiate, on révoque les sessions actives des rôles concernés (« Revoke active sessions »).
4. Le rapport de départ prouve que plus aucune identité ne subsiste (c'est la réponse directe au constat 3).

**Incident.** Une connexion suspecte est détectée sur le compte du RSSI (pays inhabituel, pas de MFA).
1. La politique d'accès conditionnel bloque ou exige un MFA renforcé (pendant l'essai P2 ; la détection de risque relève d'Identity Protection, incluse dans P2).
2. Léa (SecOps) consulte les journaux de connexion Entra et les événements CloudTrail du compte du RSSI.
3. Elle rédige un court rapport d'incident : chronologie, impact, actions correctives.

**Variante avec midPoint (module bonus).** Dans cette variante, le fichier RH devient la source de vérité : une arrivée est une nouvelle ligne du fichier, une mobilité un changement de service, un départ une date de fin. midPoint applique les règles (rôles, groupes) et crée, modifie ou désactive les comptes dans Entra ID, et la fédération SAML applique ces changements à AWS dès la connexion suivante. Chaque trimestre, le RSSI certifie ou retire les accès sensibles dans une campagne de revue, ce qui produit la preuve demandée par l'assureur (constat 4).

## 7. Calendrier du programme Phoenix

Le programme dure **30 jours** : sprint 1 (J1–J7) phases 0 et 1, sprint 2 (J8–J14) phase 2, sprint 3 (J15–J21) phases 3 à 5, sprint 4 (J22–J28) phases 6 et 7, clôture et comité de pilotage les J29–J30. Le détail par ticket est dans le plan de réalisation de `ticket.md`.

| Phase | Module | Équipe porteuse | Livrable attendu par l'entreprise | Tickets |
|---|---|---|---|---|
| 0. Fondations | M0 Identité et accès | Plateforme | Annuaire, SSO SAML vers les rôles IAM du compte AWS, groupes et rôles, MFA, politique d'accès | LAB-001 à LAB-003, ID-001 à ID-008 |
| 1. Socle système | M1 Linux et Git | Exploitation | Serveurs durcis, runbook, audit Lynis | LNX-001 à LNX-004 |
| 2. Infrastructure | M2 Terraform | Plateforme | VPC, serveurs, cluster k3s, états distants, Cloudflare (si domaine), lab jetable | TF-001 à TF-008 |
| 3. Configuration | M3 Ansible et Nginx | Exploitation | Rôles testés, Nginx verrouillé, WAF du lab | ANS-001 à ANS-007 |
| 4. Applications | M4 Python et Go | Développement | API, collecteur, cache Redis, images sûres | APP-001 à APP-008 |
| 5. Orchestration | M5 Kubernetes | Exploitation | Déploiement, Traefik, Redis, isolation réseau | K8S-001 à K8S-008 |
| 6. Industrialisation | M6 CI/CD | Plateforme et Développement | Pipeline avec scans bloquants, déploiement dans un cluster éphémère du CI, promotion contrôlée | CI-001 à CI-004 |
| 7. Recette de sécurité | M6 Red/Blue | SecOps et cabinet d'audit | Rapport d'audit et correctifs | SEC-001 à SEC-004 |
| 8. Clôture | Documentation | Toutes | Runbooks, ADR, comité de pilotage | DOC-001, DOC-002 |
| Bonus | M7 Gouvernance des identités (midPoint) | Plateforme et SecOps | Cycle de vie piloté par le fichier RH, campagne de revue d'accès | MID-001 à MID-006 |

## 8. Qui fait quoi (RACI)

R = réalise · A = approuve · C = consulté · I = informé

| Livrable | DSI | RSSI | DPO | Plateforme | Dév | SRE | SecOps |
|---|---|---|---|---|---|---|---|
| Politique d'accès et groupes | I | A | C | R | I | I | C |
| Socle du compte AWS et identité | I | A | | R | | C | C |
| Infrastructure Terraform | I | C | | R | | C | |
| Configuration des serveurs et Nginx | | C | | C | | R | C |
| API et collecteur | I | C | C | | R | C | C |
| Kubernetes | | C | | C | C | R | C |
| Pipeline CI/CD | I | C | | R | C | C | C |
| Traitement des données personnelles | I | C | A | | R | | |
| Audit et correctifs de sécurité | I | A | | C | R | R | R |
| Mise en production (`dev`) | A | C | | R | C | R | C |

## 9. Gouvernance et gestion du changement

- Tout changement passe par une Pull Request relue ; `main` est protégée.
- **Comité de changement (CAB)** : la promotion vers `dev` exige une approbation manuelle de la DSI (jouée par le formateur), après un `terraform plan` relu.
- **Gel des changements** : simulé avant la recette finale ; aucune modification sauf correctif de sécurité justifié.
- **Revue post-incident** : tout incident (réel ou simulé) donne lieu à un compte rendu sans recherche de coupable : chronologie, cause, correctif, test de non-régression.
- **Preuves** : l'assureur et l'auditeur lisent des preuves, pas des promesses (rapports de scan, journaux, revues d'accès, résultats de test).

## 10. Indicateurs de succès

| Indicateur | Objectif | Comment le prouver |
|---|---|---|
| Accès humains avec MFA via SSO | 100 % | Rapport des connexions Entra ; aucun utilisateur IAM local |
| Départ : accès supprimés | Dès la désactivation dans Entra ID ; sessions AWS déjà ouvertes : une heure au plus | Scénario « leaver » rejoué |
| Vulnérabilités critiques à la mise en production | 0 | Rapports Trivy, Checkov, Semgrep |
| Secrets dans le dépôt | 0 | gitleaks vert |
| Reconstruction du lab | Sans intervention manuelle | `terraform apply` puis smoke tests |
| Disponibilité de la boutique (cible) | 99,5 % par mois | Tableau de bord Grafana |
| RPO et RTO de la base | 15 minutes et 2 heures | Test de restauration chronométré |
| Taux de réussite du cache | Mesuré et commenté | Métriques `cache_hits_total` et `cache_misses_total` |

## 11. Comité de pilotage final

Chaque squad présente pendant 10 minutes à la DSI et au RSSI (joués par le formateur) :

1. L'architecture livrée et les décisions importantes (ADR).
2. Les preuves des indicateurs ci-dessus.
3. Le rapport de l'audit externe subi (constats, corrections, risques résiduels).
4. Le rapport de l'audit réalisé sur le binôme adverse.
5. Les risques restants et le plan d'amélioration.

Le comité décide : **mise en production validée**, **validée avec réserves** ou **refusée**.

## 12. Données de simulation

- Tous les comptes sont fictifs ; ne jamais utiliser de vraies personnes ni de vraies adresses.
- **Aucun mot de passe n'est écrit dans le dépôt ni dans un fichier de données** : les mots de passe initiaux sont générés par Terraform (le fichier d'état en contient une trace, d'où l'importance d'un backend chiffré et privé), à changer à la première connexion.
- Les comptes d'urgence sont créés par le formateur, jamais committés ; leurs identifiants sont conservés hors du dépôt.
- Se connecter en tant que personnage n'est utile que pour deux ou trois d'entre eux (MFA enregistré sur un téléphone de test) ; pour les autres, les droits se vérifient par les affectations de rôles dans l'application Entra « AWS Single-Account Access » et par les journaux (Entra ID, CloudTrail).
- Pour le module midPoint, le fichier RH est un CSV fictif avec les colonnes : identifiant, prénom, nom, service, fonction, responsable, date d'arrivée, date de départ, statut. Les comptes créés portent le suffixe du binôme (`claire.moreau.b03`) ; aucune donnée réelle, aucun mot de passe.
- Prévoir une trentaine d'utilisateurs fictifs répartis dans les groupes de la section 4 pour que les revues d'accès aient de la matière.
