# ── Stage 1: build Angular ──────────────────────────────────────────────────
FROM node:20-alpine AS builder

WORKDIR /app

# Installa dipendenze prima di copiare i sorgenti (layer cache)
COPY package.json package-lock.json ./
RUN npm ci

# Copia sorgenti e build produzione
COPY . .
RUN npm run build -- --configuration production

# ── Stage 2: serve con nginx ─────────────────────────────────────────────────
FROM nginx:1.27-alpine

# Rimuove la config di default nginx
RUN rm /etc/nginx/conf.d/default.conf

# Copia la config custom e i file buildati
COPY nginx.conf /etc/nginx/conf.d/fanta.conf
COPY --from=builder /app/dist/fanta-fe/browser /usr/share/nginx/html

EXPOSE 80
