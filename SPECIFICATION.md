# Yacht Advisor — SPECIFICATION
## AI-Powered Yacht Purchase Evaluation System

**Date**: 2026-03-17
**Status**: Approved
**PRD**: [PRD.md](PRD.md)
**Strategy**: Full path (Interview → PRD → Specification)

---

## Overview

Yacht Advisor is a local-first web application that helps a single user evaluate and compare candidate yachts for purchase. It ingests documents of many formats (PDFs, EPUBs, web pages, specs, insurance quotes, broker listings) into a searchable knowledge base, maintains a structured purchase-evaluation checklist, and uses AI (Claude claude-sonnet-4-6) to score, rank, and explain candidate yachts against user-defined use-case profiles (e.g. Great America Loop, lake cruising, live-aboard retirement).

---

## Requirements Reference

See [PRD.md](PRD.md) for full FR/NFR list. All tasks below trace to requirement IDs.

---

## Architecture

```
┌──────────────────────────────────────────────────────────┐
│                   React Frontend (Vite)                  │
│  Collections │ Chat │ Search │ Checklists │ Evaluation   │
└─────────────────────────┬────────────────────────────────┘
                          │ HTTP / SSE
┌─────────────────────────▼────────────────────────────────┐
│                  FastAPI Backend (Python)                 │
│  /ingest  /chat  /search  /checklist  /evaluate          │
│  /collections  /yachts  /profiles                        │
└──────┬────────────────────────────┬───────────────────────┘
       │                            │
┌──────▼──────┐          ┌──────────▼──────────┐
│  PostgreSQL  │          │  ChromaDB (vector)  │
│  metadata,  │          │  embeddings/chunks  │
│  checklists,│          └──────────┬──────────┘
│  yachts,    │                     │
│  profiles,  │          ┌──────────▼──────────┐
│  evaluations│          │  Anthropic Claude   │
└─────────────┘          │  (claude-sonnet-4-6)│
                         └─────────────────────┘
```

### Key Technology Choices

| Layer | Choice | Rationale |
|-------|--------|-----------|
| Backend | Python 3.12 + FastAPI | Async, typed, strong AI/ML ecosystem |
| Frontend | TypeScript + React 18 + Vite | Modern, fast dev cycle |
| ORM | SQLAlchemy 2.x + Alembic | Typed models, migrations |
| Vector store | ChromaDB (local) | Zero-config, runs in-process |
| Document parsing | PyMuPDF (PDF), ebooklib (EPUB), python-docx (DOCX), httpx + BeautifulSoup (URL) | Format coverage |
| Embeddings | Anthropic claude-3-haiku via API (or sentence-transformers for offline) | Quality + cost balance |
| AI | Anthropic claude-sonnet-4-6 with tool use + streaming | RAG, citations, evaluation |
| Task runner | Taskfile | Standard deft tooling |
| Testing | pytest + pytest-asyncio + httpx | FastAPI testing |

---

## Data Model

```
Collection
  id, name, description, created_at

Document
  id, collection_id (FK), title, source_type (file|url), source_path, format,
  ingested_at, chunk_count, embedding_model

ChecklistGroup
  id, name, sort_order, description

ChecklistItem
  id, group_id (FK), item_number, item_text, active, created_at

Yacht
  id, name, make, model, year, asking_price, location, notes, created_at

YachtDocument
  id, yacht_id (FK), document_id (FK)   -- links a document to a yacht

ChecklistResponse
  id, yacht_id (FK), item_id (FK), response (pass|fail|na|note), notes, updated_at

UseCaseProfile
  id, name, description, criteria (JSONB), created_at
  -- criteria: [{ name, weight, description }, ...]

Evaluation
  id, yacht_id (FK), profile_id (FK), score, summary, detail (JSONB),
  sources (JSONB), created_at
```

---

## Checklist Groups

The following groups are derived from the existing `yacht evaluator.sql` checklist (items 90–1935), reorganized into logical categories:

