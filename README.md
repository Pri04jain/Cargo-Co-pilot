# Cargo Copilot

I built this to learn how document processing systems work end to end in the real world. It
handles shipping documents like Bills of Lading, Commercial Invoices and Packing Lists.

You upload a PDF. The system figures out what kind of document it is, pulls out the
important fields, and highlights on the page where each value came from. It then checks the
data against business rules and Purchase Orders. If everything looks fine it gets approved
automatically, otherwise it goes to a review queue where a person can fix or approve it.
There is also a chat feature where you can ask questions about the uploaded documents in
normal English.

The part I spent the most time on was trust. Every field the LLM extracts has to show its
source. If the model cannot prove where a value came from on the page, that field gets
flagged and retried. I did not want a system that silently makes things up.

# How it works

```mermaid
graph TD
    U[User / UI] -->|Upload PDF/image| API[FastAPI]
    API -->|Enqueue| Q[Redis Queue]
    Q --> W[Celery Worker]

    W --> G[LangGraph Pipeline]

    G --> N1[ingest: store file, create record]
    N1 --> N2[parse: PyMuPDF / Tesseract OCR, words + bounding boxes]
    N2 --> N3[classify: LLM picks doc type]
    N3 --> N4[extract: LLM returns fields + snippet per field]
    N4 --> N5[ground: match snippets to bboxes, adjust confidence]
    N5 --> N6[validate: deterministic checks, PO cross-check]
    N6 -->|failing fields + retries left| N7[retry_extract: focused re-prompt]
    N7 --> N5
    N6 -->|pass or max retries| N8[route: YAML rules engine]
    N8 --> N9[finalize: status, audit log, cost totals]

    N9 -->|auto_approve| DONE[Done]
    N9 -->|needs review| RQ[Review Queue]
    RQ --> H[Human Reviewer]
    H -->|approve/reject/correct| DB[(PostgreSQL + pgvector)]

    DB --> RAG[Ask Copilot: SQL + vector RAG]
    API --> RAG
```

## Decisions I made and why

| Decision | Choice | Why |
|---|---|---|
| Pipeline orchestration | LangGraph | Typed state, a conditional edge for the retry loop, easy to test node by node |
| LLM output | JSON schema | Structure is guaranteed, Pydantic validates it, no fragile regex parsing |
| Evidence grounding | Snippet matched to bbox | LLMs are good with text and bad with coordinates, so I ask for a quote and do the geometry myself |
| Validators | Plain Python | Math checks and format checks are faster and more reliable in code. The LLM never makes business decisions |
| Routing rules | YAML + safe evaluator | Rules change often in logistics, so they live in a config file, not in code |
| Vector store | pgvector in Postgres | One database, and I can join structured and vector results in a single query |
| Background tasks | Celery + Redis | Processing can take 30 seconds or more, so it cannot block the HTTP request |
| Auth | JWT + bcrypt, tenant_id everywhere | Simple, explainable, real multi-tenancy |

# Setup

```bash
git clone https://github.com/Pri04jain/Cargo-Co-pilot.git cargo-copilot && cd cargo-copilot
cp .env.example .env          # add your LLM_API_KEY
make up                       # builds images, runs migrations
make seed                     # creates demo tenants, users, POs
# open http://localhost:5173
```

Demo accounts created by `make seed`:

```
admin@apexfreight.com    / demo_password_1   (Tenant: Apex Freight)
reviewer@apexfreight.com / demo_password_1
admin@blueocean.com      / demo_password_2   (Tenant: Blue Ocean Logistics)
```

# Demo walkthrough

This is what I show people when they want to see it working:

1. Log in as `admin@apexfreight.com`
2. Upload one of the sample PDFs from `data/synthetic/` or `data/samples/`
3. Watch the status go from queued to processing to needs_review
4. Open the document. Extracted fields are on the right, the PDF is on the left
5. Click a field value. The highlight jumps to where that value is on the page
6. Check the validation results (green means pass, yellow means warning, red means error)
7. Look at the routing decision and which rule fired
8. Approve the document or correct a field
9. Ask Copilot question: "What is the incoterm on this document?"
10. Log out, log back in as `admin@blueocean.com`. The other tenant's documents are not
    visible. That is the tenant isolation working.

# Folder structure

