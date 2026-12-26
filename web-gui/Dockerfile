# ---------- Stage 1: Plate-CLI bauen (Node.js + esbuild) ----------
# Vendor-Kopie von niklaswa/license-plate-generator (PolyForm Noncommercial
# 1.0.0, siehe third_party/license-plate-generator/VENDOR.md). Das Bundle
# externalisiert @napi-rs/canvas; die Runtime-Stage bringt die nativen
# Binaries aus demselben npm-Install mit (architekturkorrekt je Build).
# Node 24 (aktuelle LTS) — Stage 1 baut nur das Plate-CLI-Bundle; die
# Runtime-Stage bekommt ihr Node-Runtime separat per apk nodejs.
FROM node:24-alpine AS platebuild
WORKDIR /plate
COPY third_party/license-plate-generator/package.json ./
RUN npm install --no-audit --no-fund
COPY third_party/license-plate-generator/ ./
RUN node cli/build.mjs && npm prune --omit=dev

# ---------- Stage 2: Runtime (Python + Node-Runtime fuer die Plate-CLI) ----------
FROM python:3.12-alpine

ARG BUILD_VERSION=1.0.0
WORKDIR /app

# Nur die Node-Runtime (das CLI-Bundle kommt aus Stage 1); der Connector
# selbst bleibt reines Python ohne externe Abhaengigkeiten.
RUN apk add --no-cache nodejs

# Bugfix: requirements.txt fehlte im bisherigen Build-Kontext (pip-Lauf
# haette am fehlenden File scheitern muessen).
COPY requirements.txt .
COPY app.py auth.py .
COPY templates/ templates/
COPY static/ static/
COPY VERSION .
COPY --from=platebuild /plate/out-cli /opt/plate-cli
COPY --from=platebuild /plate/node_modules /opt/plate-cli/node_modules
# PolyForm NC §Notices: jede Kopie des Plate-CLI muss die Lizenzbedingungen
# samt Required Notice (Wagner) mitliefern — auch im Image.
COPY third_party/license-plate-generator/LICENSE /opt/plate-cli/LICENSE

RUN pip install --no-cache-dir -r requirements.txt

EXPOSE 8091

CMD ["python", "app.py"]