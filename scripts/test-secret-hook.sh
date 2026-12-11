#!/usr/bin/env bash
# Preuve de LAB-001 : le hook pre-commit refuse un commit qui contient un secret.
# Le jeton est généré au hasard dans un clone temporaire de la branche courante : rien n'est écrit dans le dépôt.
# Les clés d'exemple de la documentation AWS ne conviennent pas : gitleaks les ignore volontairement.
# Usage : scripts/test-secret-hook.sh (pre-commit doit être installé). Code de sortie 1 si le commit passe.
set -euo pipefail

command -v pre-commit >/dev/null || { echo "pre-commit est absent : voir le README" >&2; exit 2; }

repo_root=$(git rev-parse --show-toplevel)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

git clone --quiet --no-hardlinks "$repo_root" "$tmp/clone"
cd "$tmp/clone"
pre-commit install --install-hooks >/dev/null

# Jeton au format d'un jeton d'accès personnel GitHub, tiré au hasard : il n'ouvre aucun accès.
token="ghp_$(python3 -c 'import secrets, string; a = string.ascii_letters + string.digits; print("".join(secrets.choice(a) for _ in range(36)))')"
printf 'github_token = "%s"\n' "$token" > settings.txt
git add settings.txt

if git -c user.name=test -c user.email=test@example.invalid commit --quiet -m "test: secret factice"; then
  echo "ÉCHEC : le commit contenant un secret factice a été accepté" >&2
  exit 1
fi
echo "OK : le hook a refusé le commit contenant un secret factice"
