#!/usr/bin/env bash
# Canaries of the blocking scans (CI-002): proves, at every run, that the thresholds really
# block. A scan that never fails proves nothing: its configuration may be broken.
#
#   1. A fake secret, generated here at run time (never committed), must make gitleaks fail
#      with the rules of the repository (.gitleaks.toml); a clean file must pass.
#   2. An old public image with known critical CVEs must make Trivy fail with the policy of
#      the images job (security/trivy-image.yaml). The image is only scanned, never run.
#   3. A Dockerfile that runs as root must make Checkov fail with security/checkov.yaml.
#      Checkov 3.4.15 exits with 0 when it crashes: this canary detects a silent failure.
#
# Exit code 1 of a scanner means "findings": the gate blocked. Any other non-zero code means
# the tool did not run (pull, network, configuration): the canary fails, it never passes.
#
# Usage: tests/security/gates.sh   (GITLEAKS_IMAGE and TRIVY_IMAGE select the containers;
#        without GITLEAKS_IMAGE, the local gitleaks binary is used)
set -euo pipefail

TRIVY_IMAGE=${TRIVY_IMAGE:-aquasec/trivy:0.77.0@sha256:6c905f47039ccead7e05e9c452b9a880e02d5a410d7eb6b70fa71fd9f7f54a36}
CHECKOV_IMAGE=${CHECKOV_IMAGE:-bridgecrew/checkov:3.4.15@sha256:acd111fb24e3d81856817aa2fbd113f39f0d40fcc895fb7670e5421731a053bc}
# Debian 10.0 (2019), pinned by digest: 17 critical CVEs measured on 14/12/2026.
VULNERABLE_IMAGE=debian:10.0-slim@sha256:6571c4636d0bb4e4eb0f14f557f8ba9b104fd194dc19241a564d3c3661ea5c30
REPO=$(git rev-parse --show-toplevel)
WORK=$(mktemp -d)
# Cleanup must never change the verdict: an explicit exit 1 above keeps its code.
trap 'rm -rf "$WORK" 2>/dev/null || true' EXIT

gitleaks_dir() {
  local dir=$1
  if [ -n "${GITLEAKS_IMAGE:-}" ]; then
    docker run --rm -v "$dir:/scan:ro" -v "$REPO/.gitleaks.toml:/cfg/.gitleaks.toml:ro" \
      "$GITLEAKS_IMAGE" dir /scan --config /cfg/.gitleaks.toml --redact --no-banner
  else
    gitleaks dir "$dir" --config "$REPO/.gitleaks.toml" --redact --no-banner
  fi
}

# Runs as the calling user, so the CVE database it downloads can be deleted afterwards.
trivy_image() {
  docker run --rm -u "$(id -u):$(id -g)" -v "$REPO/security:/cfg:ro" \
    -v "${TRIVY_CACHE:-$WORK/trivy-cache}:/cache" \
    "$TRIVY_IMAGE" image --config /cfg/trivy-image.yaml --cache-dir /cache --quiet "$1"
}

checkov_dir() {
  docker run --rm -v "$1:/scan:ro" -v "$REPO/security:/cfg:ro" -w /scan \
    "$CHECKOV_IMAGE" --config-file /cfg/checkov.yaml -d .
}

# Runs a scan that must block: success only on exit code 1.
expect_blocked() {
  local name=$1
  shift
  local rc=0
  "$@" >"$WORK/output" 2>&1 || rc=$?
  case $rc in
    1) echo "OK: $name blocked (exit 1)" ;;
    0) cat "$WORK/output" >&2; echo "FAIL: $name was NOT blocked" >&2; exit 1 ;;
    *) cat "$WORK/output" >&2; echo "FAIL: $name did not run (exit $rc)" >&2; exit 1 ;;
  esac
}

# Runs a scan that must pass: the gate does not block everything.
expect_passed() {
  local name=$1
  shift
  if "$@" >"$WORK/output" 2>&1; then
    echo "OK: $name passed"
  else
    cat "$WORK/output" >&2
    echo "FAIL: $name was blocked, the gate blocks clean content too" >&2
    exit 1
  fi
}

mkdir -p "$WORK/secret" "$WORK/clean" "$WORK/trivy-cache" "$WORK/dockerfile"
# 32 random characters: a valid-looking key that belongs to no one.
key=$(head -c 64 /dev/urandom | base64 | tr -dc 'A-Za-z0-9' | head -c 32)
printf 'secureshop_api_key = "%s"\n' "$key" >"$WORK/secret/canary.env"
printf 'secureshop_api_url = "https://api.example.test"\n' >"$WORK/clean/settings.env"

expect_blocked "gitleaks, fake secret" gitleaks_dir "$WORK/secret"
expect_passed "gitleaks, clean file" gitleaks_dir "$WORK/clean"
expect_blocked "Trivy, image with critical CVEs" trivy_image "$VULNERABLE_IMAGE"
# No USER instruction: the container would run as root (CKV_DOCKER_3, among others).
printf 'FROM debian:13-slim\nCMD ["sleep", "infinity"]\n' >"$WORK/dockerfile/Dockerfile"
expect_blocked "Checkov, Dockerfile running as root" checkov_dir "$WORK/dockerfile"

echo "PASS: the blocking scans block"
