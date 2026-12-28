# Build from prepare.py output root: docker build -f products-host-stage/Dockerfile .
FROM node:24-bookworm-slim AS node-deps
WORKDIR /deps
COPY products-stage/agentproof/package*.json ./
RUN npm ci --omit=dev
FROM python:3.12-slim-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends libstdc++6 libatomic1 ca-certificates && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY products-host-stage/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt
COPY products-stage ./products-stage
COPY controlplane-db-stage ./controlplane-db-stage
COPY products-host-stage ./products-host-stage
COPY --from=node-deps /deps/node_modules ./products-stage/agentproof/node_modules
# Node 24 runtime from official Node image; Debian/glibc compatible, not Alpine binary.
COPY --from=node:24-bookworm-slim /usr/local/bin/node /usr/local/bin/node
RUN useradd --create-home --uid 10001 sandbox
USER sandbox
ENV PORT=8080 BIND=0.0.0.0 PYTHONDONTWRITEBYTECODE=1
EXPOSE 8080
CMD ["python","products-host-stage/gateway.py"]