| # | Group | Item Range | Count |
|---|-------|-----------|-------|
| 1 | General Info | 90–175 | 18 |
| 2 | Dimensions & Exterior | 205–305 | 20 |
| 3 | Engines & Transmission | 310–505 | 39 |
| 4 | Safety & Emergency Equipment | 510–725 (safety subset) | 25 |
| 5 | Anchoring & Docking | 510–625 (docking subset) | 23 |
| 6 | Hull, Props & Thrusters | 725–905 | 36 |
| 7 | Bilge & Ventilation | 815–905 (bilge subset) | 12 |
| 8 | Electrical — Generation & Charging | 910–985 | 15 |
| 9 | Electrical — Shore Power & Distribution | 990–1045 | 11 |
| 10 | Fresh Water System | 1050–1130 | 16 |
| 11 | Heads & Sanitation | 1130–1230 | 20 |
| 12 | Appliances & Entertainment | 1235–1320 | 17 |
| 13 | Upper Helm / Flybridge | 1325–1525 | 40 |
| 14 | Lower Helm / Pilothouse | 1530–1570 | 8 |
| 15 | Aft Deck & Swim Platform | 1575–1615 | 8 |
| 16 | Salon & Interior | 1620–1725 | 21 |
| 17 | Galley | 1730–1825 | 19 |
| 18 | Guest Berth | 1830–1910 | 16 |
| 19 | Master Suite | 1915–1935 | 5 |

**Total: ~373 checklist items** across 19 logical groups.

---

## Implementation Plan

### Phase 1 — Project Scaffold & Infrastructure
*Dependencies: None*

#### 1.1 Repository Structure
- [ ] Initialize git repository with `.gitignore` (Python, Node, secrets/) `(traces: NFR-6, NFR-7)`
- [ ] Create `Taskfile.yml` with tasks: `run`, `check`, `test`, `test:coverage`, `fmt`, `lint`, `build`, `clean`, `db:migrate`, `db:seed` `(traces: NFR-1, NFR-7)`
- [ ] Create `secrets/` directory with `secrets.example` template for `ANTHROPIC_API_KEY` `(traces: NFR-6)`
- [ ] Create `docker-compose.yml` for PostgreSQL (local dev) `(traces: NFR-1)`

#### 1.2 Backend Scaffold
- [ ] Initialize Python project with `pyproject.toml` (Python 3.12, FastAPI, SQLAlchemy, Alembic, ChromaDB, PyMuPDF, ebooklib, python-docx, httpx, BeautifulSoup, pytest) `(traces: FR-14, FR-23)`
- [ ] Create FastAPI app entrypoint with health check endpoint `(traces: FR-22)`
- [ ] Configure Alembic for PostgreSQL migrations `(traces: FR-4, FR-5)`
- [ ] Configure ChromaDB local persistence `(traces: FR-4)`

#### 1.3 Frontend Scaffold
- [ ] Initialize React + Vite + TypeScript project `(traces: FR-22)`
- [ ] Configure Vite proxy to FastAPI backend `(traces: FR-22)`
- [ ] Add base layout: sidebar navigation (Collections, Yachts, Profiles, Search, Chat) `(traces: FR-13, FR-14, FR-20)`

---

### Phase 2 — Database Models & Migrations
*Dependencies: Phase 1*

#### 2.1 SQLAlchemy Models
- [ ] `Collection` model + Alembic migration `(traces: FR-5, FR-6)`
- [ ] `Document` model + migration `(traces: FR-5)`
- [ ] `ChecklistGroup` + `ChecklistItem` models + migration `(traces: FR-9, FR-10)`
- [ ] `Yacht` + `YachtDocument` models + migration `(traces: FR-14, FR-15)`
- [ ] `ChecklistResponse` model + migration `(traces: FR-11)`
- [ ] `UseCaseProfile` model + migration `(traces: FR-13)`
- [ ] `Evaluation` model + migration `(traces: FR-17, FR-18)`

