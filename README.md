# Yacht Advisor

An AI-powered local web app for evaluating and comparing yacht purchase candidates. Ingest documents (PDFs, EPUBs, DOCX, TXT, Markdown, web URLs), complete a structured checklist for each yacht, define use-case profiles (Great America Loop, lake cruising, live-aboard retirement), and let Claude score and rank your candidates.

## Features

- **Document ingestion** — PDF, EPUB, DOCX, TXT, Markdown, and web URLs chunked and stored in ChromaDB for semantic search
- **AI Chat** — RAG-based conversation with citation of source documents
- **Yacht management** — Track candidate yachts with metadata and linked documents
- **Structured checklist** — 370+ inspection items organized into 18 groups; per-yacht pass/fail/N/A responses
- **Use-case profiles** — Named profiles with weighted criteria (range, comfort, budget, etc.)
- **AI Evaluation** — Claude scores each criterion against the knowledge base and checklist responses, producing an overall score with reasoning
- **Comparison view** — Side-by-side ranked table of all evaluated yachts for a profile

## Requirements

- Python 3.12+
- Node.js 18+
- Docker (for PostgreSQL)
- [Task](https://taskfile.dev) (`brew install go-task`)
- An [Anthropic API key](https://console.anthropic.com)

## Quick Start

### 1. Clone and configure secrets

```bash
cp secrets/secrets.example secrets/secrets.env
# Edit secrets/secrets.env and fill in:
#   ANTHROPIC_API_KEY=sk-ant-...
#   DATABASE_URL=postgresql://postgres:postgres@localhost:5432/yacht_advisor
#   CHROMA_PERSIST_PATH=./data/chroma
```

### 2. Install dependencies

```bash
task install
```

### 3. Start the database

```bash
task run:db
# Waits for PostgreSQL to be ready, then:
task db:migrate
task db:seed    # loads the 370+ checklist items
```

### 4. Start the app

```bash
task run
# Starts FastAPI on :8000 and Vite dev server on :5173
# Open http://localhost:5173
```

## Development

### Run all quality checks (required before committing)

```bash
task check         # fmt + lint + type + test (backend)
cd frontend && npm run check   # prettier + eslint + tsc (frontend)
```

### Individual tasks

```bash
task test                  # run pytest
task test:coverage         # pytest with HTML coverage report
task fmt                   # ruff format
task lint                  # ruff check
task type                  # mypy
task db:migration MSG=add_field   # generate Alembic migration
```

### Coverage threshold

Backend: ≥ 85% (currently ~97%)

## Architecture

```
yacht_evaluator/
├── backend/               # FastAPI + Python
│   ├── app/
│   │   ├── ingestion/     # parsers, chunker, ChromaDB vector store
│   │   ├── chat/          # RAG chat service (Claude)
│   │   ├── evaluation/    # per-criterion AI scoring service
│   │   ├── models/        # SQLAlchemy models
│   │   ├── routers/       # FastAPI route handlers
│   │   └── seed.py        # checklist seed data
│   └── tests/
├── frontend/              # React 18 + Vite + TypeScript
│   └── src/
│       ├── collections/   # document collections UI
│       ├── search/        # semantic search UI
│       ├── chat/          # AI chat UI
│       ├── yachts/        # yacht management + checklist + evaluation tabs
│       ├── profiles/      # use-case profile builder
│       └── evaluation/    # comparison table
├── docker-compose.yml     # PostgreSQL 16
├── Taskfile.yml           # all dev tasks
└── secrets/
    └── secrets.example    # copy to secrets.env
```

## Data Flow

1. **Ingest** a document → parsed → chunked (2000 chars, 200 overlap) → embedded in ChromaDB
2. **Chat** → last user message used as RAG query → top-6 chunks injected into system prompt → Claude responds with citations
3. **Evaluate** yacht → per criterion: RAG query + checklist summary → Claude scores 0–10 with reasoning → weighted average → stored in `evaluations` table
4. **Compare** → read latest evaluation per yacht for a profile → ranked table

## Checklist Groups

The 370+ checklist items from the original SQL file are organized into 18 groups:

| Group | Items |
|-------|-------|
| General Info | Seller info, listing details |
| Dimensions & Exterior | LOA, beam, draft, hardware |
| Fit & Finish | Interior quality, woodwork |
| Engines & Transmission | Hours, raw water pump, zincs, belts |
| Safety & Hull | Through-hulls, bilge pumps, fire suppression |
| Propulsion & Steering | Shaft, rudder, bow thruster |
| Electrical — Gen Set | Hours, load test, fuel system |
| Electrical — Batteries | Bank condition, charger, isolation |
| Electrical — Inverter & Shore Power | Inverter, shore cord, GFCI |
| Fresh Water | Tanks, pressure pump, water maker |
| Heads & Plumbing | Holding tank, macerator, through-hulls |
| Appliances & HVAC | Refrigeration, A/C, stove |
| Navigation & Upper Helm | Electronics, radar, autopilot |
| Lower Helm / Pilothouse | Gauges, controls, visibility |
| Aft Deck & Cockpit | Seating, fishing equipment, swim platform |
| Salon & Galley | Settee, entertainment, counters |
| Forward Stateroom | Berth, ventilation, storage |
| Master Suite | Berth, en-suite, hanging locker |
