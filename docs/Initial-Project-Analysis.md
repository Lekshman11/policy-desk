# PolicyDesk — Initial Project Analysis & Starting Documentation

This document captures the starting-stage understanding of **PolicyDesk** before Day 1 implementation begins. It serves as a baseline reference covering the project's purpose, architecture, technology stack, folder structure, database schema, security controls, workflow, and key terminology.

---

## 1. Project Overview

**PolicyDesk** is a multi-tenant internal company policy Q&A and helpdesk web application ([README.md](file:///d:/Winter%20Training/policydesk/README.md), [docs/PRD.md](file:///d:/Winter%20Training/policydesk/docs/PRD.md)).

- Signed-in staff members ask questions about company rules (such as leave, passwords, travel, on-call, or vendor payments) and receive short answers **with citations** pointing to the exact document title and section.
- Users only receive answers from documents their organization (`tenant_id`) and department/role allow them to read.
- When an answer is not available in readable documents—or when a user wants help from IT/HR/Finance—an AI **helpdesk assistant** can look up documents/tickets and draft a support ticket, which is created **only after the user explicitly confirms**.
- PolicyDesk works completely offline out of the box (using built-in offline stand-ins for the LLM and embeddings) or with real AI providers (Google Gemini or OpenAI-compatible APIs).

---

## 2. Project Idea

Instead of fine-tuning an AI model on company documents—which makes access control difficult and causes knowledge to go stale—PolicyDesk uses **Retrieval-Augmented Generation (RAG)**:

1. Policy documents are split into section-based **chunks** and stored in SQLite along with vector embeddings.
2. When a user asks a question, the database filters chunks **first** by the user's `tenant_id` and allowed departments.
3. Hybrid search (keyword + vector similarity) selects the best matching allowed passages.
4. Only those passages are sent to the AI model inside untrusted `<source>` tags, and output guardrails verify that every returned answer cites real sources before it is shown to the user.

---

## 3. Project Objective

The objective of building and studying PolicyDesk over the 26-day schedule is to deliver a secure, reliable, testable, and observable AI application that demonstrates:

- **Strict Access Control:** Multi-tenant (`tenant_id`) and department-level isolation enforced on the server before ranking or caching.
- **Safe AI Engineering:** PII masking, prompt-injection detection, tag escaping, canary leak checks, citation enforcement, human-in-the-loop ticket confirmation, token budgets, caching, retries, and circuit breakers.
- **Classic ML + LLM Synergy:** Pairing an LLM-based Q&A/agent workflow with a fast, deterministic `scikit-learn` ticket triage model.
- **Production Discipline:** Clean modular-monolith architecture, repeatable SQLite migrations, a background job worker, automated tests linked to PRD requirements, quality checks (`ruff`, `mypy`, `pytest`), privacy export/erasure, and tamper-evident audit logging.

---

## 4. Purpose (Problems Solved)

As outlined in [docs/MRD.md](file:///d:/Winter%20Training/policydesk/docs/MRD.md):

| User Group | Pain Today | How PolicyDesk Helps |
| --- | --- | --- |
| **Employee** | Wastes time searching long policy files or messaging HR/IT for routine rules. | Returns short, consistent answers with exact document & section citations. |
| **Support Agent** | Answers the same repeat questions daily; receives poorly routed tickets. | Deflects policy questions to self-service and automatically routes tickets to queues. |
| **Administrator** | Lacks visibility into who asked what, AI costs, quality, and document changes. | Provides an Operations dashboard, monthly token/cost budgets, and an audit log. |

---

## 5. Real-World Applications

- **Corporate HR, IT & Finance Helpdesks:** Self-service Q&A for leave rules, password policies, travel reimbursements, and department-restricted controls (e.g., vendor payment approval limits restricted to Finance).
- **Multi-Tenant SaaS Knowledge Portals:** Organizations sharing one application deployment while keeping documents, tickets, interactions, and audit logs strictly isolated per `tenant_id`.
- **Regulated Internal Assistants:** Environments requiring PII redaction before external LLM calls, explicit human approval before creating records, and user data export/erasure rights.

---

## 6. Target Users & Roles

Roles are defined in [app/domain.py](file:///d:/Winter%20Training/policydesk/app/domain.py) (`ROLES = ("employee", "support", "admin")`) and [docs/PRD.md](file:///d:/Winter%20Training/policydesk/docs/PRD.md):

1. **Employee (`employee`):**
   - Asks policy questions (reads `general` documents plus their assigned departments).
   - Rates answers (`+1` / `-1`).
   - Uses the helpdesk assistant and views **only their own** tickets.
   - Downloads or erases their personal data.
2. **Support Agent (`support`):**
   - Has employee capabilities, plus views **all tickets** across their organization (`tenant_id`).
3. **Administrator (`admin`):**
   - Reads documents across **all departments** in their organization.
   - Adds/updates policy documents directly or enqueues background ingestion jobs.
   - Views the Operations dashboard (`/api/admin/ops`) and the tamper-evident audit log (`/api/admin/audit`).
4. **External AI Assistants via MCP:**
   - Connects read-only through [app/mcp_server.py](file:///d:/Winter%20Training/policydesk/app/mcp_server.py) acting as one configured user (`MCP_USER_EMAIL`), preserving that user's access permissions.

---

## 7. Core Features

Mapped from `FR-01` through `FR-15` and non-functional requirements in [docs/PRD.md](file:///d:/Winter%20Training/policydesk/docs/PRD.md):

1. **Authentication & Session Security ([app/security.py](file:///d:/Winter%20Training/policydesk/app/security.py), [app/api/auth.py](file:///d:/Winter%20Training/policydesk/app/api/auth.py)):**
   - Salted `scrypt` password hashing (`N=2^14, r=8, p=1`), constant-time verification, and dummy-hash checking for unknown emails.
   - Account lockout for 15 minutes after 5 failed sign-ins, plus per-IP login rate limiting.
   - Signed HS256 JWT stored in an `HttpOnly`, `SameSite=Strict` cookie (`session`) expiring after 30 minutes.
2. **Tenant & Department Access Control ([app/repo.py](file:///d:/Winter%20Training/policydesk/app/repo.py)):**
   - Every business query filters by `tenant_id`.
   - Document chunks are filtered by `general` + user's departments (or all departments for `admin`) **before** search ranking or caching.
3. **Hybrid RAG Search & Cited Answers ([app/retrieval.py](file:///d:/Winter%20Training/policydesk/app/retrieval.py), [app/rag.py](file:///d:/Winter%20Training/policydesk/app/rag.py)):**
   - Combines **BM25** keyword ranking and **vector cosine similarity** using **Reciprocal Rank Fusion (RRF)**.
   - Relevance gate skips the LLM and returns `"not_found"` when no allowed chunks match.
   - Falls back to `"degraded"` mode (showing top passages + citations) if the AI provider fails or the monthly token budget is exhausted.
4. **Safety Guardrails & Privacy Masking ([app/guardrails.py](file:///d:/Winter%20Training/policydesk/app/guardrails.py), [app/privacy.py](file:///d:/Winter%20Training/policydesk/app/privacy.py)):**
   - Masks emails, PANs, 12-digit ID numbers, and Indian phone numbers (`[EMAIL]`, `[PAN]`, `[ID_NUMBER]`, `[PHONE]`) before storage or model calls.
   - Blocks prompt-injection phrases in questions and excludes poisoned document chunks.
   - Escapes `<` and `>` in untrusted data, injects a hidden `canary` token into the system prompt, and rejects answers that leak the canary, contain links/HTML, or lack valid `[n]` citations.
5. **Helpdesk Agent with Human Approval ([app/agent.py](file:///d:/Winter%20Training/policydesk/app/agent.py)):**
   - Restricted to 3 tools: `search_documents` (read), `list_my_tickets` (read), and `create_ticket` (write).
   - Capped at 4 steps, 6,000 tokens per run, and repeated-call detection.
   - Calling `create_ticket` returns a `needs_approval` response with a one-time, 5-minute confirmation token (`pending_actions` table); the ticket is created only when the user confirms.
6. **ML Ticket Triage & Idempotent Tickets ([app/ml/triage.py](file:///d:/Winter%20Training/policydesk/app/ml/triage.py), [app/tickets.py](file:///d:/Winter%20Training/policydesk/app/tickets.py)):**
   - Character n-gram `TfidfVectorizer` + `LogisticRegression` pipeline (`scikit-learn`) trained on `data/tickets.csv` and evaluated on `data/tickets_holdout.csv`.
   - Verifies SHA-256 hash in `model_card.json` before loading `triage.joblib`; routes low-confidence predictions (`< 0.40`) to `needs_review`.
   - Enforces `idempotency_key` uniqueness so duplicate submissions create only one ticket.
7. **Background Jobs & Worker ([app/jobs.py](file:///d:/Winter%20Training/policydesk/app/jobs.py), [app/worker.py](file:///d:/Winter%20Training/policydesk/app/worker.py)):**
   - Deduplicated SQLite job queue with `queued`/`running`/`done`/`dead` states, exponential backoff retries (max 3 attempts), and stale-lock recovery (300 seconds).
8. **Privacy Rights, Retention & Tamper-Evident Audit Log ([app/retention.py](file:///d:/Winter%20Training/policydesk/app/retention.py), [app/api/privacy.py](file:///d:/Winter%20Training/policydesk/app/api/privacy.py)):**
   - Users can export their profile/questions/feedback/tickets as JSON (`GET /api/me/data`) and erase question/ticket text (`DELETE /api/me/data`, keeping token totals intact).
   - Scheduled purge script erases question text older than retention window (`scripts/purge.py`).
   - `audit_log` stores a SHA-256 hash chain (`prev_hash` -> `hash`) verifiable by admins.
9. **Observability & Health ([app/api/health.py](file:///d:/Winter%20Training/policydesk/app/api/health.py), [app/api/ops.py](file:///d:/Winter%20Training/policydesk/app/api/ops.py)):**
   - `/healthz` (liveness), `/readyz` (DB readiness), `/metrics` (Prometheus text format gated by `METRICS_TOKEN`), and `/api/admin/ops` (24h answer counts, p95 latency, monthly tokens/cost, feedback counts, job counts, circuit breaker state, and audit chain check).
10. **Read-Only MCP Server ([app/mcp_server.py](file:///d:/Winter%20Training/policydesk/app/mcp_server.py)):**
    - Exposes `search_documents` and `list_my_tickets` tools over `stdio`.

---

## 8. Technology Stack

| Layer | Technologies & Versions | Purpose |
| --- | --- | --- |
| **Backend Language** | Python `3.13` | Core application, services, ML, scripts, tests |
| **Web Framework & ASGI** | `starlette==1.7.0`, `uvicorn==0.54.0` | Routing, middleware, static serving, ASGI server |
| **Validation & Settings** | `pydantic==2.13.5`, `python-dotenv==1.2.3` | Strict request/tool schema validation, `.env` loading |
| **Auth & HTTP Client** | `PyJWT==2.15.0`, `requests==2.34.2` | JWT session tokens, external LLM/embedding HTTP calls |
| **Database** | SQLite (`sqlite3`, WAL mode) | Relational storage, vector JSON, job queue, audit log |
| **Machine Learning** | `scikit-learn==1.9.1`, `joblib` | Ticket routing classifier (`TfidfVectorizer` + `LogisticRegression`) |
| **AI Providers** | `OfflineModel`, `GeminiModel`, `OpenAICompatibleModel`, `HashingEmbedder`, `GeminiEmbedder` | Pluggable chat & embedding providers |
| **MCP** | `mcp==2.3.0` | Model Context Protocol stdio server |
| **Frontend** | `react==19.2.8`, `react-dom==19.2.8`, `typescript==6.0.3`, `esbuild==0.28.2` | Single-page UI bundled into `web/dist/` |
| **Testing & QA** | `pytest==9.1.1`, `httpx2==2.13.1`, `ruff==0.16.9`, `mypy==2.3.1` | Unit/API/E2E tests, linting, formatting, static typing |
| **Ops & Deployment** | Docker, `docker-compose.yml`, `render.yaml`, Prometheus, GitHub Actions | Containerization, monitoring, CI pipeline |

---

## 9. Project Architecture

PolicyDesk uses a **Modular Monolith with Ports and Adapters (Hexagonal Architecture)** plus one background worker ([docs/architecture.md](file:///d:/Winter%20Training/policydesk/docs/architecture.md), `AGENTS.md`):

```mermaid
flowchart LR
  Browser["Browser (React + TS)"] -->|HTTPS JSON + Cookie| WebApp["Starlette Web App (app/main.py)"]
  WebApp --> Services["Services Wiring (app/services.py)"]
  Services --> DB[("SQLite (WAL)")]
  Worker["Background Worker (app/worker.py)"] --> DB
  Services --> LLM["ChatModel Port (Offline / Gemini / OpenAI)"]
  Services --> Emb["Embedder Port (Hashing / Gemini)"]
  WebApp --> ML["Ticket Triage Model (triage.joblib)"]
  MCP["MCP Server (app/mcp_server.py)"] --> Services
  Prom["Prometheus"] -->|/metrics| WebApp
```

### Architectural Rules (from `AGENTS.md`)
- `app/domain.py` and `app/ports.py` import **nothing** from web (`starlette`) or database (`sqlite3`) code.
- Services receive dependencies via constructors; `app/services.py` (`build_services`) and factories are the composition root.
- SQL queries always use `?` parameter binding and filter business queries by `tenant_id`.

---

## 10. Folder Structure

| Path | Responsibility |
| --- | --- |
| `app/` | Main Python backend package |
| `app/domain.py`, `app/ports.py` | Pure domain dataclasses (`User`, `Chunk`, `Hit`, `Answer`, `Citation`, `Completion`), custom errors (`AppError` subclasses), and `Protocol` interfaces (`ChatModel`, `Embedder`) |
| `app/config.py`, `app/services.py`, `app/main.py` | Environment config (`load_settings`), dependency wiring (`build_services`), Starlette factory (`create_app`), and `Gateway` middleware |
| `app/db.py`, `app/repo.py`, `app/migrations/` | SQLite connection/transaction context manager, migration runner (`001_init.sql`), tenant-safe SQL queries, and audit hash chain |
| `app/rag.py`, `app/retrieval.py`, `app/chunking.py`, `app/embeddings.py`, `app/ingest.py`, `app/text.py` | Document parsing/chunking, embeddings, hybrid BM25+vector search, and RAG orchestration |
| `app/providers.py`, `app/resilience.py`, `app/cache.py`, `app/cost.py`, `app/ratelimit.py` | Model/embedder adapters, retry with backoff, circuit breaker, thread-safe TTL cache, token cost/budget tracking, and rate limiter |
| `app/security.py`, `app/privacy.py`, `app/guardrails.py`, `app/retention.py` | Password hashing, JWT sessions, PII masking, prompt-injection & answer checks, data export/erasure |
| `app/agent.py`, `app/tickets.py`, `app/ml/triage.py` | Bounded helpdesk agent loop, idempotent ticket creation, and ML ticket classifier |
| `app/jobs.py`, `app/worker.py`, `app/observability.py`, `app/capacity.py`, `app/evaluation.py`, `app/mcp_server.py` | Database job queue, background worker loop, logging/Prometheus metrics, capacity math, eval metrics, MCP stdio server |
| `app/api/` | HTTP endpoint modules (`auth.py`, `ask.py`, `agent.py`, `jobs.py`, `ops.py`, `privacy.py`, `health.py`, `deps.py`) |
| `web/` | React + TypeScript frontend (`web/src/App.tsx`, `web/src/api.ts`, `web/src/styles.css`, `web/build.mjs`, prebuilt `web/dist/`) |
| `data/` | Fictional policy markdown docs (`data/docs/acme/`, `data/docs/globex/`), ticket datasets (`tickets.csv`, `tickets_holdout.csv`), and eval cases (`data/evals/golden.jsonl`) |
| `docs/` | Engineering docs (`MRD.md`, `PRD.md`, `architecture.md`, `threat-model.md`, `runbook.md`, `checklist.md`, `adr/`, `mcp/`) |
| `scripts/` | CLI scripts (`seed.py`, `train_triage.py`, `evaluate.py`, `trace_matrix.py`, `secret_scan.py`, `ui_check.py`, `browser_check.py`, `backup.py`, `purge.py`, `lab.py`, etc.) |
| `tests/` | Automated `pytest` suite (`18` `test_*.py` modules + `conftest.py`, `api_helpers.py`) |
| `db/postgres/` | Reference PostgreSQL Row-Level Security schemas (`schema_rls.sql`, `rls_test.sql`) for future scaling |
| `deploy/`, `.github/` | Prometheus/alert configs, `start.sh`, Dependabot, and GitHub Actions CI workflow |

---

## 11. Frontend and Backend Integration

- **Serving:** `create_app()` in [app/main.py](file:///d:/Winter%20Training/policydesk/app/main.py) auto-discovers routes in `app/api/*.py` and mounts `web/dist/` at `/` using Starlette `StaticFiles(html=True)`.
- **API Client ([web/src/api.ts](file:///d:/Winter%20Training/policydesk/web/src/api.ts)):** Every UI request goes through `call()`, sending `credentials: "same-origin"` (attaching the `session` cookie) and `X-Requested-With: policydesk` (passing CSRF validation in `Gateway.refuse()`).
- **UI Views ([web/src/App.tsx](file:///d:/Winter%20Training/policydesk/web/src/App.tsx)):**
  - Checks `GET /api/me` on mount; shows `Login` if unauthenticated.
  - Renders navigation tabs for **Ask** (`Ask`), **Helpdesk** (`Helpdesk`), **My data** (`MyData`), and—only when `user.role === "admin"`—**Operations** (`Operations`).
- **Gateway Protection ([app/main.py](file:///d:/Winter%20Training/policydesk/app/main.py)):** Wraps every request with a unique `X-Request-ID`, body-size limit (`413` over `64,000` bytes), CSRF check on mutating requests (`403`), security headers (CSP, `nosniff`, `Referrer-Policy`, `Permissions-Policy`), structured logging, and Prometheus counters.

---

## 12. Database Design

Defined in [app/migrations/001_init.sql](file:///d:/Winter%20Training/policydesk/app/migrations/001_init.sql) and managed by `Database` in [app/db.py](file:///d:/Winter%20Training/policydesk/app/db.py):

- **Engine & Mode:** SQLite with `PRAGMA foreign_keys = ON`, `PRAGMA journal_mode = WAL` (readers do not block writers), and `BEGIN IMMEDIATE` for write transactions.
- **Transaction Discipline:** Transactions stay short; slow external calls (embeddings, LLMs) always execute *outside* database transactions.

| Table | Purpose |
| --- | --- |
| `tenants` | Organizations (`id`, `name`) |
| `users` | Accounts (`id`, `tenant_id`, `email`, `password_hash`, `role`, `departments`, `failed_logins`, `locked_until`) |
| `documents` | Policy metadata & version (`tenant_id`, `id`, `title`, `department`, `version`, `content_hash`, `updated_at`) |
| `chunks` | Document sections & serialized embedding vectors (`doc_id`, `section`, `text`, `embedding`, `embed_model`), cascading delete from `documents` |
| `interactions` | Masked questions, status, model, `prompt_version`, token counts, cost USD, latency, timestamp |
| `feedback` | User `+1`/`-1` ratings per `interaction_id` |
| `tickets` | Support tickets with `category`, `status`, and unique `(tenant_id, user_id, idempotency_key)` |
| `pending_actions` | Single-use expiring approval tokens for agent write actions |
| `audit_log` | Append-only event log with SHA-256 hash chain (`prev_hash`, `hash`) |
| `jobs` | Deduplicated background job queue (`kind`, `payload`, `status`, `attempts`, `run_after`, `locked_at`, `dedupe_key`) |

---

## 13. Implementation Approach (26-Day Plan)

- The project code pack includes the reference implementation, test suite, and a daily practice helper ([scripts/lab.py](file:///d:/Winter%20Training/policydesk/scripts/lab.py)) covering Days 4 and 6–23.
- **Development Workflow:**
  1. Wait for each day's PDF requirements before starting that day's work.
  2. Understand and implement/verify the day's assigned tasks without breaking prior days.
  3. Run the relevant tests and quality gates (`ruff`, `mypy`, `pytest`, and project scripts).
  4. Generate `Day-XX-Documentation.md` summarizing that day's changes, checks, and outcome.
  5. Commit and push to GitHub **only after explicit user approval**, maintaining 26 distinct daily commits.

---

## 14. Expected Final Output

At completion, PolicyDesk will be a verified, documented, and tested full-stack application that:
- Runs locally without API keys (using `OfflineModel` + `HashingEmbedder`) and optionally connects to Gemini or OpenAI-compatible models via `.env`.
- Enforces strict multi-tenant and department access boundaries across Q&A, tickets, MCP, and admin views.
- Passes the full quality command from `AGENTS.md`:
  ```
  ruff check . && ruff format --check . && mypy && python -m pytest && python -m scripts.evaluate && python -m scripts.trace_matrix
  ```
- Includes 26 daily documentation files (`Day-01-Documentation.md` to `Day-26-Documentation.md`) and 26 corresponding GitHub commits.

---

## 15. Technical Terms, Tags, Annotations & Frameworks Explained Simply

- **RAG (Retrieval-Augmented Generation):** Looking up relevant policy passages in the database first, then asking the AI to answer using *only* those passages.
- **Chunk & Embedding:** A **chunk** is one section of a document. An **embedding** turns text into a list of numbers so similar meanings can be compared mathematically via **cosine similarity**.
- **BM25 & RRF:** **BM25** ranks exact keyword matches (giving rare words more weight); **RRF (Reciprocal Rank Fusion)** merges keyword ranks and vector ranks into one combined ranking.
- **JWT & `HttpOnly` Cookie:** A **JWT** (JSON Web Token) is a signed session pass stored in a browser cookie marked `HttpOnly` (JavaScript cannot read it) and `SameSite=Strict` (external sites cannot send it).
- **CSRF (`X-Requested-With`):** Protection against Cross-Site Request Forgery; browsers block other sites from attaching custom headers like `X-Requested-With: policydesk`.
- **PII Masking:** Replacing emails, phone numbers, PANs, and 12-digit ID numbers with placeholders like `[EMAIL]` before saving or calling an AI.
- **Prompt Injection, `<source>`/`<question>` Tags & Canary:** Malicious text trying to override system instructions. PolicyDesk wraps retrieved data and user input in XML-like `<source>` and `<question>` tags, escapes `<` and `>`, and puts a secret random `canary` string in the system prompt to catch instruction leaks.
- **Circuit Breaker & Exponential Backoff:** A **circuit breaker** stops calling a failing AI service for 30 seconds after 3 errors; **retry with backoff** waits longer (with jitter) before retrying temporary failures.
- **Idempotency Key:** A unique token ensuring repeated submissions of the same request create only one ticket.
- **Python Type Hints & Annotations:**
  - `@dataclass(frozen=True)` — Creates clean, immutable data records.
  - `Protocol` — Defines a minimal interface (`ChatModel`, `Embedder`) so providers are swappable.
  - `pydantic.BaseModel` & `Field(...)` — Automatically validates JSON fields, types, and string lengths.
  - `@server.tool()` — Decorator registering a Python function as an MCP tool.
- **React Hooks (`useState`, `useEffect`, `useCallback`):** React functions that manage UI state, run setup effects (like checking `/api/me`), and stabilize helper callbacks.
