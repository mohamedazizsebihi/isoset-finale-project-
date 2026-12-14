#!/usr/bin/env bash
# Smoke test of the two images (APP-006), run locally and in CI. Everything stays on this
# machine: a private Docker network, a throwaway PostgreSQL, ports bound to 127.0.0.1.
#
# The containers run as they will in Kubernetes (K8S-001): read-only root filesystem, every
# Linux capability dropped, no privilege escalation. The test proves that:
#   - each process runs with a non-zero UID (acceptance criterion "non-root");
#   - the API image runs the Alembic migrations (future K8S-001 Job) and serves requests;
#   - the collector accepts an event; neither image needs to write to its filesystem.
#
# Usage: tests/images/smoke.sh <api image> <collector image>
set -euo pipefail

API_IMAGE=${1:?api image}
COLLECTOR_IMAGE=${2:?collector image}
POSTGRES_IMAGE=postgres:18.7-alpine3.25
RUN_ID=smoke-$$
NETWORK=$RUN_ID
# Generated for this run only: no test secret is stored in the repository.
JWT_SECRET=$(head -c 48 /dev/urandom | base64 | tr -d '\n')
DB_URL="postgresql+psycopg://postgres@$RUN_ID-db:5432/postgres"
HARDENED=(--read-only --cap-drop ALL --security-opt no-new-privileges)

cleanup() {
  docker rm -f "$RUN_ID-db" "$RUN_ID-api" "$RUN_ID-collector" >/dev/null 2>&1 || true
  docker network rm "$NETWORK" >/dev/null 2>&1 || true
}
trap cleanup EXIT

fail() {
  echo "FAIL: $*" >&2
  docker logs "$RUN_ID-api" 2>&1 | tail -20 >&2 || true
  exit 1
}

wait_for() {
  local url=$1
  for _ in $(seq 1 30); do
    curl -fsS -o /dev/null "$url" 2>/dev/null && return 0
    sleep 1
  done
  fail "$url never answered"
}

uid_of() {
  # UID of the container's main process, read by the Docker engine: works without a shell
  # in the image (the collector is distroless).
  docker top "$1" -o pid,uid | awk 'NR == 2 { print $2 }'
}

docker network create "$NETWORK" >/dev/null
docker run -d --name "$RUN_ID-db" --network "$NETWORK" \
  -e POSTGRES_HOST_AUTH_METHOD=trust "$POSTGRES_IMAGE" >/dev/null
for _ in $(seq 1 30); do
  docker exec "$RUN_ID-db" pg_isready -U postgres -q 2>/dev/null && break
  sleep 1
done

echo "--- migrations, from the API image"
docker run --rm --network "$NETWORK" "${HARDENED[@]}" \
  -e SECURESHOP_DATABASE_URL="$DB_URL" -e SECURESHOP_JWT_SECRET="$JWT_SECRET" \
  --entrypoint alembic "$API_IMAGE" upgrade head

echo "--- API"
docker run -d --name "$RUN_ID-api" --network "$NETWORK" "${HARDENED[@]}" \
  -p 127.0.0.1::8000 -p 127.0.0.1::9000 \
  -e SECURESHOP_DATABASE_URL="$DB_URL" -e SECURESHOP_JWT_SECRET="$JWT_SECRET" \
  "$API_IMAGE" >/dev/null
API=$(docker port "$RUN_ID-api" 8000/tcp | head -1)
METRICS=$(docker port "$RUN_ID-api" 9000/tcp | head -1)
wait_for "http://$API/readyz"

api_uid=$(uid_of "$RUN_ID-api")
[ "$api_uid" != "0" ] || fail "the API runs as root"
echo "API process UID: $api_uid"

status=$(curl -sS -o /dev/null -w '%{http_code}' "http://$API/products")
[ "$status" = "200" ] || fail "GET /products answered $status"
if curl -sS -D - -o /dev/null "http://$API/healthz" | grep -qi '^server:'; then
  fail "the API reveals its server name (Server header)"
fi
curl -fsS "http://$METRICS/metrics" | grep -q '^api_db_up 1.0' || fail "api_db_up is not 1"
echo "API OK: /products 200, no Server header, metrics on 9000, database reached"

echo "--- collector"
docker run -d --name "$RUN_ID-collector" "${HARDENED[@]}" -p 127.0.0.1::8081 \
  "$COLLECTOR_IMAGE" >/dev/null
COLLECTOR=$(docker port "$RUN_ID-collector" 8081/tcp | head -1)
wait_for "http://$COLLECTOR/healthz"

collector_uid=$(uid_of "$RUN_ID-collector")
[ "$collector_uid" != "0" ] || fail "the collector runs as root"
echo "collector process UID: $collector_uid"

status=$(curl -sS -o /dev/null -w '%{http_code}' -H 'Content-Type: application/json' \
  -d '{"type":"LoginFailed","occurred_at":"2026-12-14T10:00:00Z"}' "http://$COLLECTOR/events")
[ "$status" = "202" ] || fail "POST /events answered $status"
echo "collector OK: event accepted"

echo "PASS: both images run as non-root, read-only, without capabilities"