```
cargo-copilot/
├── backend/
│   ├── app/
│   │   ├── api/routes/      # FastAPI route handlers
│   │   ├── core/            # config, logging, security
│   │   ├── db/              # SQLAlchemy session
│   │   ├── models/          # ORM models (all tables)
│   │   ├── pipeline/        # LangGraph nodes
│   │   ├── schemas/         # Pydantic request/response schemas
│   │   ├── services/        # shared DB helpers
│   │   └── workers/         # Celery app + tasks
│   ├── alembic/             # DB migrations
│   ├── scripts/             # demo_data.py seed script
│   └── tests/               # pytest unit + integration tests
├── frontend/
│   └── src/
│       ├── components/      # Layout, shared UI
│       ├── pages/           # Login, Documents, Detail, Review, Rules, Chat, Metrics
│       ├── lib/             # api.ts, auth.ts (Zustand)
│       └── types/           # TypeScript interfaces
├── prompts/                 # Versioned LLM prompt files
├── rules/                   # YAML routing rules
├── eval/                    # Evaluation harness + reports
├── data/synthetic/          # Generated test documents + ground-truth labels
├── data/samples/            # Sample PDFs for the demo
├── docs/                    # INTERVIEW_NOTES.md
├── docker-compose.yml
├── Makefile
└── .env.example
```

# Evaluation results

I ran the eval harness on 50 held-out synthetic documents with a local 3B model
(qwen2.5:3b-16k via Ollama). These documents were never seen during prompt development
and cover every edge case the pipeline is designed to handle.

```
Total documents:            50 (15 BOL, 20 invoice, 15 packing list)
Classification accuracy:    94%
Overall field accuracy:     52%
Evidence grounding rate:    44%
Avg latency per doc:        ~5 min (local 3B model, $0.00 cost)
```

By document type:

```
Bill of Lading (15 docs)
  Classification:   93%
  Field accuracy:   71%
  Grounding rate:   36%

Commercial Invoice (20 docs)
  Classification:   90%
  Field accuracy:   59%
  Grounding rate:   46%

Packing List (15 docs)
  Classification:   100%
  Field accuracy:   22%
  Grounding rate:   51%
```

By edge case:

```
Clean digital PDFs (24 docs)   field accuracy: 55%
Small PO mismatch <2% (4)      field accuracy: 69%  — auto-approved correctly
Wrong line-item math (4)       field accuracy: 62%  — validator catches these
Large PO mismatch >10% (4)     field accuracy: 50%
Missing BL number (2)          field accuracy: 75%  — validator flags correctly
Wrong weight totals (3)        field accuracy: 22%  — weakest result
```

The packing list result (22%) is the most honest failure. The 3B model classifies them
correctly but struggles to extract `packing_list_number` and `total_gross_weight`
consistently. That is a prompt engineering problem, not an architecture one. A focused
packing list extraction prompt would fix most of it.

The grounding rate (44%) reflects the 3B model often paraphrasing snippets rather than
quoting them exactly. The retry loop recovers some of these but a larger model handles
this better. On a hosted model (gpt-4o-mini) the same pipeline runs in under 5 minutes
for all 50 documents at roughly $1.25 total.

Run the evaluation yourself:

```bash
make eval          # run on the held-out eval split
make eval-full     # compare models side by side
make eval-dashboard  # generate the HTML dashboard
```

# Things I know are weak

- No email verification. Users are active right after registering.
- The refresh token lookup is O(n). It bcrypt-compares against all active tokens. Fine for
  a demo, not fine for thousands of sessions. A hash prefix index would fix it.
- Files are stored on the container volume. Real deployment would use S3 or GCS.
- OCR struggles below 150 DPI or with heavy skew. Grounding rate drops on bad scans.
- One YAML rules file per tenant. Multi-file rule sets are not supported yet.
- Status updates poll the database every 2 seconds. Redis pub/sub would be better.

# What I would do next

1. Server-Sent Events for real-time status instead of polling
2. PostgreSQL Row-Level Security for stronger tenant isolation
3. Fine-tune a small model on the eval corrections to cut LLM costs
4. One asyncio event loop in the Celery worker instead of the two DB session patterns
5. S3 or GCS storage with presigned URLs for the PDF viewer
6. Rate limiting per tenant, not just per IP
7. Duplicate document detection before processing
8. Webhook notifications when a document reaches final status

# Tech stack

| Layer | Tech |
|---|---|
| API | Python 3.11, FastAPI, Pydantic v2 |
| Database | PostgreSQL 16 + pgvector |
| Migrations | Alembic |
| Queue | Redis + Celery |
| Pipeline | LangGraph |
| LLM | OpenAI (swappable via env var) |
| PDF parsing | PyMuPDF |
| OCR | Tesseract via pytesseract |
| Observability | Langfuse |
| Frontend | React 18, TypeScript, Vite, Tailwind CSS |
| PDF viewer | react-pdf + SVG overlay |
| State | Zustand, TanStack Query |
| Tests | pytest, pytest-asyncio |
| Lint/format | ruff |
| Infra | Docker Compose |

# Prompt injection

Document text gets wrapped in explicit delimiters
(`--- BEGIN DOCUMENT ---` / `--- END DOCUMENT ---`) and the prompt tells the model to treat
it as data. Structured output locks the response to a JSON schema, so injected text cannot
redirect what the model does. Ask Copilot only retrieves and cites document content, it
never executes it.
