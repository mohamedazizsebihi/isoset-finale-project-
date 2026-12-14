# Image of the SecureShop API (APP-006).
# Two stages: dependencies are installed with uv in "build"; the final image only receives
# the ready virtual environment and the code, without uv, compilers or caches.
# Every base image is pinned by digest: the same bytes at every build (no "latest").

FROM ghcr.io/astral-sh/uv:0.13.15@sha256:9e1afff0fa28872489c48436636abdb8b81f1a7cb4ad2052e73cb28b834f0027 AS uv

FROM python:3.12.16-slim-trixie@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016 AS build
COPY --from=uv /uv /usr/local/bin/uv
# Bytecode compiled now, so the read-only container never needs to write it; the Python
# of the image is used (no download), and the environment goes to /opt/venv.
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/opt/venv
WORKDIR /src
COPY pyproject.toml uv.lock .python-version ./
# --locked: exactly the versions of uv.lock, reviewed in pull request; --no-dev: no pytest,
# ruff or testcontainers in production.
RUN uv sync --locked --no-dev --no-cache

FROM python:3.12.16-slim-trixie@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
# pip is useless at run time (nothing is installed in a running container) and is a common
# source of CVEs: it is removed. The fixed numeric UID lets Kubernetes check
# runAsNonRoot (K8S-001); the user has no shell and no home directory.
RUN python -m pip uninstall --yes --quiet pip \
    && groupadd --system --gid 10001 api \
    && useradd --system --uid 10001 --gid api --no-create-home --shell /usr/sbin/nologin api
COPY --from=build /opt/venv /opt/venv
WORKDIR /app
# Code owned by root and read-only for the api user: a compromised process cannot modify it.
COPY alembic.ini ./
COPY migrations ./migrations
COPY app ./app
ENV PATH=/opt/venv/bin:$PATH \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
USER 10001:10001
# Kubernetes ignores HEALTHCHECK: liveness and readiness probes (K8S-001) do this job.
# checkov:skip=CKV_DOCKER_2:Kubernetes probes replace HEALTHCHECK, which Kubernetes ignores
# 8000: API (published by the Service), 9000: Prometheus metrics (never by the ingress).
EXPOSE 8000 9000
# One process per pod (see README); --no-server-header hides the server name and version.
# The migrations (K8S-001 Job) use the same image: command "alembic upgrade head".
ENTRYPOINT ["uvicorn", "app.main:app", "--no-server-header"]
CMD ["--host", "0.0.0.0", "--port", "8000"]
