# Ingestion Pipeline Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                        ADMIN CONSOLE (React)                        │
│                                                                     │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐            │
│  │ File Upload  │  │ Job Monitor  │  │ Collection   │            │
│  │   Widget     │  │   Dashboard  │  │   Stats      │            │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘            │
│         │                 │                  │                     │
└─────────┼─────────────────┼──────────────────┼─────────────────────┘
          │                 │                  │
          │ HTTP POST       │ HTTP GET         │ HTTP GET
          │                 │                  │
┌─────────▼─────────────────▼──────────────────▼─────────────────────┐
│              INGESTION SERVICE (FastAPI + Celery)                   │
│                                                                     │
│  ┌────────────────────────────────────────────────────────────┐   │
│  │                    FastAPI REST API                         │   │
│  │                                                             │   │
│  │  POST /upload      → Upload files                          │   │
│  │  POST /ingest      → Start processing                      │   │
│  │  GET  /jobs/{id}   → Check status                          │   │
│  │  GET  /collections → Get stats                             │   │
│  │  DELETE /jobs/{id} → Rollback                              │   │
│  └────────────────────┬────────────────────────────────────────┘   │
│                       │                                            │
│                       │ Submits task                               │
│                       ▼                                            │
│  ┌────────────────────────────────────────────────────────────┐   │
│  │                   Celery Task Queue                         │   │
│  │                                                             │   │
│  │  Task: process_document()                                  │   │
│  │  ┌──────────────────────────────────────────────────────┐  │   │
│  │  │                                                       │  │   │
│  │  │  Step 1: PARSE                                       │  │   │
│  │  │  ┌──────────┬──────────┬──────────┬──────────┐      │  │   │
│  │  │  │   PDF    │   DOCX   │   PPTX   │    MD    │      │  │   │
│  │  │  │ PyMuPDF  │python-doc│python-ppt│  Read    │      │  │   │
│  │  │  └────┬─────┴────┬─────┴────┬─────┴────┬─────┘      │  │   │
│  │  │       └──────────┴──────────┴──────────┘            │  │   │
│  │  │                      │                               │  │   │
│  │  │                      ▼                               │  │   │
│  │  │  Step 2: CHUNK (LangChain)                          │  │   │
│  │  │  ┌─────────────────────────────────────────┐        │  │   │
│  │  │  │ RecursiveCharacterTextSplitter         │        │  │   │
│  │  │  │ - 500 tokens per chunk                  │        │  │   │
│  │  │  │ - 50 token overlap                      │        │  │   │
│  │  │  │ - Tiktoken for counting                 │        │  │   │
│  │  │  └──────────────────┬──────────────────────┘        │  │   │
│  │  │                      │                               │  │   │
│  │  │                      ▼                               │  │   │
│  │  │  Step 3: EXTRACT METADATA (GPT-4o-mini)            │  │   │
│  │  │  ┌─────────────────────────────────────────┐        │  │   │
│  │  │  │ For each chunk:                         │        │  │   │
│  │  │  │ - system: PeopleNaveeX/SAP/Custom      │        │  │   │
│  │  │  │ - module: Payroll/GL/AR/AP/HR          │        │  │   │
│  │  │  │ - version: Software version             │        │  │   │
│  │  │  │ - topics: [key topics]                  │        │  │   │
│  │  │  │ - chunk_type: text/table/code/formula   │        │  │   │
│  │  │  └──────────────────┬──────────────────────┘        │  │   │
│  │  │                      │                               │  │   │
│  │  │                      ▼                               │  │   │
│  │  │  Step 4: EMBED (text-embedding-3-large)            │  │   │
│  │  │  ┌─────────────────────────────────────────┐        │  │   │
│  │  │  │ OpenAI API                              │        │  │   │
│  │  │  │ - 3072 dimensions                       │        │  │   │
│  │  │  │ - Batch processing (100 per call)       │        │  │   │
│  │  │  └──────────────────┬──────────────────────┘        │  │   │
│  │  │                      │                               │  │   │
│  │  │                      ▼                               │  │   │
│  │  │  Step 5: STORE (ChromaDB)                          │  │   │
│  │  │  ┌─────────────────────────────────────────┐        │  │   │
│  │  │  │ Upsert to collection:                   │        │  │   │
│  │  │  │ - direc_docs_main_v1                    │        │  │   │
│  │  │  │ - direc_docs_pnx_v1                     │        │  │   │
│  │  │  │ - direc_docs_sap_v1                     │        │  │   │
│  │  │  │                                          │        │  │   │
│  │  │  │ Store: text + embedding + metadata      │        │  │   │
│  │  │  └──────────────────────────────────────────┘        │  │   │
│  │  │                                                       │  │   │
│  │  └───────────────────────────────────────────────────────┘  │   │
│  └────────────────────────────────────────────────────────────┘   │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
          │                                                   │
          │ Reads/Writes                        Reads/Writes │
          ▼                                                   ▼
┌──────────────────┐                              ┌──────────────────┐
│      Redis       │                              │    ChromaDB      │
│                  │                              │                  │
│ - Task queue     │                              │ - Collections    │
│ - Results cache  │                              │ - Embeddings     │
│ - Job registry   │                              │ - Metadata       │
└──────────────────┘                              └──────────────────┘


EXTERNAL DEPENDENCIES:
┌──────────────────┐
│   OpenAI API     │
│                  │
│ - GPT-4o-mini    │  (Metadata extraction)
│ - text-embed-3-l │  (Embedding generation)
└──────────────────┘


SUPPORTED FILE FORMATS:
┌─────┬─────┬─────┬─────┐
│ PDF │DOCX │PPTX │ MD  │
└─────┴─────┴─────┴─────┘


METADATA SCHEMA:
{
  "source_filename": "document.pdf",
  "source_uri": "/path/to/file",
  "system": "PeopleNaveeX",
  "module": "Payroll",
  "version": "17.8.6.47",
  "topics": ["GL mapping", "configuration"],
  "chunk_type": "text",
  "chunk_index": 0,
  "token_count": 485,
  "ingest_job_id": "uuid",
  "ingested_at": "2025-10-29T10:30:00Z",
  "user_role": "fc"
}


PERFORMANCE:
- Small doc (10 pages):  ~13 seconds
- Large doc (100 pages): ~2 minutes
- Parallel processing: Multiple Celery workers
- Batch size: 100 documents per ChromaDB upsert


FEATURES:
✅ Multi-file upload
✅ Async processing
✅ Job tracking
✅ Progress monitoring
✅ Rollback capability
✅ Collection statistics
✅ Health monitoring
✅ Error handling & retries
✅ Configurable parameters
```
