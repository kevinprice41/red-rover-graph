# syntax=docker/dockerfile:1.7
FROM python:3.12-slim-bookworm AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    LISTEN_HOST=0.0.0.0 \
    LISTEN_PORT=8080

# Debian slim already has nobody at 65534. Keep that uid so the local and
# GitOps runAsUser values stay valid.
RUN getent passwd 65534 >/dev/null || useradd --system --uid 65534 --home /app --shell /usr/sbin/nologin graph

WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
COPY examples ./examples

RUN pip install --no-cache-dir .

USER 65534:65534
EXPOSE 8080

# Override the process with projector, runtime, gateway, or rebuild.
ENTRYPOINT ["python", "-m", "redrover_graph"]
CMD ["gateway"]