#### 2.2 Seed Data
- [ ] Write seed script to import all 373 checklist items from `yacht evaluator.sql` into `ChecklistGroup` + `ChecklistItem` tables, applying the 19 logical groups `(traces: FR-9, FR-10)`
- [ ] Fix the `CREATE TABLE items` / `INSERT INTO yacht_evaluator` table name mismatch in the seed script `(traces: FR-9)`
- [ ] Add `task db:seed` to Taskfile `(traces: NFR-1)`

---

### Phase 3 — Document Ingestion Pipeline
*Dependencies: Phase 2*

#### 3.1 Parsers
- [ ] PDF parser using PyMuPDF — extract text, preserve page structure `(traces: FR-1, FR-3)`
- [ ] EPUB parser using ebooklib — extract chapters as text `(traces: FR-1, FR-3)`
- [ ] DOCX parser using python-docx `(traces: FR-1, FR-3)`
- [ ] TXT / Markdown parser — plain text with frontmatter stripping `(traces: FR-1, FR-3)`
- [ ] URL ingestion using httpx + BeautifulSoup — fetch, strip boilerplate, extract body text `(traces: FR-2, FR-3)`

#### 3.2 Chunking & Embedding
- [ ] Text chunker: sliding window with configurable size (default 512 tokens) and overlap `(traces: FR-3)`
- [ ] Embedding service: embed chunks via Anthropic API (or sentence-transformers fallback) `(traces: FR-4)`
- [ ] Store embeddings + chunk metadata in ChromaDB `(traces: FR-4)`
- [ ] Store document metadata in PostgreSQL `(traces: FR-5)`

#### 3.3 Ingest API
- [ ] `POST /ingest/file` — multipart upload, detect format, parse, chunk, embed `(traces: FR-1, FR-3, FR-4)`
- [ ] `POST /ingest/url` — accept URL, fetch content, parse, chunk, embed `(traces: FR-2, FR-3, FR-4)`
- [ ] Background task queue for large files (FastAPI BackgroundTasks) `(traces: NFR-2)`
- [ ] Ingestion status endpoint `GET /ingest/{doc_id}/status` `(traces: NFR-2)`

#### 3.4 Frontend — Ingest UI
- [ ] Document upload component (drag-and-drop + file picker) `(traces: FR-1, US-1)`
- [ ] URL ingestion form `(traces: FR-2, US-1)`
- [ ] Ingestion progress indicator `(traces: NFR-2)`

---

### Phase 4 — Collections Management
*Dependencies: Phase 3*

#### 4.1 Collections API
- [ ] `GET /collections` — list all `(traces: FR-6)`
- [ ] `POST /collections` — create `(traces: FR-6)`
- [ ] `PUT /collections/{id}` — rename `(traces: FR-6)`
- [ ] `DELETE /collections/{id}` — delete (cascade documents) `(traces: FR-6)`
- [ ] `POST /collections/{id}/documents` — add document to collection `(traces: FR-7)`
- [ ] `DELETE /collections/{id}/documents/{doc_id}` — remove document `(traces: FR-7)`

#### 4.2 Frontend — Collections UI
- [ ] Collections sidebar with create/rename/delete `(traces: FR-6, US-2)`
- [ ] Collection detail view: document list with metadata `(traces: FR-7, US-2)`
- [ ] Document detail panel: title, source, ingestion date, chunk count `(traces: FR-5)`

---

### Phase 5 — Semantic Search
*Dependencies: Phase 3*

#### 5.1 Search API
- [ ] `POST /search` — accept query + optional collection_id, run vector search in ChromaDB, return ranked chunks with source references `(traces: FR-8, FR-11)`
- [ ] Result hydration: join with PostgreSQL for document titles and URLs `(traces: FR-5, FR-8)`

#### 5.2 Frontend — Search UI
- [ ] Search bar with collection scope selector `(traces: FR-8, US-10)`
- [ ] Ranked results list with source citations (document title, page/chunk reference) `(traces: FR-8, FR-19)`

