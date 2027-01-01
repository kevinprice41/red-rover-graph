#!/bin/sh
# Build the graph image and deploy projector, runtime, and gateway on the local cluster.
set -eu

ROOT="$(CDPATH= cd -- "$(dirname "$0")/.." && pwd)"
IMAGE="${IMAGE:-red-rover/graph:local}"

docker build -f "$ROOT/docker/Dockerfile" -t "$IMAGE" "$ROOT"
kubectl apply -k "$ROOT/deploy/local"
# The local tag does not change, so rebuilt image layers stay unused until the pods restart.
kubectl -n foundations rollout restart deployment/projector deployment/semantic-runtime deployment/semantic-gateway
kubectl -n foundations rollout status deployment/projector --timeout=180s
kubectl -n foundations rollout status deployment/semantic-runtime --timeout=180s
kubectl -n foundations rollout status deployment/semantic-gateway --timeout=180s
