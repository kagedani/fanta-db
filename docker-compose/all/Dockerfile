FROM python:3.11-slim

WORKDIR /app

# Dipendenze di sistema per psycopg2
RUN apt-get update \
    && apt-get install -y --no-install-recommends libpq-dev gcc \
    && rm -rf /var/lib/apt/lists/*

# Dipendenze Python
COPY env.yaml .
RUN pip install --no-cache-dir \
    fastapi==0.111.0 \
    "uvicorn[standard]==0.29.0" \
    pydantic==2.7.1 \
    pydantic-settings==2.2.1 \
    sqlalchemy==2.0.30 \
    sqlalchemy-utils==0.41.2 \
    psycopg2==2.9.9 \
    polars==0.20.20 \
    requests==2.31.0 \
    xlsx2csv==0.8.2 \
    python-multipart==0.0.9

COPY build/ .

EXPOSE 8000