---

### Phase 6 — AI Chat & Summarization
*Dependencies: Phase 5*

#### 6.1 Chat API
- [ ] `POST /chat` — accept message + collection_id, run RAG (retrieve top-k chunks), stream Claude response via SSE `(traces: FR-16, FR-20)`
- [ ] Citation injection: include source chunk references in streamed response `(traces: FR-19)`
- [ ] Chat history stored in session (in-memory or PostgreSQL) `(traces: FR-20)`

#### 6.2 Summarization & Extraction API
- [ ] `POST /documents/{id}/summarize` — on-demand summary via Claude `(traces: FR-21, US-4)`
- [ ] `POST /documents/{id}/extract` — structured extraction with user-provided field list `(traces: FR-21, US-5)`

#### 6.3 Frontend — Chat UI
- [ ] Chat interface with message history and streaming responses `(traces: FR-20, US-3)`
- [ ] Source citation display (expandable chunk previews) `(traces: FR-19)`
- [ ] Summarize / Extract buttons on document detail panel `(traces: FR-21, US-4, US-5)`

---

### Phase 7 — Yacht & Profile Management
*Dependencies: Phase 2*

#### 7.1 Yacht API
- [ ] `GET /yachts` — list all candidate yachts `(traces: FR-14)`
- [ ] `POST /yachts` — add candidate yacht with metadata `(traces: FR-14, US-4)`
- [ ] `PUT /yachts/{id}` — update details `(traces: FR-14)`
- [ ] `DELETE /yachts/{id}` `(traces: FR-14)`
- [ ] `POST /yachts/{id}/documents` — link documents to yacht `(traces: FR-15, US-4)`

#### 7.2 Use-Case Profile API
- [ ] `GET /profiles` — list profiles `(traces: FR-13)`
- [ ] `POST /profiles` — create profile with criteria weights `(traces: FR-13, US-3)`
- [ ] `PUT /profiles/{id}` — update `(traces: FR-13)`
- [ ] `DELETE /profiles/{id}` `(traces: FR-13)`

#### 7.3 Frontend — Yacht & Profile UI
- [ ] Yacht list view with add/edit/delete `(traces: FR-14, US-4)`
- [ ] Yacht detail view: metadata, linked documents, linked checklists, evaluations `(traces: FR-14, FR-15)`
- [ ] Profile builder: name, description, criteria with weight sliders `(traces: FR-13, US-3)`

---

### Phase 8 — Checklist System
*Dependencies: Phase 7*

#### 8.1 Checklist API
- [ ] `GET /checklist/groups` — all groups with items `(traces: FR-10)`
- [ ] `GET /checklists/{yacht_id}` — responses for a yacht `(traces: FR-11, US-7)`
- [ ] `PUT /checklists/{yacht_id}/items/{item_id}` — save response (pass/fail/na + notes) `(traces: FR-11)`
- [ ] `GET /checklists/{yacht_id}/export` — export checklist as PDF or JSON `(traces: FR-11)`

#### 8.2 Frontend — Checklist UI
- [ ] Grouped checklist view for a yacht: accordion by group, each item has response selector + notes `(traces: FR-10, FR-11, US-7)`
- [ ] Checklist progress bar (items responded / total) `(traces: FR-11)`
- [ ] Export button (PDF) `(traces: FR-11)`

---

### Phase 9 — AI Evaluation Engine
*Dependencies: Phase 6, Phase 7, Phase 8*

#### 9.1 Evaluation API
- [ ] `POST /evaluate/{yacht_id}/profile/{profile_id}` — run full evaluation `(traces: FR-17, US-5)`
  - Retrieve yacht's linked documents + checklist responses
  - Run RAG queries for each weighted criterion against knowledge base
  - Prompt Claude to score each criterion with reasoning and source citations
  - Aggregate into overall score + summary
  - Store result in `Evaluation` table
