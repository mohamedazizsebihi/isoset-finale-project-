# Image of the Go collector (APP-006).
# Stage "build" compiles a static binary; the final image is distroless "static": no shell,
# no package manager, no libc, only the binary and CA certificates. Base images pinned by
# digest: the same bytes at every build (no "latest").

FROM golang:1.27.5-trixie@sha256:0927a69e8e51ee2a7c8a9eebd81faf0dc9b363f3192a7e84f8c9b41635565f3c AS build
WORKDIR /src
# Dependencies first: this layer stays cached while only the code changes. go mod verify
# checks them against go.sum.
COPY go.mod go.sum ./
RUN go mod download && go mod verify
COPY cmd ./cmd
COPY internal ./internal
# CGO_ENABLED=0: static binary, needs no libc; -trimpath: no local paths in the binary;
# -s -w: no debug symbols (smaller image).
ARG TARGETARCH=amd64
RUN CGO_ENABLED=0 GOOS=linux GOARCH=${TARGETARCH} \
    go build -trimpath -ldflags="-s -w" -o /out/collector ./cmd/collector

FROM gcr.io/distroless/static-debian13:nonroot@sha256:8ce6dd87e9823c5b48dcfb2c8604714ccb351ce59607327bcc4957448da279b5
COPY --from=build /out/collector /collector
# 65532 is the "nonroot" user of distroless; numeric, so Kubernetes can check runAsNonRoot.
USER 65532:65532
# Kubernetes ignores HEALTHCHECK: liveness and readiness probes (K8S-001) do this job.
# checkov:skip=CKV_DOCKER_2:Kubernetes probes replace HEALTHCHECK, which Kubernetes ignores
EXPOSE 8081
ENTRYPOINT ["/collector"]
