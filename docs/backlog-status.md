# Suivi du backlog

Généré le 10/12/2026 à partir de [ticket.md](projet/ticket.md), qui reste la référence pour le contenu des tickets. Seule la colonne « Statut » se met à jour ici.

Titres et dépendances mis à jour le 12/12/2026 selon l'[ADR-23](adr/ADR-23-offre-gratuite.md). Titres de TF-004, TF-008, ANS-007 et CI-003 et dépendance ID-004 de CI-003 mis à jour le 15/12/2026 selon l'[ADR-24](adr/ADR-24-haute-disponibilite.md).

**Statuts :** `à faire` · `en cours` · `à vérifier` (code prêt, preuves attendues du formateur) · `terminé` (chaque critère a sa preuve).

**Repères :** 🔒 ticket du formateur (l'agent n'exécute rien) · ⭐ bonus midPoint, hors des 30 jours.

| Ticket | Titre | Sprint | Priorité | Points | Dépendances | Réalisé par | Statut |
|---|---|---|---|---|---|---|---|
| LAB-001 | Mettre en place le dépôt Git et les règles de branches | 1 | P0 | 2 | — | Binôme | terminé |
| LAB-002 | Construire le lab AWS et préparer le poste de travail | 1 | P0 | 5 | LAB-001, LAB-003, ID-004 | Binôme | à faire |
| LAB-003 | Prendre en main le compte AWS (offre gratuite) | 1 | P0 | 3 | ID-001, ID-003, ID-004 | Binôme | à faire |
| LAB-004 | Clôture : destruction, nettoyage et révocation des accès | Clôture | P0 | 2 | DOC-003 | Binôme | à faire |
| 🔒 ID-001 | Socle du compte AWS : offre gratuite, état Terraform, CloudTrail et garde-fous | Avant J1 | P0 | 3 | — | Formateur | à faire |
| ID-002 | Tenant Entra ID : utilisateurs et groupes en Terraform | 1 | P0 | 5 | ID-001 | Binôme par Pull Request, appliqué par le formateur | à faire |
| 🔒 ID-003 | Fédération SAML d'Entra ID vers les rôles IAM du compte | J1 | P0 | 5 | ID-001, ID-002 | Formateur | à faire |
| ID-004 | Rôles IAM fédérés, garde-fous et accès sans clé permanente | 1 | P0 | 5 | ID-003 | Binôme par Pull Request, appliqué par le formateur | à faire |
| ID-005 | MFA, accès conditionnel et accès privilégié temporaire | 2 | P1 | 5 | ID-003 | Formateur (accès conditionnel), binôme (PIM et tests) | à faire |
| ID-006 | Cycle de vie des identités et revues d'accès | 2 | P1 | 3 | ID-004 | Binôme | à faire |
| ID-007 | Kubernetes : connexion SSO (OIDC) et RBAC par groupes | 4 | P1 | 3 | ID-003, K8S-005 | Binôme | à faire |
| ID-008 | Back-office : SSO Entra ID et rôles applicatifs | 3 | P1 | 3 | ID-003, APP-002 | Binôme | à faire |
| LNX-001 | Créer des utilisateurs et configurer sudo | 1 | P0 | 2 | LAB-002 | Binôme | à faire |
| LNX-002 | Durcir SSH | 1 | P0 | 3 | LNX-001 | Binôme | à faire |
| LNX-003 | Configurer le pare-feu et les services | 1 | P0 | 3 | LNX-001 | Binôme | à faire |
| LNX-004 | Journaux, sauvegarde et premier audit Lynis | 2 | P0 | 5 | LNX-002, LNX-003 | Binôme | à faire |
| TF-001 | Configurer le backend d'état distant | 2 | P0 | 3 | LAB-003 | Binôme | à faire |
| TF-002 | Module réseau (VPC) | 2 | P0 | 5 | TF-001 | Binôme | à faire |
| TF-003 | Security groups en moindre privilège | 2 | P0 | 3 | TF-002 | Binôme | à faire |
| TF-004 | Module compute (bastion, ALB et edges en Auto Scaling) | 2 | P0 | 3 | TF-003 | Binôme | à faire |
| TF-005 | Module données : PostgreSQL en conteneur et module RDS optionnel | 2 | P0 | 5 | TF-002, TF-003 | Binôme | à faire |
| TF-006 | Cluster k3s sur EC2 et tests IaC | 2 | P0 | 5 | TF-002, TF-003, TF-004 | Binôme | à faire |
| TF-007 | Module Cloudflare (DNS, TLS, WAF, cache) | 4 | P1 | 5 | TF-001, TF-003, TF-004 | Binôme | à faire |
| TF-008 | Environnement lab : isolation, destruction obligatoire et arrêt automatique | 2 | P0 | 5 | TF-002, TF-004, TF-006 | Binôme | à faire |
| ANS-001 | Inventaire et playbook de base | 3 | P0 | 2 | LAB-002, TF-008 | Binôme | à faire |
| ANS-002 | Rôle `hardening` | 3 | P0 | 5 | ANS-001, LNX-004 | Binôme | à faire |
| ANS-003 | Rôles `fail2ban` et `auditd` | 3 | P0 | 5 | ANS-002 | Binôme | à faire |
| ANS-004 | Rôle `nginx` (reverse proxy) | 3 | P0 | 5 | ANS-002, TF-006 | Binôme | à faire |
| ANS-005 | Tests Molecule et testinfra | 3 | P0 | 5 | ANS-002, ANS-008, ANS-003, ANS-004 | Binôme | à faire |
| ANS-006 | Audit de conformité avant/après | 3 | P1 | 1 | ANS-002, ANS-008 | Binôme | à faire |
| ANS-007 | Verrouillage de l'origine sur l'ALB, IP réelle derrière Cloudflare et WAF sur le lab | 3 | P1 | 5 | ANS-004 | Binôme | à faire |
| ANS-008 | Rôle `hardening` : pare-feu, noyau, mises à jour et services | 3 | P0 | 3 | ANS-002 | Binôme | à faire |
| APP-001 | API FastAPI : authentification | 1 | P0 | 5 | — | Binôme | à vérifier (tests verts en local et en CI ; lab à venir avec K8S-001, décision D4) |
| APP-002 | API FastAPI : catalogue et commandes | 2 | P0 | 5 | APP-001 | Binôme | à vérifier (tests verts en local et en CI ; lab à venir avec K8S-001, décision D4) |
| APP-003 | API : sondes de santé et métriques | 2 | P1 | 2 | APP-002 | Binôme | à vérifier (tests verts en local et en CI ; `curl` de `/metrics` à travers l'edge du lab après K8S-003) |
| APP-004 | Service Go `collector` | 1 | P0 | 5 | — | Binôme | à vérifier (tests verts en local et en CI ; lab à venir avec K8S-001, décision D4) |
| APP-005 | Émission d'événements par l'API | 2 | P1 | 3 | APP-001, APP-004 | Binôme | à vérifier (critères prouvés en local et en CI avec la vraie image du collecteur ; lab à venir avec K8S-001, décision D4) |
| APP-006 | Dockerfiles sécurisés | 3 | P0 | 5 | APP-002, APP-004 | Binôme | à vérifier (critères prouvés en local et en CI : Hadolint, Trivy, test de fumée non root ; lab à venir avec K8S-001, décision D4) |
| APP-007 | Analyse statique et tests de charge | 4 | P1 | 3 | APP-006 | Binôme | à faire |
| APP-008 | Cache Redis dans l'API | 3 | P1 | 5 | APP-002, APP-003 | Binôme | à vérifier (critères prouvés en local et en CI sur un Redis en conteneur ; lab à venir avec K8S-008, décision D4) |
| K8S-001 | Namespace, Deployments et Services | 3 | P0 | 5 | APP-006, TF-008 | Binôme | à faire |
| K8S-002 | Configuration et secrets | 3 | P0 | 3 | K8S-001 | Binôme | à faire |
| K8S-003 | Ingress avec Traefik | 3 | P0 | 3 | K8S-001 | Binôme | à faire |
| K8S-004 | NetworkPolicies | 4 | P0 | 5 | K8S-001, K8S-003 | Binôme | à faire |
| K8S-005 | RBAC et Pod Security | 3 | P1 | 5 | K8S-001 | Binôme | à faire |
| K8S-006 | Autoscaling et observabilité | 4 | P1 | 5 | APP-003, APP-004, K8S-001 | Binôme | à faire |
| K8S-007 | Audit du cluster et politiques d'admission | 4 | P1 | 3 | K8S-005 | Binôme | à faire |
| K8S-008 | Redis en conteneur | 4 | P1 | 3 | K8S-002, K8S-004 | Binôme | à faire |
| CI-001 | Pipeline de qualité et de tests | 2 | P0 | 5 | LAB-001 | Binôme | terminé |
| CI-002 | Scans de sécurité bloquants | 3 | P0 | 5 | CI-001 | Binôme | terminé |
| CI-003 | Build, publication sur ECR et déploiement dans un cluster éphémère du CI | 4 | P0 | 5 | CI-002, K8S-002, K8S-003, ID-004 | Binôme | à faire |
| CI-004 | Promotion vers AWS dev | 4 | P1 | 3 | CI-003, ID-004, TF-006, TF-008 | Binôme | à faire |
| SEC-001 | Modèle de menaces | 1 | P0 | 3 | LAB-001 | Binôme | en cours (version 1 livrée, version 2 après SEC-002) |
| SEC-002 | Attaque du lab d'un autre binôme (Red Team) | 4 | P0 | 8 | SEC-001, CI-003, K8S-004, ANS-003 | Binôme | à faire |
| SEC-003 | Correction des failles (Blue Team) et rapport | 4 | P0 | 4 | SEC-002 | Binôme | à faire |
| SEC-004 | Tests WAF, cache et origine sur le lab | 4 | P1 | 3 | ANS-007, APP-008, K8S-008 | Binôme | à faire |
| DOC-001 | README et runbooks | Clôture | P0 | 3 | LAB-001 | Binôme | à faire |
| DOC-002 | Architecture Decision Records | Clôture | P1 | 2 | LAB-001 | Binôme | à faire |
| DOC-003 | Comité de pilotage : présentation finale | Clôture | P0 | 2 | SEC-003, DOC-001 | Binôme | à faire |
| ⭐ MID-001 | Déployer et sécuriser midPoint (démonstration du formateur) | Hors sprint | P2 | 3 | ID-001, ID-004 | Formateur (démonstration) | à faire |
| ⭐ MID-002 | Source de vérité RH : import du fichier CSV et modèle d'organisation | Hors sprint | P2 | 3 | MID-001, ID-002 | Formateur (démonstration) | à faire |
| ⭐ MID-003 | Connecteur Entra ID (Microsoft Graph) | Hors sprint | P2 | 5 | MID-002 | Formateur (démonstration) | à faire |
| ⭐ MID-004 | Modèle de rôles et cycle de vie piloté par le fichier RH | Hors sprint | P2 | 5 | MID-003, ID-004 | Formateur (démonstration) | à faire |
| ⭐ MID-005 | Campagne de certification (revue d'accès) avec midPoint | Hors sprint | P2 | 3 | MID-004 | Formateur (démonstration) | à faire |
| ⭐ MID-006 | Sécuriser le compte de service d'identité et superviser midPoint | Hors sprint | P2 | 3 | MID-003 | Formateur (démonstration) | à faire |

**Totaux :** 65 tickets ; 230 points hors bonus, dont 222 pour les binômes (160 en P0, 62 en P1) ; 22 points de bonus.