- [ ] `GET /evaluate/compare?profile_id={id}` — ranked comparison of all yachts for a profile `(traces: FR-18, US-6, US-7)`
- [ ] Comparative collection query: `POST /chat/compare` — natural language comparative question scoped to a collection `(traces: FR-12, US-7)`

#### 9.2 Frontend — Evaluation UI
- [ ] Evaluation trigger: "Evaluate this yacht against profile" button on yacht detail view `(traces: FR-17, US-5)`
- [ ] Evaluation result view: criteria scores with reasoning and source citations `(traces: FR-17, FR-19, US-5)`
- [ ] Comparison table: all candidate yachts ranked by profile score, with per-criterion breakdown `(traces: FR-18, US-6)`

---

### Phase 10 — Polish, Testing & Launch Readiness
*Dependencies: All phases*

#### 10.1 Testing
- [ ] Unit tests for all parsers (PDF, EPUB, DOCX, TXT, URL) `(traces: NFR-5)`
- [ ] Unit tests for chunker and embedding service `(traces: NFR-5)`
- [ ] Integration tests for all API endpoints using httpx TestClient `(traces: NFR-5)`
- [ ] Integration tests for evaluation engine (mocked Claude responses) `(traces: NFR-5, FR-17)`
- [ ] Test coverage check: `task test:coverage` must reach ≥85% `(traces: NFR-5)`

#### 10.2 Quality & Dev Experience
- [ ] `task check` runs: ruff format, ruff lint, mypy, pytest `(traces: NFR-7)`
- [ ] ESLint + Prettier for frontend `(traces: NFR-7)`
- [ ] `.env.example` and startup instructions in README `(traces: NFR-1, NFR-6)`
- [ ] `task run` starts PostgreSQL (via Docker), ChromaDB, FastAPI, and Vite dev server `(traces: NFR-1)`

#### 10.3 Performance
- [ ] Confirm ingestion completes within 30s for 50MB PDF `(traces: NFR-2)`
- [ ] Confirm semantic search returns within 2s for 10k chunks `(traces: NFR-4)`
- [ ] Confirm AI chat streaming begins within 3s `(traces: NFR-3)`

---

## Testing Strategy

| Layer | Framework | Scope |
|-------|-----------|-------|
| Backend unit | pytest | Parsers, chunker, embedding service, models |
| Backend integration | pytest + httpx TestClient | All API routes, DB interactions |
| AI evaluation | pytest + mock | Evaluation engine with mocked Claude |
| Frontend | Vitest + React Testing Library | Components, hooks |
| E2E (optional) | Playwright | Critical user flows |

All backend tests run via `task test`. Coverage enforced at ≥85% via `task test:coverage`.

---

## Deployment

**Local development (primary target):**
```bash
cp secrets.example secrets/secrets.env   # Add ANTHROPIC_API_KEY
task run                                  # Starts all services
```

Services started by `task run`:
- PostgreSQL (Docker)
- ChromaDB (in-process with FastAPI)
- FastAPI backend on `localhost:8000`
- Vite dev server on `localhost:5173`

**Environment variables** (in `secrets/secrets.env`):
```
ANTHROPIC_API_KEY=sk-ant-...
DATABASE_URL=postgresql://localhost:5432/yacht_advisor
CHROMA_PERSIST_PATH=./data/chroma
```

---

## Phase Dependencies Summary

```
Phase 1 (Scaffold)
  └── Phase 2 (DB Models)
        ├── Phase 3 (Ingestion)
        │     ├── Phase 4 (Collections)
        │     └── Phase 5 (Search)
        │           └── Phase 6 (Chat & Summarization)
        │                 └── Phase 9 (Evaluation Engine)
        ├── Phase 7 (Yacht & Profiles)
        │     ├── Phase 8 (Checklist)
        │     └── Phase 9 (Evaluation Engine)
        └── Phase 10 (Polish & Testing) ← depends on all
```

Phases 3–8 can be developed largely in parallel once Phase 2 is complete.

---

**Generated by**: deft-setup skill (Full path)
**Date**: 2026-03-17
