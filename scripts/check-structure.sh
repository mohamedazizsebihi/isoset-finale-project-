#!/usr/bin/env bash
# Preuve de LAB-001 : l'arborescence du dépôt est conforme à la section 10 de la description du projet.
# Usage : scripts/check-structure.sh (depuis n'importe quel dossier du dépôt). Code de sortie 1 si un élément manque.
set -euo pipefail

cd "$(git rev-parse --show-toplevel)"

dirs=(
  infra/terraform/modules/network infra/terraform/modules/compute infra/terraform/modules/data
  infra/terraform/modules/registry infra/terraform/modules/k8s infra/terraform/modules/iam
  infra/terraform/modules/cloudflare
  infra/terraform/envs/lab infra/terraform/envs/dev infra/terraform/envs/registry
  ansible/inventories ansible/playbooks ansible/molecule
  ansible/roles/hardening ansible/roles/nginx ansible/roles/fail2ban ansible/roles/auditd
  apps/api-python apps/collector-go apps/frontend-next
  k8s/base k8s/overlays/lab k8s/overlays/dev
  security tests/load tests/e2e tests/k8s
  .github/workflows docs scripts
)
files=(
  README.md AGENTS.md .gitignore .gitattributes .pre-commit-config.yaml .gitleaks.toml
  .github/workflows/repo-checks.yml .github/pull_request_template.md
)

missing=0
for d in "${dirs[@]}"; do
  [[ -d "$d" ]] || { echo "dossier manquant : $d"; missing=1; }
done
for f in "${files[@]}"; do
  [[ -f "$f" ]] || { echo "fichier manquant : $f"; missing=1; }
done

if [[ "$missing" -eq 0 ]]; then
  echo "OK : ${#dirs[@]} dossiers et ${#files[@]} fichiers attendus sont présents"
fi
exit "$missing"
