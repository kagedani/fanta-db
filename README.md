# Fanta-db

![GitHub repo size](https://img.shields.io/github/repo-size/kagedani/fanta-db)
![GitHub contributors](https://img.shields.io/github/contributors/kagedani/fanta-db)
![GitHub stars](https://img.shields.io/github/stars/kagedani/fanta-db?style=social)
![GitHub forks](https://img.shields.io/github/forks/kagedani/fanta-db?style=social)

Applicazione per la storicizzazione e la navigazione delle statistiche di Serie A per il fantacalcio italiano.

Scarica automaticamente i dati delle ultime stagioni da [fantacalcio.it](https://www.fantacalcio.it), li persiste in PostgreSQL ed espone una REST API FastAPI con un frontend Angular per la consultazione.

---

## Architettura

```
┌─────────────────┐     HTTP      ┌──────────────────┐     SQL      ┌──────────────┐
│  Frontend        │ ──────────── │   FastAPI (API)   │ ──────────── │  PostgreSQL  │
│  Angular + nginx │   /api/*     │   port 8000       │              │  port 5432   │
│  port 80         │              └──────────────────┘              └──────────────┘
└─────────────────┘
        │
        └── nginx proxy: /api/* → fanta-api:8000
```

**Stack:**
- **Frontend:** Angular 17+ · Angular Material · Signals · nginx
- **Backend:** Python 3.11 · FastAPI · SQLAlchemy 2.0 · Pydantic v2
- **Database:** PostgreSQL 15
- **Infrastruttura:** Docker · Docker Compose

---

## Prerequisiti

- [Docker](https://www.docker.com/) e [Docker Compose](https://docs.docker.com/compose/) (per esecuzione containerizzata)
- [Python 3.11](https://www.python.org/) e [Conda/Miniconda](https://docs.conda.io/en/latest/) (per sviluppo locale)
- Un account su [fantacalcio.it](https://www.fantacalcio.it) per scaricare i dati

---

## Setup rapido (Docker Compose)

### 1. Clona il repository

```bash
git clone https://github.com/kagedani/fanta-db.git
cd fanta-db
```

### 2. Configura le variabili d'ambiente

```bash
cp .env.example .env
```

Modifica `.env` con i tuoi valori:

```dotenv
FANTA_USERNAME=tuo_username_fantacalcio
FANTA_PSW=tua_password_fantacalcio
API_KEY_PRIVATE=una-chiave-segreta-robusta
DB_USER=fanta_db_username
DB_PASSWORD=fanta_db_password
```

### 3. Avvia lo stack completo

```bash
cd docker-compose/all
docker compose up -d
```

Dopo l'avvio sono disponibili:

| Servizio | URL |
|---------|-----|
| Frontend Angular | http://localhost |
| API REST (docs Swagger) | http://localhost:8000/docs |
| API REST (docs ReDoc) | http://localhost:8000/redoc |
| PostgreSQL | localhost:5432 |

### 4. Importa i dati

Con tutto in esecuzione, avvia l'import di tutte le stagioni tramite l'endpoint privato:

```bash
curl -X POST http://localhost:8000/api/private/import/all \
  -H "X-API-Key: <tua-API_KEY_PRIVATE>"
```

Oppure importa una singola stagione (senza autenticazione):

```bash
curl -X POST http://localhost:8000/api/public/import/season/2425
```

> L'import avviene in background. Controlla i log con `docker logs dc-fanta-api -f`.

---

## Avvio solo del database

Per sviluppo locale, puoi avviare solo PostgreSQL:

```bash
cd docker-compose/database
docker compose up -d
```

---

## Sviluppo locale (senza Docker)

### Setup ambiente Python

```bash
conda env create -f env.yaml -n fanta-db
conda activate fanta-db
```

### Avvia l'API

Con il database già in esecuzione (Docker o locale):

```bash
cd build
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

La Swagger UI è disponibile su http://localhost:8000/docs.

---

## Eseguire i test

I test usano SQLite in-memory — non è necessaria alcuna connessione al database.

```bash
cd build
pytest
```

Output verbose con dettaglio per ogni test:

```bash
pytest -v
```

Esegui solo una categoria di test:

```bash
pytest tests/test_player_service.py     # unit test sui service
pytest tests/test_formation_service.py  # logica formazioni
pytest tests/test_routers_players.py    # endpoint /players
pytest tests/test_routers_seasons.py    # endpoint /seasons e /formations
pytest tests/test_routers_import.py     # endpoint import + auth
pytest tests/test_import_service.py     # ETL con mock esterni
```

---

## API — Endpoint principali

### Pubblici (nessuna autenticazione)

| Metodo | Path | Descrizione |
|--------|------|-------------|
| `GET` | `/api/public/players` | Lista giocatori (filtri: season, role, team, name) |
| `GET` | `/api/public/players/{id}` | Storico giocatore su tutte le stagioni |
| `GET` | `/api/public/seasons` | Stagioni disponibili con conteggio giocatori |
| `GET` | `/api/public/seasons/{season}/rankings` | Classifica per stagione e ruolo |
| `GET` | `/api/public/seasons/{season}/teams` | Squadre presenti in una stagione |
| `GET` | `/api/public/seasons/{season}/formations` | Formazione ideale (parametro: `module`) |
| `POST` | `/api/public/import/season/{season}` | Avvia import di una singola stagione |
| `GET` | `/health` | Health check |

**Moduli tattici disponibili:** `4-4-2`, `4-3-3`, `3-5-2`, `3-4-3`, `5-3-2`, `4-5-1`, `5-4-1`, `4-2-3-1`

**Stagioni disponibili:** `2021`, `2122`, `2223`, `2324`, `2425`

### Privati (richiede header `X-API-Key`)

| Metodo | Path | Descrizione |
|--------|------|-------------|
| `POST` | `/api/private/import/all` | Avvia import di tutte le stagioni |

---

## Struttura del progetto

```
fanta-db/
├── build/                      # Applicazione Python
│   ├── pytest.ini
│   ├── app/                    # FastAPI
│   │   ├── main.py             # App entry point, CORS, lifespan
│   │   ├── config.py           # Configurazione (Pydantic Settings)
│   │   ├── database.py         # Engine SQLAlchemy
│   │   ├── dependencies.py     # get_db, require_api_key
│   │   ├── models/             # ORM SQLAlchemy 2.0
│   │   ├── schemas/            # Pydantic v2 request/response
│   │   ├── routers/
│   │   │   ├── public/         # Endpoint senza autenticazione
│   │   │   └── private/        # Endpoint protetti da API key
│   │   ├── services/           # Logica business (player, formation, import ETL)
│   │   └── utils/              # HTTP client, conversione Excel, logging
│   ├── files/                  # Excel scaricati durante l'import (runtime)
│   └── tests/                  # Test suite (pytest + SQLite in-memory)
├── frontend/                   # Angular (in sviluppo)
│   ├── Dockerfile              # Multi-stage build + nginx
│   └── nginx.conf              # Reverse proxy verso API
├── docker-compose/
│   ├── all/                    # Stack completo (DB + API + FE)
│   │   ├── docker-compose.yaml
│   │   └── Dockerfile          # Immagine FastAPI
│   └── database/               # Solo PostgreSQL
│       └── docker-compose.yaml
├── env.yaml                    # Dipendenze Conda
└── .env.example                # Template variabili d'ambiente
```

---

## Variabili d'ambiente

| Variabile | Default | Descrizione |
|-----------|---------|-------------|
| `DB_HOST` | `localhost` | Host PostgreSQL |
| `DB_PORT` | `5432` | Porta PostgreSQL |
| `DB_USER` | `fanta_db_username` | Utente PostgreSQL |
| `DB_PASSWORD` | `fanta_db_password` | Password PostgreSQL |
| `FANTA_USERNAME` | — | Username fantacalcio.it |
| `FANTA_PSW` | — | Password fantacalcio.it |
| `API_KEY_PRIVATE` | `change-me-in-production` | Chiave per endpoint privati |
| `CORS_ORIGINS` | `["http://localhost:4200"]` | Origini CORS ammesse |

---

## Roadmap

- [x] ETL pipeline — import stagioni da fantacalcio.it
- [x] REST API FastAPI con endpoint pubblici e privati
- [x] Formazioni ideali per modulo tattico
- [x] Docker Compose stack completo
- [x] Test suite (unit + integrazione)
- [ ] Frontend Angular

---

## Contribuire

1. Fork del repository
2. Crea un branch: `git checkout -b feat/nome-feature`
3. Commit delle modifiche: `git commit -m 'feat: descrizione'`
4. Push: `git push origin feat/nome-feature`
5. Apri una Pull Request

---

## Contatti

**Daniele Uboldi** — daniele.uboldi.job@gmail.com

## Licenza

[MIT License](https://choosealicense.com/licenses/mit/)
