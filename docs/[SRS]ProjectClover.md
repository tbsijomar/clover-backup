
# Project Clover — Requirements Document
Implementing Department: Research & Development  
Document Owner: Jomar Talambayan
Release Date: 2025-10-26  
Status: Draft (Version 2.1.0)  


> ## Major Changes in v2.1.0
>
> - **🆕 DeepSeek-OCR Integration:** Enhanced document processing with 97% OCR accuracy for complex PDFs, scanned slides, and structured diagrams
> - **🆕 Modal.com Deployment:** GPU-powered OCR service deployed on Modal A10G instances for cost-efficient, scalable inference
> - **🆕 OCR Service Architecture:** New modular microservice for OCR processing with asynchronous job queue pattern
> - **🆕 Enhanced Document Pipeline:** Structured outputs for tables, charts, and formulas feed directly into ChromaDB RAG pipeline
>
> ## Major Changes in v2.0.0
>
>- **🔄 Lark Bot as Primary Interface:** FCs and Developers interact with Project Clover through Lark messaging instead of custom web UI
> - **✅ Separate Admin Web Console:** Admin functionality moved to dedicated web interface (React + Vite + Tailwind)
> - **✅ Lark Base Integration:** Documents and issue metadata synced to Lark Base; issue context referenced via slash commands or interactive cards
> - **✅ Lark OAuth/SSO:** Authentication for FCs/Devs via Lark's identity system; RBAC based on job titles
> - **✅ Webhook Architecture:** Agent Orchestrator receives requests from Lark Bot webhooks instead of direct HTTP calls
> - **✅ Dual Storage:** Key conversations stored in PostgreSQL for searchability; accessible via bot commands
> - **✅ Test Generation in Chat:** Playwright test scripts generated, displayed, and executed entirely within Lark chat interface


---
## 0. Executive Summary

Project Clover is an internal copilot and diagnostic intelligence platform for Functional Consultants (FCs) and Developers, accessible through Lark Bot messaging. Clover unifies organizational knowledge (Docs/PDF/PPTX, Lark Base issues) with on‑demand GitHub retrieval via MCP and generates Playwright test scripts that can be executed automatically. It is powered by LangGraph Deep Agents, ChromaDB (for documentation RAG), DeepSeek-OCR for enhanced document understanding, and custom FastAPI services, with persistent data in PostgreSQL.

The system now features advanced OCR capabilities through DeepSeek-OCR integration deployed on Modal.com's GPU infrastructure, achieving ~97% accuracy on complex documents including scanned slides, structured diagrams, and multi-format tables. This enhancement significantly improves RAG accuracy by providing structured outputs that feed directly into the ChromaDB retrieval pipeline.

Users interact with Clover through natural conversation in Lark, while administrators manage the system through a dedicated web console for knowledge base operations, API key management, and system monitoring.
Why "Clover": Four synergistic pillars — Knowledge (enhanced ingestion with OCR), Analysis (validation), Creation (tests), Connection (Lark/GitHub MCP) — symbolizing growth and a living network of insights.


---
## 1. Objectives & Success Metrics

### 1.1 Objectives

- Provide FCs a conversational Lark Bot interface to validate issues via documentation & system configuration.
- Provide Developers targeted code navigation via GitHub MCP and generated Playwright tests when config paths are insufficient.
- Centralize ingestion of documents into ChromaDB via Admin web console with enhanced OCR processing for complex PDFs, scanned documents, and structured content; mirror metadata to Lark Base.
- Deploy DeepSeek-OCR on Modal.com GPU infrastructure for cost-efficient, scalable document processing with ~97% accuracy.
- Integrate Lark Base to fetch issue context via slash commands (/issue ISSUE-1234) or interactive card selection.
- Offer Admin tooling via separate web console for per‑environment key management, service health, knowledge base operations, and OCR service monitoring.
- Enable seamless interaction through Lark Bot with OAuth/SSO authentication and job-title-based RBAC.
  
### 1.2 Success Metrics (initial)

- Time To Resolution Reduction: ≥30% on recurring issues (60 days).
- Self‑Service Rate: ≥40% of FC inquiries resolved without dev escalation by end of Phase 2.
- Adoption: ≥80% weekly active FC/Dev users via Lark Bot; ≥50% of threads start with issue context pull.
- Automated Tests: ≥25% of escalations include an auto‑generated & executed Playwright test by Phase 3.
- Response Time: p95 bot response ≤ 5s for simple queries, ≤ 10s for complex queries with RAG + MCP.
- OCR Accuracy: ≥97% accuracy on document processing; ≤2 minutes ingestion-to-embedding time per document.
- Enhanced RAG Performance: ≥15% improvement in retrieval relevance due to structured OCR outputs.
  

---

## 2. Scope

### 2.1 In Scope

- Lark Bot Interface: Primary interaction channel for FCs/Devs; conversational AI with issue context, RAG, test generation.
- Admin Web Console: Separate React-based interface for administrators to manage knowledge base, API keys, services, users.
- Enhanced Document Ingestion: PDF/DOCX/PPTX processing via DeepSeek-OCR with structured output extraction (tables, charts, formulas) to ChromaDB; metadata mirrored to Lark Base.
- OCR Service: Modal.com-deployed FastAPI service with A10G GPU instances for DeepSeek-OCR inference; asynchronous job queue pattern with fallback handling.
- Conversational agent using LangChain + LangGraph Deep Agents with enhanced RAG (ChromaDB + structured OCR outputs).
- Lark Base integration: 
  - Issue row retrieval via slash commands (/issue <id>) or interactive card selection
  - Document metadata and ingestion audit logs stored in Base
- GitHub via MCP: repository search, file retrieval, code navigation without embedding into vector DB.
- Playwright agent: generate and execute tests via MCP; results displayed in Lark with downloadable artifacts.
- Admin Console: Health Services, Key Management (per environment), Knowledge Base, User Management, OCR Service monitoring.
- PostgreSQL for auth, profiles, key conversations, test runs, keys metadata, telemetry, OCR job tracking.
- Lark OAuth/SSO for FC/Dev authentication; job-title-based RBAC.
- Webhook-based architecture: Agent Orchestrator processes Lark Bot events.
  
### 2.2 Out of Scope (v1)

- Auto‑PR creation to repositories (tentative v2).
- External multi‑tenant exposure.
- Advanced analytics (patterns/heatmaps) — v2+.
- Mobile app development (Lark mobile app provides access).
- Custom folder/chat organization (Lark native threading suffices).
  

---

## 3. Stakeholders & Roles

- Admin: 
  - Access via separate web console with email/password authentication
  - Manage per‑environment API keys
  - Upload/delete documents for ingestion
  - Monitor service health and view audit logs
  - Invite/deactivate users
  - View system metrics and telemetry
    
- Functional Consultant: 
  - Access via Lark Bot with OAuth/SSO (job title: "Functional Consultant")
  - Reference Lark Base issues using slash commands or interactive cards
  - Validate configurations via documentation RAG
  - Request test generation for issue validation
  - Escalate to Developers via @mention in Lark
  - Search and retrieve key past conversations
    
- Developer: 
  - Access via Lark Bot with OAuth/SSO (job title: "Developer")
  - Receive escalations from FCs
  - Request code pointers via GitHub MCP
  - Generate and execute Playwright tests
  - View test results, logs, and artifacts in Lark thread
    

---

## 4. User Stories & Acceptance Criteria

### 4.1 Functional Consultant Stories

US‑FC‑01: As an FC, I can use /issue ISSUE-1234 or select from an interactive card to add Lark Base issue context to my conversation.  
AC: 
- Bot fetches issue from Lark Base filtered by current user's access
- Issue details displayed in formatted card with key fields
- Context retained throughout conversation thread
- Bot can reference issue details in subsequent responses
  
US‑FC‑02: As an FC, I can ask config questions and receive a stepwise plan with cited doc snippets.  
AC: 
- Agent retrieves top‑k from ChromaDB
- Response formatted with numbered steps in Lark message
- Citations link to source documents
- Response delivered within 5 seconds for simple queries
  
US‑FC‑03: As an FC, I can search my previous conversations with the bot using natural language.  
AC:
- Command: /search <query> or conversational request
- Bot retrieves relevant past conversations from PostgreSQL
- Results displayed with conversation snippet and timestamp
- User can select a result to view full conversation context
  
US‑FC‑04: As an FC, I can escalate an issue to a Developer by mentioning them in the Lark thread.  
AC:
- @developer_name triggers escalation bundle creation
- Bundle includes: issue context, retrieved docs, conversation history
- Developer receives Lark notification with summary
- Escalation logged in PostgreSQL for metrics
  
### 4.2 Developer Stories

US‑DEV‑01: As a Dev, I can invoke GitHub MCP via conversational request to locate relevant files/functions.  
AC: 
- Natural language request: "Find the login validation code in UserAuth service"
- Agent returns file paths and line ranges with rationale
- Code snippets displayed in Lark with syntax highlighting
- No repo embedding; queries processed in real-time
  
US‑DEV‑02: As a Dev, I can request a Playwright test and run it automatically via bot conversation.  
AC: 
- Request: "Generate a test for the payroll posting workflow"
- Test script displayed in Lark code block
- Interactive buttons: [▶️ Run Test] [📝 Edit Parameters] [💾 Save]
- Execution status streamed in real-time
- Results (pass/fail, logs, screenshots) delivered as Lark messages with downloadable artifacts
  
US‑DEV‑03: As a Dev, I can view detailed test execution results including logs and visual artifacts.  
AC:
- Test results formatted in structured card
- Logs available as expandable text or downloadable file
- Screenshots/videos uploaded to Lark as viewable attachments
- Test run metadata stored in PostgreSQL
- Option to re-run with modified parameters
  
### 4.3 Admin Stories

US‑ADM‑01: As Admin, I can log into a separate web console to manage the system.  
AC:
- Web console accessible at dedicated URL
- Email/password authentication (separate from Lark)
- Role-based dashboard with all admin features
- Session management with JWT tokens
  
US‑ADM‑02: As Admin, I can upload documents via web console for ingestion into ChromaDB.  
AC: 
- Drag-and-drop or file picker interface
- Support for PDF, DOCX, PPTX formats
- Configurable metadata tags (system/module/version)
- Progress tracking with real-time status
- Document metadata automatically synced to Lark Base
- Ingestion logs stored in PostgreSQL
  
US‑ADM‑03: As Admin, I can rotate API keys per environment (dev/staging/prod).  
AC: 
- Keys scoped by environment and service
- Masked view in UI (show last 4 chars only)
- Rotation creates audit trail in PostgreSQL
- Services reload new keys without downtime
- Old keys marked as deprecated, not immediately deleted
  
US‑ADM‑04: As Admin, I can monitor service health status.  
AC:
- Real-time status cards (UP/DEGRADED/DOWN)
- Last heartbeat timestamp
- Response time metrics (p50, p95, p99)
- Error rate monitoring
- Quick links to service logs
  
US‑ADM‑05: As Admin, I can manage users (invite, deactivate, view audit logs).  
AC:
- Invite users by email with role assignment
- View list of all users with status and last active
- Deactivate users (soft delete)
- Export audit logs (login history, actions performed)
- For Lark users: sync job titles for RBAC
  

---

## 5. System Overview

### 5.1 High‑Level Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                         LARK PLATFORM                                │
├────────────────────────────┬────────────────────────────────────────┤
│   Lark Bot (Chat)          │         Lark Base                      │
│   ─────────────────        │   ──────────────────                   │
│   • FCs/Devs interact      │   • Issue tracking                     │
│   • OAuth/SSO auth         │   • Document metadata mirror           │
│   • Job title RBAC         │   • Ingestion audit logs               │
│   • Slash commands         │   • Admin read/write access            │
│   • Interactive cards      │   • Bot read access                    │
└────────────────────────────┴────────────────────────────────────────┘
           ↓                                    ↓
    [Bot Event Webhooks]              [Lark Base API]
           ↓                                    ↓
┌─────────────────────────────────────────────────────────────────────┐
│              Agent Orchestrator (FastAPI)                            │
│   ──────────────────────────────────────────────────────────────    │
│   • Webhook event receiver & validator                               │
│   • LangGraph Deep Agents graph orchestration                        │
│   • Tool integrations: ChromaDB, Lark MCP, GitHub MCP, Playwright    │
│   • Session memory (PostgreSQL-backed)                               │
│   • Response formatting for Lark messages                            │
│   • Authentication token validation (Lark OAuth tokens)              │
└─────────────────────────────────────────────────────────────────────┘
           ↓                    ↓                    ↓                ↓
    [ChromaDB]          [PostgreSQL]         [Ingestion Service]   [OCR Service]
    Vector Store        Operational DB        FastAPI              Modal.com
    ───────────         ──────────────        ────────            ─────────
    • Enhanced          • Key conversations   • Doc parsing        • DeepSeek-OCR
      embeddings        • Test runs           • OCR job queue      • A10G GPU
    • Hybrid search     • API keys metadata   • Chunking           • Async inference
    • Metadata filter   • Telemetry          • Embedding          • Structured output
    • Structured OCR    • Audit logs         • ChromaDB upsert    • /ocr, /result APIs
      outputs           • OCR job tracking   • Lark Base sync     • Health monitoring
                                                      ↑                     ↑
┌─────────────────────────────────────────────────────────────────────┐
│         Admin Web Console (React + Vite + Tailwind + shadcn)        │
│   ────────────────────────────────────────────────────────────      │
│   • Separate authentication (email/password)                         │
│   • Services health dashboard (includes OCR service status)          │
│   • Key management (per environment)                                 │
│   • Knowledge base management (document upload/delete)               │
│   • User management (invite/deactivate/audit)                        │
│   • System metrics and telemetry views                               │
│   • OCR service monitoring and job queue status                      │
└─────────────────────────────────────────────────────────────────────┘
```


### 5.2 Agent Graph (Conceptual)

```
[Lark Message Event] → [Webhook Receiver]
   ↓
[Authentication & RBAC Check] (Lark OAuth + job_title)
   ↓
[Message Parser] → Extract intent, issue context, user history
   ↓
[LangGraph Orchestrator]
   ↓
[Intent & Planner Node]
   ├─(slash command: /issue)→ [Lark Base Fetcher] → [Context Setter] → [Acknowledge]
   ├─(slash command: /search)→ [PostgreSQL Query] → [Format Results] → [Reply]
   ├─(config question)→ [Enhanced ChromaDB Retriever] → [RAG Analyzer] → [Formatted Answer]
   ├─(code question)→ [GitHub MCP] → [Code Analyzer] → [Formatted Code]
   ├─(test request)→ [Playwright Generator] → [Test Display + Execution Options]
   └─(test execution)→ [Playwright MCP Runner] → [Results Formatter] → [Artifact Upload]
   ↓
[Response Builder] → Format for Lark (markdown, cards, buttons)
   ↓
[Lark Message API] → Send reply to user
   ↓
[PostgreSQL Logger] → Store key conversations & metrics

Document Ingestion Flow (Admin Console):
[Document Upload] → [Ingestion Service] → [OCR Service (Modal)] → [DeepSeek-OCR Processing]
   ↓
[Structured Output] → [Chunking & Embedding] → [ChromaDB Upsert] → [Lark Base Sync]
```

```mermaid
flowchart TD
    A[Lark Message Event] --> B[Webhook Receiver]
    B --> C[Authentication and RBAC Check\nLark OAuth + job title]
    C --> D[Message Parser\nExtract intent, issue context, user history]
    D --> E[LangGraph Orchestrator]
    E --> F[Intent and Planner Node]

    %% Slash Command: /issue
    F -->|/issue| G1[Lark Base Fetcher]
    G1 --> G2[Context Setter]
    G2 --> G3[Acknowledge]

    %% Slash Command: /search
    F -->|/search| H1[PostgreSQL Query]
    H1 --> H2[Format Results]
    H2 --> H3[Reply]

    %% Config question
    F -->|Config Question| I1[Enhanced ChromaDB Retriever\nwith Structured OCR Data]
    I1 --> I2[RAG Analyzer]
    I2 --> I3[Formatted Answer]

    %% Code question
    F -->|Code Question| J1[GitHub MCP]
    J1 --> J2[Code Analyzer]
    J2 --> J3[Formatted Code]

    %% Test request
    F -->|Test Request| K1[Playwright Generator]
    K1 --> K2[Test Display and Execution Options]

    %% Test execution
    F -->|Test Execution| L1[Playwright MCP Runner]
    L1 --> L2[Results Formatter]
    L2 --> L3[Artifact Upload]

    %% Response and logging
    F --> M[Response Builder\nFormat for Lark markdown, cards, buttons]
    M --> N[Lark Message API\nSend reply to user]
    N --> O[PostgreSQL Logger\nStore key conversations and metrics]

    %% Document Ingestion Flow (Admin Console)
    P[Document Upload\nAdmin Console] --> Q[Ingestion Service]
    Q --> R[OCR Service\nModal.com]
    R --> S[DeepSeek-OCR Processing\nA10G GPU]
    S --> T[Structured Output\nTables, Charts, Formulas]
    T --> U[Chunking & Embedding]
    U --> V[ChromaDB Upsert]
    V --> W[Lark Base Sync]
```

---

## 6. Data Flow & Process Diagrams

This section provides visual representations of all major data flows and processes in Project Clover. These diagrams illustrate how information moves through the system from user interactions to data storage and response delivery.

### 6.1 High-Level System Data Flow

```mermaid
graph TB
    subgraph "User Layer"
        FC[Functional Consultant<br/>via Lark Bot]
        DEV[Developer<br/>via Lark Bot]
        ADMIN[Admin<br/>via Web Console]
    end
    
    subgraph "Lark Platform"
        LARK_BOT[Lark Bot<br/>Message Interface]
        LARK_BASE[Lark Base<br/>Issues & Docs Metadata]
    end
    
    subgraph "Application Layer"
        WEBHOOK[Webhook Receiver<br/>Event Validation]
        AGENT[Agent Orchestrator<br/>LangGraph Deep Agents]
        INGEST[Ingestion Service<br/>Document Processing]
        ADMIN_API[Admin API<br/>Management Operations]
    end
    
    subgraph "Integration Layer"
        LARK_MCP[Lark MCP<br/>Base & Messaging API]
        GITHUB_MCP[GitHub MCP<br/>Code Search]
        PLAYWRIGHT_MCP[Playwright MCP<br/>Test Automation]
    end
    
    subgraph "Data Layer"
        CHROMA[(ChromaDB<br/>Vector Store)]
        POSTGRES[(PostgreSQL<br/>Operational DB)]
        REDIS[(Redis<br/>Cache)]
        VAULT[Secrets Vault<br/>API Keys]
    end
    
    FC --> LARK_BOT
    DEV --> LARK_BOT
    ADMIN --> ADMIN_API
    
    LARK_BOT -->|Webhook Events| WEBHOOK
    WEBHOOK -->|Process Message| AGENT
    
    AGENT -->|Query Issues| LARK_MCP
    AGENT -->|RAG Retrieval| CHROMA
    AGENT -->|Search Code| GITHUB_MCP
    AGENT -->|Generate/Run Tests| PLAYWRIGHT_MCP
    AGENT -->|Store Conversations| POSTGRES
    AGENT -->|Cache Results| REDIS
    
    LARK_MCP --> LARK_BASE
    LARK_MCP -->|Send Response| LARK_BOT
    
    ADMIN_API -->|Upload Docs| INGEST
    ADMIN_API -->|Manage Keys| VAULT
    ADMIN_API -->|Query Data| POSTGRES
    
    INGEST -->|Embed Docs| CHROMA
    INGEST -->|Sync Metadata| LARK_BASE
    INGEST -->|Log Jobs| POSTGRES
    
    style FC fill:#37A533,stroke:#1E651C,color:#F9F9F9
    style DEV fill:#37A533,stroke:#1E651C,color:#F9F9F9
    style ADMIN fill:#37A533,stroke:#1E651C,color:#F9F9F9
    style AGENT fill:#1E651C,stroke:#111613,color:#F9F9F9
    style CHROMA fill:#111613,stroke:#37A533,color:#F9F9F9
    style POSTGRES fill:#111613,stroke:#37A533,color:#F9F9F9
```  

### 6.2 User Interaction Flow - FC Query with Issue Context

```mermaid
sequenceDiagram
    autonumber
    participant FC as FC User<br/>(Lark)
    participant LB as Lark Bot
    participant WH as Webhook<br/>Receiver
    participant AUTH as Auth<br/>Service
    participant AGENT as Agent<br/>Orchestrator
    participant LARK_API as Lark MCP<br/>(Base API)
    participant BASE as Lark Base<br/>(Issues)
    participant CHROMA as ChromaDB<br/>(Docs)
    participant PG as PostgreSQL<br/>(Conversations)
    
    FC->>LB: Types: "/issue ISSUE-1234"
    LB->>WH: POST /webhooks/lark/events<br/>(message.receive event)
    WH->>WH: Validate signature
    WH->>AUTH: Validate Lark user token
    AUTH-->>WH: User validated<br/>(user_id, job_title: "FC")
    
    WH->>AGENT: Process message request<br/>(user_id, message, context)
    AGENT->>AGENT: Parse command<br/>Extract: ISSUE-1234
    
    AGENT->>LARK_API: Fetch issue ISSUE-1234
    LARK_API->>BASE: Query issue by ID
    BASE-->>LARK_API: Issue record data
    LARK_API-->>AGENT: Issue context
    
    AGENT->>PG: Store conversation<br/>(user_id, issue_context)
    PG-->>AGENT: Conversation ID
    
    AGENT->>LARK_API: Send formatted response<br/>(issue context card)
    LARK_API->>LB: Post message
    LB->>FC: Displays issue context card
    
    Note over FC,PG: Issue context now available for follow-up queries
    
    FC->>LB: Types: "How do I fix this?"
    LB->>WH: POST /webhooks/lark/events
    WH->>AGENT: Process query with context
    
    AGENT->>PG: Retrieve conversation history<br/>+ issue context
    PG-->>AGENT: Previous messages + ISSUE-1234
    
    AGENT->>AGENT: Generate search query<br/>from issue details
    AGENT->>CHROMA: Query docs<br/>(issue system/module)
    CHROMA-->>AGENT: Top-5 relevant chunks<br/>+ citations
    
    AGENT->>AGENT: LLM generates response<br/>(RAG with citations)
    AGENT->>PG: Store agent response<br/>+ sources
    
    AGENT->>LARK_API: Send formatted answer<br/>(steps + citations)
    LARK_API->>LB: Post message
    LB->>FC: Displays answer with doc links
```

### 6.3 Document Ingestion Flow - Admin Upload

```mermaid
sequenceDiagram
    autonumber
    participant ADMIN as Admin User<br/>(Web Console)
    participant UI as Admin UI<br/>(React)
    participant API as Admin API<br/>(FastAPI)
    participant INGEST as Ingestion<br/>Service
    participant PARSER as Doc Parser<br/>(PyMuPDF/docx)
    participant CHUNKER as Text Chunker
    participant EMBED as Embedding<br/>Service
    participant CHROMA as ChromaDB
    participant LARK_API as Lark MCP
    participant BASE as Lark Base<br/>(Docs Metadata)
    participant PG as PostgreSQL<br/>(Ingest Jobs)
    
    ADMIN->>UI: Uploads PDF file<br/>+ metadata tags
    UI->>API: POST /admin/documents/upload<br/>(file + metadata)
    API->>API: Validate file<br/>(size, format)
    
    API->>PG: INSERT doc_ingest_job<br/>(status: pending)
    PG-->>API: Job ID
    API-->>UI: Job created<br/>(job_id, status)
    
    API->>INGEST: Enqueue job<br/>(Celery/Redis)
    INGEST->>PARSER: Extract text from PDF
    PARSER-->>INGEST: Raw text + metadata
    
    INGEST->>CHUNKER: Split into chunks<br/>(500 tokens, 50 overlap)
    CHUNKER-->>INGEST: Array of text chunks
    
    INGEST->>PG: UPDATE job<br/>(status: processing, chunks_total)
    
    loop For each chunk
        INGEST->>EMBED: Generate embedding<br/>(OpenAI/Local model)
        EMBED-->>INGEST: Vector embedding
        INGEST->>CHROMA: Upsert chunk<br/>(id, text, embedding, metadata)
        CHROMA-->>INGEST: Success
        INGEST->>PG: UPDATE job<br/>(chunks_processed++)
    end
    
    INGEST->>PG: UPDATE job<br/>(status: completed, finished_at)
    
    INGEST->>LARK_API: Sync document metadata
    LARK_API->>BASE: Create record<br/>(filename, chunks, status)
    BASE-->>LARK_API: Record created
    LARK_API-->>INGEST: Sync complete<br/>(record_id)
    
    INGEST->>PG: UPDATE job<br/>(lark_base_record_id)
    
    Note over ADMIN,PG: Admin can now query job status in UI
    
    UI->>API: GET /admin/documents/jobs/{job_id}
    API->>PG: SELECT job status
    PG-->>API: Job details
    API-->>UI: Display completion<br/>(100%, 120 chunks)
```  

### 6.4 Test Generation & Execution Flow

```mermaid
sequenceDiagram
    autonumber
    participant DEV as Developer<br/>(Lark)
    participant LB as Lark Bot
    participant AGENT as Agent<br/>Orchestrator
    participant CHROMA as ChromaDB<br/>(Docs)
    participant GITHUB as GitHub MCP<br/>(Code)
    participant PW_GEN as Playwright MCP<br/>(Generator)
    participant PG as PostgreSQL<br/>(Test Runs)
    participant PW_RUN as Playwright MCP<br/>(Executor)
    participant LARK_API as Lark MCP<br/>(File Upload)
    
    DEV->>LB: "Generate test for login validation"
    LB->>AGENT: Webhook event
    
    AGENT->>CHROMA: Query login docs
    CHROMA-->>AGENT: Login process docs
    
    AGENT->>GITHUB: Search login code<br/>("validateLogin function")
    GITHUB-->>AGENT: Code snippets + file paths
    
    AGENT->>PW_GEN: Generate Playwright test<br/>(context: docs + code)
    PW_GEN-->>AGENT: Test script (JavaScript)
    
    AGENT->>LARK_API: Send message<br/>(script + action buttons)
    LARK_API->>LB: Display test with<br/>[▶️ Run] [📝 Edit]
    LB->>DEV: Shows test script
    
    Note over DEV,PG: Developer reviews and clicks Run
    
    DEV->>LB: Clicks [▶️ Run Test] button
    LB->>AGENT: card.action.trigger event
    
    AGENT->>PG: INSERT test_run<br/>(status: pending)
    PG-->>AGENT: Test run ID
    
    AGENT->>LARK_API: Send status message<br/>("🔄 Running test...")
    LARK_API->>LB: Update message
    
    AGENT->>PW_RUN: Execute test<br/>(script + params)
    
    loop Test execution (streaming)
        PW_RUN-->>AGENT: Step status update
        AGENT->>LARK_API: Update message<br/>("✅ Step 1/5 completed")
        LARK_API->>LB: Update message
    end
    
    PW_RUN-->>AGENT: Test complete<br/>(result + artifacts)
    
    AGENT->>LARK_API: Upload artifacts<br/>(screenshot, logs, video)
    LARK_API-->>AGENT: File keys
    
    AGENT->>PG: UPDATE test_run<br/>(status, duration, artifacts)
    
    AGENT->>LARK_API: Send results card<br/>(status badge + artifacts)
    LARK_API->>LB: Display results
    LB->>DEV: Shows pass/fail with files
```  

### 6.5 Developer Escalation Flow

```mermaid
sequenceDiagram
    autonumber
    participant FC as FC User<br/>(Lark)
    participant LB as Lark Bot
    participant AGENT as Agent<br/>Orchestrator
    participant PG as PostgreSQL<br/>(Conversations)
    participant LARK_API as Lark MCP<br/>(Messaging)
    participant DEV as Developer<br/>(Lark)
    
    Note over FC,DEV: FC has been troubleshooting an issue
    
    FC->>LB: "@john_developer Can you help?"
    LB->>AGENT: Webhook event<br/>(mention detected)
    
    AGENT->>PG: SELECT conversation history<br/>(FC's thread)
    PG-->>AGENT: Messages + issue context<br/>+ retrieved docs + test results
    
    AGENT->>AGENT: Compile escalation bundle<br/>(summary + context + artifacts)
    
    AGENT->>PG: INSERT audit_log<br/>(escalation event)
    
    AGENT->>LARK_API: Send DM to @john_developer<br/>(escalation card)
    LARK_API->>DEV: Notification<br/>"New escalation from FC"
    
    AGENT->>LARK_API: Reply to FC<br/>("✅ Escalated to @john_developer")
    LARK_API->>LB: Update thread
    LB->>FC: Shows escalation confirmation
    
    Note over DEV: Developer reviews escalation
    
    DEV->>LB: Opens escalation thread
    LB->>AGENT: Load context
    AGENT->>PG: Retrieve full history
    PG-->>AGENT: Complete context
    AGENT->>LARK_API: Send context summary
    LARK_API->>LB: Display in developer's chat
    
    DEV->>LB: "Show me the related code"
    LB->>AGENT: Process request
    AGENT->>PG: Get issue context from escalation
    Note over AGENT: Developer now has full context to resolve
```  

### 6.6 Conversation Search Flow

```mermaid
sequenceDiagram
    autonumber
    participant USER as User<br/>(Lark)
    participant LB as Lark Bot
    participant AGENT as Agent<br/>Orchestrator
    participant PG as PostgreSQL<br/>(Conversations)
    participant LARK_API as Lark MCP
    
    USER->>LB: "/search payroll issues last week"
    LB->>AGENT: Webhook event
    
    AGENT->>AGENT: Parse search query<br/>(keywords: payroll, issues)<br/>(timeframe: last week)
    
    AGENT->>PG: Full-text search<br/>(summary + messages)
    Note over PG: SELECT * FROM conversations<br/>WHERE summary @@ 'payroll & issues'<br/>AND created_at > NOW() - INTERVAL '7 days'
    
    PG-->>AGENT: Matching conversations<br/>(top 10 by relevance)
    
    AGENT->>AGENT: Format search results<br/>(snippet + timestamp + tags)
    
    AGENT->>LARK_API: Send results card<br/>(list with [View] buttons)
    LARK_API->>LB: Display search results
    LB->>USER: Shows 3 matching conversations
    
    USER->>LB: Clicks [View Conversation] button
    LB->>AGENT: card.action.trigger<br/>(conversation_id)
    
    AGENT->>PG: SELECT messages<br/>WHERE conversation_id = ?
    PG-->>AGENT: Full message history
    
    AGENT->>AGENT: Format conversation<br/>(timestamped messages)
    
    AGENT->>LARK_API: Send formatted history<br/>+ [Continue] button
    LARK_API->>LB: Display full conversation
    LB->>USER: Shows past conversation
```  

### 6.7 Admin Key Rotation Flow

```mermaid
sequenceDiagram
    autonumber
    participant ADMIN as Admin User<br/>(Web Console)
    participant UI as Admin UI
    participant API as Admin API
    participant VAULT as Secrets Vault<br/>(HashiCorp/AWS)
    participant PG as PostgreSQL<br/>(API Keys)
    participant NOTIF as Notification<br/>Service
    participant SVC as Target Service<br/>(Agent/Ingestion)
    
    ADMIN->>UI: Navigates to Key Management
    UI->>API: GET /admin/keys?env=prod
    API->>PG: SELECT active keys<br/>WHERE environment='prod'
    PG-->>API: List of keys (masked)
    API-->>UI: Display keys table
    
    ADMIN->>UI: Clicks [Rotate] on Agent key
    UI->>API: POST /admin/keys/rotate<br/>(service: agent, env: prod)
    
    API->>VAULT: Generate new secret key
    VAULT-->>API: New key + key_ref
    
    API->>PG: BEGIN TRANSACTION
    API->>PG: INSERT new api_key<br/>(key_ref, service, env, created_at)
    PG-->>API: New key record created
    
    API->>PG: UPDATE old key<br/>(status='deprecated')
    
    API->>PG: INSERT audit_log<br/>(action: key_rotate, admin_id)
    API->>PG: COMMIT TRANSACTION
    
    API->>NOTIF: Send reload signal<br/>(webhook to Agent service)
    NOTIF->>SVC: POST /internal/reload-config
    SVC->>VAULT: Fetch latest key<br/>(key_ref)
    VAULT-->>SVC: New secret key
    SVC->>SVC: Update in-memory config
    SVC-->>NOTIF: ACK reload success
    NOTIF-->>API: Service reloaded
    
    API-->>UI: Rotation successful<br/>(new key_id, audit_id)
    UI->>UI: Refresh key list
    UI-->>ADMIN: Shows updated keys<br/>(new key active, old deprecated)
```

### 6.8 End-to-End Data Flow Summary

```mermaid
flowchart TD
    START([User Interaction])
    
    START --> LARK_MSG{Message Type?}
    
    LARK_MSG -->|Slash Command| CMD_PARSE[Parse Command]
    LARK_MSG -->|Natural Query| NLU_PARSE[Natural Language Understanding]
    LARK_MSG -->|Button Click| ACTION_PARSE[Parse Card Action]
    
    CMD_PARSE --> ROUTE{Route to Handler}
    NLU_PARSE --> ROUTE
    ACTION_PARSE --> ROUTE
    
    ROUTE -->|/issue| FETCH_ISSUE[Fetch from Lark Base]
    ROUTE -->|/search| SEARCH_CONV[Search Conversations]
    ROUTE -->|Question| RAG_QUERY[RAG Query]
    ROUTE -->|Code Request| GITHUB_QUERY[GitHub MCP]
    ROUTE -->|Test Request| TEST_GEN[Generate Test]
    ROUTE -->|Test Execute| TEST_RUN[Run Test]
    
    FETCH_ISSUE --> STORE_CTX[Store Context in PostgreSQL]
    SEARCH_CONV --> QUERY_PG[Query PostgreSQL]
    RAG_QUERY --> QUERY_CHROMA[Query ChromaDB]
    GITHUB_QUERY --> GITHUB_MCP[GitHub MCP Call]
    TEST_GEN --> PLAYWRIGHT_GEN[Playwright Generate]
    TEST_RUN --> PLAYWRIGHT_RUN[Playwright Execute]
    
    STORE_CTX --> FORMAT_RESP[Format Response]
    QUERY_PG --> FORMAT_RESP
    QUERY_CHROMA --> LLM_GEN[LLM Generation]
    GITHUB_MCP --> FORMAT_RESP
    PLAYWRIGHT_GEN --> FORMAT_RESP
    PLAYWRIGHT_RUN --> UPLOAD_ARTIFACTS[Upload Artifacts to Lark]
    
    LLM_GEN --> FORMAT_RESP
    UPLOAD_ARTIFACTS --> FORMAT_RESP
    
    FORMAT_RESP --> SAVE_CONV[Save to PostgreSQL]
    SAVE_CONV --> SEND_LARK[Send to Lark Bot]
    SEND_LARK --> END([User Receives Response])
    
    style START fill:#37A533,stroke:#1E651C,color:#F9F9F9
    style END fill:#37A533,stroke:#1E651C,color:#F9F9F9
    style ROUTE fill:#1E651C,stroke:#111613,color:#F9F9F9
    style FORMAT_RESP fill:#1E651C,stroke:#111613,color:#F9F9F9
```

---

## 7. Functional Requirements

### 7.1 Lark Bot Interface

- FR‑LARK‑01: Bot receives and validates webhook events from Lark (message.receive, button.click).
- FR‑LARK‑02: Bot authenticates users via Lark OAuth/SSO; extracts user_id, job_title for RBAC.
- FR‑LARK‑03: Bot supports slash commands:
  - /issue <id> - Load specific issue from Lark Base
  - /search <query> - Search past conversations
  - /help - Display available commands and usage
- FR‑LARK‑04: Bot displays interactive cards for:
  - Issue selection (searchable list with filters)
  - Test execution controls (Run, Edit Parameters, Save)
  - Document citation cards with source links
- FR‑LARK‑05: Bot formats responses with:
  - Markdown for text formatting
  - Code blocks with syntax highlighting for scripts
  - Numbered lists for step-by-step instructions
  - Interactive buttons for actions
- FR‑LARK‑06: Bot handles @mention escalations:
  - Compile conversation context, retrieved docs, test artifacts
  - Notify mentioned developer with summary card
  - Log escalation in PostgreSQL
- FR‑LARK‑07: Bot supports file attachments (test artifacts, logs, screenshots).
- FR‑LARK‑08: Bot maintains conversation context within Lark thread (no separate session management needed).
- FR‑LARK‑09: Bot provides typing indicators and streaming responses for long-running operations.
  
### 7.2 Admin Web Console

- FR‑ADMIN‑01: Separate web application accessible at dedicated URL (e.g., admin.projectclover.internal).
- FR‑ADMIN‑02: Email/password authentication; session management with JWT tokens; password reset flow.
- FR‑ADMIN‑03: Services Dashboard:
  - Status cards (UP/DEGRADED/DOWN) with color coding
  - Last heartbeat timestamp
  - Response time metrics (p50, p95, p99)
  - Error rate charts
  - Quick links to logs and documentation
- FR‑ADMIN‑04: Key Management Page:
  - CRUD operations for API keys
  - Environment scope selector (dev/staging/prod)
  - Service scope selector (agent/ingestion/lark/github)
  - Masked key display (show last 4 characters)
  - Key rotation with audit trail
  - Ability to notify services of new keys
  - Export audit logs
- FR‑ADMIN‑05: Knowledge Base Page:
  - Document upload interface (drag-and-drop + file picker)
  - Supported formats: PDF, DOCX, PPTX
  - Configurable metadata fields (system, module, version, tags)
  - Ingestion progress tracking with real-time updates
  - Document list with search and filters
  - Delete/rollback operations
  - Auto-sync metadata to Lark Base
- FR‑ADMIN‑06: User Management Page:
  - List all users with status, role, last active timestamp
  - Invite users by email with role assignment
  - Deactivate/reactivate users
  - View user activity logs
  - Export audit logs (CSV/JSON)
  - For Lark-authenticated users: display and sync job titles
- FR‑ADMIN‑07: Telemetry Dashboard:
  - Query volume over time
  - Response time distributions
  - RAG retrieval accuracy metrics
  - Test execution success rates
  - User engagement metrics
  - System resource utilization
    
### 7.3 Issue Context & Lark Base Integration

- FR‑BASE‑01: Agent can fetch issue records from Lark Base via:
  - Direct ID lookup (/issue ISSUE-1234)
  - Search/filter query (interactive card)
  - Smart link detection (auto-parse Base URLs in messages)
- FR‑BASE‑02: Issue context includes:
  - Issue ID, title, description
  - System, module, version
  - Status, priority, assigned user
  - Creation and update timestamps
  - Related attachments (if any)
- FR‑BASE‑03: Issue context retained throughout conversation thread.
- FR‑BASE‑04: Bot can display multiple issues if needed (comparison scenarios).
- FR‑BASE‑05: Document ingestion metadata synced to Lark Base:
  - Document name, format, size
  - Ingestion timestamp and status
  - Chunk count, embedding model used
  - ChromaDB collection name
  - Uploader (admin user)
- FR‑BASE‑06: Rate-limit handling for Lark Base API calls; caching of frequently accessed records.
  
### 7.4 Retrieval & Knowledge

- FR‑KB‑01: Enhanced document ingestion via Admin console with DeepSeek-OCR processing for complex PDFs, scanned documents, and structured content; configurable chunking strategy.
- FR‑KB‑02: OCR Service integration via Modal.com with A10G GPU instances for scalable, cost-efficient inference.
- FR‑KB‑03: Structured OCR output extraction including tables, charts, formulas, and layout information with ~97% accuracy.
- FR‑KB‑04: Metadata tagging (system/module/version/tags) for precise filtering, including OCR processing metadata.
- FR‑KB‑05: Enhanced ChromaDB hybrid retriever (dense+keyword) with structured OCR data; top‑k configurable; score threshold; deduplication.
- FR‑KB‑06: Citation formatting in Lark messages with document name, page/section, relevance score, and OCR confidence indicators.
- FR‑KB‑07: GitHub MCP for repo search/file fetch; no embeddings; metadata caching in PostgreSQL for telemetry.
- FR‑KB‑08: Search results formatted with inline code snippets and file paths.

### 7.5 OCR Service (DeepSeek-OCR on Modal.com)

- FR‑OCR‑01: FastAPI service deployed on Modal.com with endpoints:
  - POST /ocr - Accept document upload and initiate OCR job
  - GET /result/{job_id} - Retrieve OCR processing results
  - GET /healthz - Health check endpoint
  - GET /metrics - Prometheus-compatible metrics
- FR‑OCR‑02: Asynchronous job queue pattern for OCR processing:
  - Job status tracking (PENDING, PROCESSING, COMPLETED, FAILED)
  - Job metadata stored in PostgreSQL
  - Queue processing with exponential backoff and retry logic
- FR‑OCR‑03: DeepSeek-OCR model inference with A10G GPU:
  - Model loading and caching on Modal volume
  - Batch processing for efficiency
  - Memory-optimized inference pipeline
- FR‑OCR‑04: Structured output generation:
  - Plain text extraction with position coordinates
  - Table detection and extraction (CSV/JSON format)
  - Chart/diagram analysis and description
  - Formula recognition and LaTeX output
  - Layout analysis (headers, paragraphs, lists)
- FR‑OCR‑05: Fallback handling and error recovery:
  - Fallback to PaddleOCR if DeepSeek-OCR fails
  - Cached results for re-processing requests
  - Graceful degradation if Modal service unavailable
- FR‑OCR‑06: Integration with Ingestion Service:
  - Ingestion Service triggers OCR jobs via API calls
  - Results consumed and integrated into chunking pipeline
  - OCR metadata stored for provenance tracking
- FR‑OCR‑07: Performance monitoring and optimization:
  - Processing time tracking per document type/size
  - GPU utilization metrics
  - Cost tracking (Modal compute usage)
  - Accuracy metrics collection

### 7.6 Test Automation (Playwright)

- FR‑TEST‑01: Generate Playwright tests from:
  - Issue context + documentation RAG
  - GitHub repo snippets
  - Natural language test descriptions
- FR‑TEST‑02: Display test script in Lark code block with syntax highlighting.
- FR‑TEST‑03: Interactive test controls via Lark buttons:
  - [▶️ Run Test] - Execute with default parameters
  - [📝 Edit Parameters] - Modify test inputs (base URL, credentials, etc.)
  - [💾 Save to Repo] - (Phase 2) Create PR with test file
- FR‑TEST‑04: Execute tests via Playwright MCP runner in sandboxed environment.
- FR‑TEST‑05: Stream execution status to Lark:
  - "🔄 Running test: Login validation..."
  - "✅ Step 1/5 completed: Navigate to login page"
  - "❌ Step 3/5 failed: Invalid selector '.submit-btn'"
- FR‑TEST‑06: Format test results as structured Lark card:
  - Status badge (✅ PASSED / ❌ FAILED / ⚠️ FLAKY)
  - Duration
  - Steps breakdown with status
  - Error messages (if failed)
  - Attachments: logs, screenshots, videos
- FR‑TEST‑07: Store test runs in PostgreSQL with metadata:
  - Chat ID, user ID, timestamp
  - Test script (full code)
  - Execution parameters
  - Results JSON
  - Artifact URIs (in Lark or object storage)
- FR‑TEST‑08: Allow test re-run with parameter overrides from Lark interface.
  
### 7.7 Conversation Management

- FR‑CONV‑01: Store key conversations in PostgreSQL with fields:
  - conversation_id (unique)
  - lark_chat_id (reference to Lark thread)
  - user_id, user_name, user_role
  - timestamp, updated_at
  - summary (auto-generated for search)
  - messages JSON (array of user/agent messages)
  - context_data JSON (issue context, retrieved docs, test runs)
  - tags (auto or user-assigned)
- FR‑CONV‑02: Auto-summarization: Generate concise summary after conversation reaches threshold (e.g., 10+ messages).
- FR‑CONV‑03: Search functionality:
  - Natural language: "Show conversations about payroll issues last week"
  - Command: /search payroll issues
  - Full-text search on summary and message content
  - Filter by date range, user, tags
- FR‑CONV‑04: Search results formatted as Lark cards:
  - Summary snippet (first 100 chars)
  - Timestamp and participants
  - Key tags/topics
  - Button: [View Full Conversation]
- FR‑CONV‑05: When viewing past conversation:
  - Display full message history in formatted layout
  - Option to "Continue this conversation" (loads context into current thread)
  - Option to share conversation link with colleagues
- FR‑CONV‑06: Conversation retention policy:
  - Keep all conversations indefinitely in PostgreSQL
  - Archive old conversations (>6 months) to separate table for performance
  - Admin can export/delete conversations via web console
    
### 7.8 Authentication & Authorization

- FR‑AUTH‑01: For FCs/Developers (Lark Bot):
  - Lark OAuth 2.0 / SSO authentication
  - Extract user_id, name, email, job_title from Lark profile
  - RBAC based on job_title field:
    - "Functional Consultant" → FC role
    - "Developer" / "Software Engineer" → Developer role
    - Configurable mapping in PostgreSQL
  - Token validation on every webhook event
  - Session tracked by Lark chat context (no separate session management)
- FR‑AUTH‑02: For Admins (Web Console):
  - Separate authentication system (email/password)
  - Passwords hashed with Argon2 or bcrypt
  - JWT tokens for session management
  - Token refresh flow (short-lived access token + refresh token)
  - Password reset via email link
  - MFA optional (Phase 2)
- FR‑AUTH‑03: RBAC Enforcement:
  - Admin: Full access to web console; no direct Lark Bot access
  - FC: Bot access; can reference issues, request docs, escalate to devs
  - Developer: Bot access; can access GitHub MCP, generate/run tests, receive escalations
  - Role permissions stored in PostgreSQL; checked on every operation
- FR‑AUTH‑04: Audit logging for all authentication events:
  - Login/logout timestamps
  - Failed login attempts
  - Role changes
  - API key usage
    

---

## 8. Non‑Functional Requirements

### 8.1 Performance

- Bot Response Time:
  - p95 ≤ 5s for simple queries (direct knowledge, no RAG)
  - p95 ≤ 10s for enhanced RAG queries (ChromaDB retrieval with structured OCR data + LLM generation)
  - p95 ≤ 15s for GitHub MCP queries (repo search + file fetch)
  - p95 ≤ 60s for test generation + execution (stream progress)
- OCR Service Performance:
  - Document processing: ≤2 minutes ingestion-to-embedding time per document
  - DeepSeek-OCR inference: p95 ≤ 30s per page on A10G GPU
  - Modal cold start time: ≤15s for GPU instance initialization
  - OCR accuracy: ≥97% on complex documents (tables, charts, formulas)
- Admin Console:
  - Page load time ≤ 2s (initial load)
  - Document upload: handle files up to 100MB; progress indicator with OCR status
  - Dashboard metrics refresh every 30s (auto-polling)
  - OCR job queue status updated in real-time
- Database:
  - ChromaDB query latency p95 ≤ 500ms (including structured OCR data)
  - PostgreSQL query latency p95 ≤ 100ms
  - Conversation search results returned within 2s
  - OCR job status queries p95 ≤ 50ms
    
### 8.2 Scalability

- Concurrent Users:
  - Support 100+ concurrent Lark Bot conversations
  - Admin console: 5-10 concurrent admin users
- Throughput:
  - Handle 1000+ messages/day via Lark Bot
  - Support 100+ document ingestion jobs/day with OCR processing
  - Execute 100+ Playwright tests/day
  - OCR processing: 500+ pages/day on Modal A10G instances
- OCR Service Scaling:
  - Dynamic GPU scaling via Modal job queue and autoscaling
  - Multiple A10G instances for parallel processing
  - Queue depth monitoring and auto-scaling triggers
- Storage:
  - ChromaDB: 200,000+ document chunks (including enhanced OCR content)
  - PostgreSQL: 1M+ message records; 10K+ conversations; 50K+ OCR job records
  - Lark Base: 10K+ issue records; 2K+ document metadata records
  - Modal volume storage: Model weights and intermediate results caching
    
### 8.3 Reliability

- Availability:
  - Agent Orchestrator: 99.5% uptime (monthly)
  - Lark Bot webhook endpoint: 99.9% uptime
  - Admin Console: 99% uptime (non-critical)
  - OCR Service (Modal): 99% uptime (managed Modal infrastructure)
- Fault Tolerance:
  - Webhook retries with exponential backoff (Lark platform handles)
  - Graceful degradation if ChromaDB unavailable (fallback to search with no RAG)
  - MCP connection failures logged; user notified in Lark
  - Database connection pooling with automatic reconnection
  - OCR Service fallback: PaddleOCR if DeepSeek-OCR fails; cached results for re-processing
  - Modal service unavailable: graceful degradation with basic text extraction
- Data Durability:
  - PostgreSQL: Daily backups + PITR (point-in-time recovery)
  - ChromaDB: Volume snapshots daily
  - Lark Base: Managed by Lark platform (enterprise-grade durability)
  - Modal: Persistent volumes for model weights and intermediate results
    
### 8.4 Security

- Authentication:
  - Lark OAuth 2.0 with token validation on every request
  - Admin console: Argon2 password hashing; JWT with short TTL
  - API keys stored as references only; secrets in vault
- Authorization:
  - Role-based access control enforced at API layer
  - Principle of least privilege for service accounts
- Data Protection:
  - Encryption in transit: TLS 1.3 for all external communications
  - Encryption at rest: PostgreSQL (LUKS), ChromaDB (volume encryption)
  - PII minimization: Only store necessary user data
  - Redaction of sensitive data in logs
- Network Security:
  - Webhook endpoint behind API gateway with rate limiting
  - Admin console behind VPN or IP whitelist
  - Internal services in private VPC/subnet
- Secrets Management:
  - API keys, tokens, passwords stored in HashiCorp Vault or AWS Secrets Manager
  - Rotation policy: API keys every 90 days; admin passwords every 180 days
  - Audit trail for all secret access
    
### 8.5 Privacy

- Data Collection:
  - Only collect data necessary for functionality
  - User consent for conversation storage (ToS acceptance)
- Data Retention:
  - Conversations: Indefinite (with archival after 6 months)
  - Logs: 90 days (then aggregate/delete)
  - Test artifacts: 30 days
- Data Access:
  - Users can request their data export via bot command: /export my data
  - Admins can view aggregate data only; individual user data requires justification
- Compliance:
  - Internal use only; no external data sharing
  - Compliance with company data governance policies
    
### 8.6 Observability

- Logging:
  - Structured JSON logs with request IDs
  - Log levels: DEBUG, INFO, WARN, ERROR
  - Centralized logging via ELK stack or equivalent
  - Sensitive data redacted automatically
  - OCR processing logs with job IDs and performance metrics
- Metrics:
  - Request counts, latencies, error rates per endpoint
  - Enhanced RAG retrieval metrics: hit rate, avg. relevance score, OCR data impact
  - Test execution metrics: success rate, duration
  - User engagement: messages/day, active users, feature usage
  - OCR Service metrics:
    - Processing time per document type/size
    - GPU utilization and cost tracking
    - Accuracy metrics (confidence scores)
    - Job queue depth and processing throughput
    - Modal infrastructure usage and costs
- Tracing:
  - OpenTelemetry instrumentation across all services
  - Trace webhook event → agent orchestration → tool calls → response
  - Distributed tracing for MCP calls (GitHub, Playwright, Lark)
  - OCR processing traces: ingestion → OCR job → structured output → embedding
- Alerting:
  - Error rate > 5% for 5 minutes → PagerDuty alert
  - Response time p95 > 15s for 10 minutes → Slack alert
  - Service down (health check fail) → Immediate alert
  - Database connection pool exhausted → Warning alert
  - OCR job queue backup (>50 jobs pending) → Warning alert
  - Modal GPU instance failures → Critical alert
    
### 8.7 Maintainability

- Code Quality:
  - Type hints (Python), linting (Ruff/Pylint), formatting (Black)
  - Unit test coverage ≥ 80%
  - Integration tests for critical paths
- Documentation:
  - API documentation (OpenAPI/Swagger)
  - Architecture diagrams (Mermaid/draw.io)
  - Runbooks for common operations (deployment, rollback, incident response)
  - User guides for Admins (web console usage)
- Deployment:
  - Containerized services (Docker)
  - Infrastructure as Code (Terraform/CloudFormation)
  - CI/CD pipeline with automated testing
  - Blue-green or canary deployments for zero-downtime updates
    
### 8.8 Usability

- Lark Bot Experience:
  - Natural language understanding (no rigid command syntax except slash commands)
  - Helpful error messages with suggested actions
  - Typing indicators and progress updates for long operations
  - Onboarding message when user first interacts with bot
- Admin Console:
  - Intuitive navigation with clear labels
  - Responsive design (desktop and tablet)
  - Inline help tooltips and documentation links
  - Keyboard shortcuts for power users
    
### 8.9 Branding Compliance (Direc)

- Admin Web Console:
  - Color ratio 70% Infinite White / 15% Resolute Black or Vanguard Green / 15% Progressive Green
  - Primary: Progressive Green #37A533 for buttons, links, accents
  - Hover/Active: Vanguard Green #1E651C
  - Text: Resolute Black #111613 on light backgrounds
  - Surface: Infinite White #F9F9F9 for backgrounds
  - Typography: Headings – Panton; Body – Quicksand
  - Logo: Direc logo in footer with proper spacing and contrast
  - No gradients; clean, professional design
- Lark Bot Messages:
  - Lark platform controls message styling
  - Use emoji sparingly for status indicators (✅ ❌ 🔄 ⚠️)
  - Code blocks and markdown for readability
  - Brand identity conveyed through bot name, avatar, and tone
    

---

## 9. User Interface Specifications

### 9.1 Lark Bot Interface

#### 9.1.1 Welcome Message (First Interaction)

```
👋 Welcome to Project Clover!

I'm your AI assistant for:
• 📚 Validating issues against documentation
• 🔍 Searching code in GitHub repositories
• 🧪 Generating and running Playwright tests
• 💬 Searching past conversations

**Quick Start:**
• Type `/issue <id>` to load an issue from Lark Base
• Ask me any config or troubleshooting question
• Type `/help` to see all commands

What can I help you with today?
```  

#### 9.1.2 Issue Context Card (After /issue command)

```
📋 Issue Context Added

**Issue ID:** ISSUE-1234
**Title:** Payroll posting failure - GL mapping missing
**System:** PeopleNaveeX | **Module:** Payroll | **Version:** 17.8.6.47
**Status:** Open | **Priority:** High
**Assigned:** John Doe
**Created:** 2025-10-15 | **Updated:** 2025-10-20

**Description:**
Users report that payroll posting fails with error "Account mapping not found". The error occurs when attempting to post payroll for department 'HR-001'.

[View in Lark Base] [Show Related Docs]

How can I help you resolve this issue?
```  

#### 9.1.3 RAG Response Format

```
Based on the documentation, here's how to resolve the GL mapping issue:

**Step 1: Verify Chart of Accounts Setup**
Navigate to Financials > GL Setup > Chart of Accounts and confirm that account codes for payroll posting are defined.
📄 Source: GL_Setup_Guide_v17.pdf (p. 42)

**Step 2: Configure Payroll Mapping**
Go to Payroll > Setup > Account Mapping and create mappings for:
• Salary Expense → Account 5100
• Payroll Liabilities → Account 2200
• Department Code → Cost Center dimension
📄 Source: Payroll_Configuration_Manual_v17.8.pdf (p. 78-79)

**Step 3: Validate Mapping**
Use the "Validate Mappings" tool in Payroll Setup to check for missing entries. Any errors will highlight the specific departments or accounts needing attention.
📄 Source: Payroll_Troubleshooting_Guide.pdf (p. 15)

Would you like me to generate a test script to validate this configuration?
```  

#### 9.1.4 Test Generation & Execution

```
🧪 Playwright Test Generated

**Test Name:** validate_payroll_gl_mapping
**Target:** Payroll posting workflow for department HR-001

```javascript
// Playwright test script (truncated for display)
test('Validate payroll GL mapping for HR-001', async ({ page }) => {
  await page.goto('https://app.example.com/payroll');
  await page.fill('#department', 'HR-001');
  await page.click('#post-payroll');
  await expect(page.locator('.success-msg')).toBeVisible();
});
```/  

[▶️ Run Test] [📝 Edit Parameters] [💾 Save to Repo]

---

User clicks [▶️ Run Test]

🔄 Running test...
✅ Step 1/4: Navigated to payroll module
✅ Step 2/4: Selected department HR-001
✅ Step 3/4: Initiated payroll posting
❌ Step 4/4: FAILED - Expected success message not found

---

Test Result: FAILED ❌
Duration: 12.3s
Error: Timeout waiting for selector '.success-msg' (5000ms)

Captured Artifacts:
📸 Screenshot: [failure_screenshot.png]
📹 Video: [test_recording.webm]
📄 Full Logs: [execution_logs.txt]

The test confirms the issue. The mapping error prevents successful posting.

Would you like me to:
1. Show the GitHub code responsible for this validation
2. Generate a fix suggestion
3. Escalate to a developer
9.1.5 Search Results

🔍 Search Results for "payroll issues"

Found 3 conversations:

---

1. Payroll posting failure - Department HR-001
2025-10-15 14:23 | You, Bot
Issue resolved by configuring GL account mapping. Test passed after fix.
[View Conversation]


2. Payroll calculation discrepancy
2025-10-10 09:15 | You, Bot, @JaneDev
Escalated to Jane (Developer). Root cause: overtime calculation bug in v17.8.5.
[View Conversation]


3. Payroll report export timeout
2025-10-08 16:45 | You, Bot
Resolved by increasing report query timeout in system settings.
[View Conversation]

---

Select a conversation to view details, or refine your search.
```  

### 9.2 Admin Web Console

#### 9.2.1 Login Page

```
┌─────────────────────────────────────────────────────────┐
│                                                           │
│                    [Direc Logo]                          │
│                                                           │
│            Project Clover Admin Console                   │
│                                                           │
│   ┌─────────────────────────────────────────────────┐   │
│   │ Email                                            │   │
│   │ ┌─────────────────────────────────────────────┐ │   │
│   │ │ admin@directech.com                         │ │   │
│   │ └─────────────────────────────────────────────┘ │   │
│   │                                                  │   │
│   │ Password                                         │   │
│   │ ┌─────────────────────────────────────────────┐ │   │
│   │ │ ••••••••                                    │ │   │
│   │ └─────────────────────────────────────────────┘ │   │
│   │                                                  │   │
│   │ [ ] Remember me     Forgot password?            │   │
│   │                                                  │   │
│   │          [Sign In - Progressive Green]          │   │
│   └─────────────────────────────────────────────────┘   │
│                                                           │
│                      Direc Business Technologies Inc.     │
│                                                           │
└─────────────────────────────────────────────────────────┘
```  

#### 9.2.2 Dashboard (Home)

```
┌────────────────────────────────────────────────────────────────────┐
│ [Direc Logo]  Project Clover    Services | Keys | Knowledge | Users│
│                                                        [Profile ▼]   │
├────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  📊 System Overview                                                 │
│                                                                      │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐   │
│  │ Active Users     │  │ Queries Today   │  │ Avg Response    │   │
│  │                  │  │                  │  │                  │   │
│  │      87         │  │      1,243      │  │     4.2s        │   │
│  │  ▲ +12% vs last │  │  ▼ -8% vs last  │  │  ▲ +0.3s vs    │   │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘   │
│                                                                      │
│  🔧 Service Health                                                  │
│                                                                      │
│  ┌─────────────────────────────────────────────────────────────┐  │
│  │ [✅ UP] Agent Orchestrator      Last ping: 5s ago   [Logs] │  │
│  │   p50: 2.1s | p95: 8.3s | p99: 14.2s                       │  │
│  │   Error rate: 0.2% (3/1500 requests)                       │  │
│  └─────────────────────────────────────────────────────────────┘  │
│                                                                      │
│  ┌─────────────────────────────────────────────────────────────┐  │
│  │ [✅ UP] ChromaDB                Last ping: 3s ago   [Logs] │  │
│  │   Query latency p95: 420ms                                  │  │
│  │   Collections: 3 | Documents: 45,231 chunks                │  │
│  └─────────────────────────────────────────────────────────────┘  │
│                                                                      │
│  ┌─────────────────────────────────────────────────────────────┐  │
│  │ [⚠️ DEGRADED] GitHub MCP        Last ping: 45s ago [Logs] │  │
│  │   Experiencing elevated latency (p95: 8.2s, threshold: 5s) │  │
│  │   May impact code search performance                        │  │
│  └─────────────────────────────────────────────────────────────┘  │
│                                                                      │
│  [View All Services →]                                              │
│                                                                      │
│                          Direc Business Technologies Inc. [Logo]    │
└────────────────────────────────────────────────────────────────────┘
```

#### 9.2.3 Knowledge Base Page

```
┌────────────────────────────────────────────────────────────────────┐
│ [Direc Logo]  Knowledge Base    Services | Keys | Knowledge | Users│
│                                                        [Profile ▼]   │
├────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  📚 Document Management                                             │
│                                                                      │
│  ┌─────────────────────────────────────────────────────────────┐  │
│  │  Drag files here or [Browse]                                 │  │
│  │                                                               │  │
│  │  Supported: PDF, DOCX, PPTX | Max size: 50MB                │  │
│  └─────────────────────────────────────────────────────────────┘  │
│                                                                      │
│  Metadata (optional):                                               │
│  System: [PeopleNaveeX ▼]  Module: [Payroll ▼]  Version: [____]   │
│  Tags: [____________________________________________]               │
│                                                                      │
│  [Upload & Ingest - Progressive Green Button]                      │
│                                                                      │
│  ─────────────────────────────────────────────────────────────────  │
│                                                                      │
│  Recent Uploads                                                     │
│                                                                      │
│  🔍 Search: [____________________]  Filter: [All ▼] [Date ▼]      │
│                                                                      │
│  ┌──┬────────────────────────┬────────┬────────┬─────────┬──────┐ │
│  │  │ Document               │ System │ Status │ Date    │      │ │
│  ├──┼────────────────────────┼────────┼────────┼─────────┼──────┤ │
│  │✅│ GL_Setup_Guide_v17.pdf│ PNX    │ Done   │10/20/25 │[Del]│ │
│  │  │ 2.4 MB | 156 chunks   │ GL     │        │14:32    │[⋮]  │ │
│  ├──┼────────────────────────┼────────┼────────┼─────────┼──────┤ │
│  │🔄│ Payroll_Config.docx   │ PNX    │Process.│10/21/25 │[⏸]  │ │
│  │  │ 1.8 MB | 78/120 chunks│ Payroll│ 65%    │09:15    │[⋮]  │ │
│  ├──┼────────────────────────┼────────┼────────┼─────────┼──────┤ │
│  │✅│ API_Reference_v2.pdf  │ Tech   │ Done   │10/19/25 │[Del]│ │
│  │  │ 5.1 MB | 342 chunks   │ API    │        │16:20    │[⋮]  │ │
│  └──┴────────────────────────┴────────┴────────┴─────────┴──────┘ │
│                                                                      │
│  [Load More]                                                        │
│                                                                      │
│                          Direc Business Technologies Inc. [Logo]    │
└────────────────────────────────────────────────────────────────────┘
```

#### 9.2.4 Key Management Page

```
┌────────────────────────────────────────────────────────────────────┐
│ [Direc Logo]  API Keys          Services | Keys | Knowledge | Users│
│                                                        [Profile ▼] │
├────────────────────────────────────────────────────────────────────┤
│                                                                    │
│  🔑 API Key Management                                            |
│                                                                    │
│  Environment: [Production ▼]  Service: [All ▼]  [+ New Key]        │
│                                                                    │
│  ┌──┬───────────┬────────┬──────────┬─────────┬────────┬────────┐  │
│  │  │ Service   │ Scope  │ Key ID   │ Created │ Expiry │        │  │
│  ├──┼───────────┼────────┼──────────┼─────────┼────────┼────────┤  │
│  │✅│ Agent     │ Prod   │ ****0a3f │10/01/25 │01/01/26│[Rotate]│ │
│  │  │           │        │          │         │ (72d)  │[Revoke]│  │
│  ├──┼───────────┼────────┼──────────┼─────────┼────────┼────────┤  │
│  │✅│ Lark MCP  │ Prod   │ ****7b2e │09/15/25 │12/15/25│[Rotate]│ │
│  │  │           │        │          │         │ (55d)  │[Revoke]│  │
│  ├──┼───────────┼────────┼──────────┼─────────┼────────┼────────┤  │
│  │⚠️│ GitHub    │ Prod   │ ****1c9d │08/01/25 │11/01/25│[Rotate]│ │
│  │  │           │        │          │         │ Expired│[Revoke]│  │
│  └──┴───────────┴────────┴──────────┴─────────┴────────┴────────┘  │
│                                                                    │
│  Recent Activity                                                   │
│  • 10/21 09:23 - Admin (you) rotated Agent key for Production      │
│  • 10/20 14:15 - Admin (Sarah) created Lark MCP key for Staging    │
│  • 10/19 11:47 - System revoked expired Playwright key             │
│                                                                    │
│  [Export Audit Log]                                                │
│                                                                    │
│                          Direc Business Technologies Inc. [Logo]   │
└────────────────────────────────────────────────────────────────────┘
```


---
## 10. Data Models

### 10.1 PostgreSQL Schema

#### 10.1.1 Users Table

```sql
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255), -- NULL for Lark-authenticated users
    full_name VARCHAR(255) NOT NULL,
    role VARCHAR(50) NOT NULL, -- 'admin', 'fc', 'developer'
    lark_user_id VARCHAR(100) UNIQUE, -- Lark user ID for OAuth users
    lark_job_title VARCHAR(100), -- For RBAC mapping
    status VARCHAR(20) DEFAULT 'active', -- 'active', 'inactive', 'deactivated'
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    last_login_at TIMESTAMP,
    INDEX idx_email (email),
    INDEX idx_lark_user_id (lark_user_id),
    INDEX idx_role (role)
);
```


#### 10.1.2 Conversations Table

```sql
CREATE TABLE conversations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    lark_chat_id VARCHAR(100), -- Reference to Lark thread
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    summary TEXT, -- Auto-generated summary for search
    tags TEXT[], -- Array of tags
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    archived_at TIMESTAMP, -- NULL if active
    INDEX idx_user_id (user_id),
    INDEX idx_lark_chat_id (lark_chat_id),
    INDEX idx_created_at (created_at),
    INDEX idx_tags USING GIN(tags) -- Full-text search on tags
);
```

#### 10.1.3 Messages Table

```sql
CREATE TABLE messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    conversation_id UUID REFERENCES conversations(id) ON DELETE CASCADE,
    role VARCHAR(20) NOT NULL, -- 'user', 'agent'
    content TEXT NOT NULL,
    tool_calls JSONB, -- Array of tool invocations
    sources JSONB, -- Array of citations/sources
    context_data JSONB, -- Issue context, retrieved docs, etc.
    created_at TIMESTAMP DEFAULT NOW(),
    INDEX idx_conversation_id (conversation_id),
    INDEX idx_created_at (created_at)
);
```

#### 10.1.4 API Keys Table

```sql
CREATE TABLE api_keys (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    service VARCHAR(50) NOT NULL, -- 'agent', 'lark', 'github', 'playwright'
    environment VARCHAR(20) NOT NULL, -- 'dev', 'staging', 'prod'
    key_ref VARCHAR(255) NOT NULL, -- Reference to vault (not the actual secret)
    created_by UUID REFERENCES users(id),
    created_at TIMESTAMP DEFAULT NOW(),
    expires_at TIMESTAMP,
    revoked_at TIMESTAMP, -- NULL if active
    status VARCHAR(20) DEFAULT 'active', -- 'active', 'expired', 'revoked'
    INDEX idx_service_env (service, environment),
    INDEX idx_status (status)
);
```

#### 10.1.5 Document Ingest Jobs Table

```sql
CREATE TABLE doc_ingest_jobs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    filename VARCHAR(255) NOT NULL,
    file_size_bytes INT,
    format VARCHAR(10), -- 'pdf', 'docx', 'pptx'
    metadata JSONB, -- system, module, version, tags
    status VARCHAR(20) DEFAULT 'pending', -- 'pending', 'processing', 'completed', 'failed'
    chunks_total INT,
    chunks_processed INT,
    chromadb_collection VARCHAR(100),
    lark_base_record_id VARCHAR(100), -- Reference to synced Lark Base record
    error_message TEXT,
    created_by UUID REFERENCES users(id),
    created_at TIMESTAMP DEFAULT NOW(),
    started_at TIMESTAMP,
    finished_at TIMESTAMP,
    INDEX idx_status (status),
    INDEX idx_created_at (created_at)
);
```

#### 10.1.6 Test Runs Table

```sql
CREATE TABLE test_runs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    conversation_id UUID REFERENCES conversations(id) ON DELETE SET NULL,
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    test_name VARCHAR(255),
    test_script TEXT, -- Full Playwright test code
    execution_params JSONB, -- Base URL, credentials, etc.
    status VARCHAR(20) DEFAULT 'pending', -- 'pending', 'running', 'passed', 'failed', 'flaky'
    duration_ms INT,
    result_json JSONB, -- Detailed results, steps, errors
    artifacts_uris TEXT[], -- Array of URIs for logs, screenshots, videos
    created_at TIMESTAMP DEFAULT NOW(),
    started_at TIMESTAMP,
    finished_at TIMESTAMP,
    INDEX idx_conversation_id (conversation_id),
    INDEX idx_user_id (user_id),
    INDEX idx_status (status),
    INDEX idx_created_at (created_at)
);
```

#### 10.1.7 Audit Logs Table

```sql
CREATE TABLE audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    action VARCHAR(100) NOT NULL, -- 'login', 'logout', 'key_rotate', 'doc_upload', etc.
    resource_type VARCHAR(50), -- 'api_key', 'document', 'user', etc.
    resource_id VARCHAR(255),
    details JSONB, -- Additional context
    ip_address INET,
    user_agent TEXT,
    created_at TIMESTAMP DEFAULT NOW(),
    INDEX idx_user_id (user_id),
    INDEX idx_action (action),
    INDEX idx_created_at (created_at)
);
```

### 10.2 ChromaDB Collections

#### 10.2.1 docs_main Collection

```json
{
    "name": "docs_main",
    "metadata": {
        "domain": "direc_internal",
        "version": "1.0"
    },
    "documents": [
        {
            "id": "doc-001-chunk-001",
            "document": "Payroll posting requires proper GL account mapping...",
            "metadata": {
                "source_filename": "Payroll_Config_v17.8.pdf",
                "source_uri": "s3://docs/payroll_config_v17.8.pdf",
                "system": "PeopleNaveeX",
                "module": "Payroll",
                "version": "17.8.6.47",
                "page": 42,
                "ingest_job_id": "uuid-xxx",
                "ingested_at": "2025-10-20T14:32:00Z"
            },
            "embedding": [0.123, 0.456, ...] // Optional (auto-generated if not provided)
        }
    ]
}
```

### 10.3 Lark Base Schema

#### 10.3.1 Issues Table (Pre-existing)

| Field Name | Type | Description |
|------------|------|-------------|
| Issue ID | Text | Unique identifier (e.g., ISSUE-1234) |
| Title | Text | Brief description |
| Description | Long Text | Detailed issue description |
| System | Select | PeopleNaveeX, SAP B1, Custom, etc. |
| Module | Select | Payroll, GL, AR, AP, etc. |
| Version | Text | Software version |
| Status | Select | Open, In Progress, Resolved, Closed |
| Priority | Select | Low, Medium, High, Critical |
| Assigned To | Person | User assigned to issue |
| Reporter | Person | User who reported issue |
| Created At | Date | Timestamp |
| Updated At | Date | Timestamp |
| Attachments | Attachment | Related files |


#### 10.3.2 Document Metadata Table (New)

| Field Name | Type | Description |
|------------|------|-------------|
| Document ID | Text | UUID from doc_ingest_jobs |
| Filename | Text | Original filename |
| File Size | Number | Size in bytes |
| Format | Select | PDF, DOCX, PPTX |
| System | Select | Related system |
| Module | Select | Related module |
| Version | Text | Document version |
| Tags | Multi-select | Searchable tags |
| Status | Select | Pending, Processing, Completed, Failed |
| Chunks Count | Number | Total chunks in ChromaDB |
| ChromaDB Collection | Text | Collection name |
| Uploaded By | Person | Admin user |
| Uploaded At | Date | Timestamp |
| Ingestion Duration | Number | Seconds |


---
## 11. API Specifications

### 11.1 Lark Bot Webhook Endpoint

### POST /webhooks/lark/events

Description: Receives webhook events from Lark platform (message.receive, card.action, etc.)

Headers:
- X-Lark-Signature: Signature for webhook validation
- X-Lark-Request-Timestamp: Timestamp
- X-Lark-Request-Nonce: Nonce
  
Request Body (Message Receive Event):
```json
{
  "schema": "2.0",
  "header": {
    "event_id": "xxx",
    "event_type": "im.message.receive_v1",
    "create_time": "1609234567890",
    "token": "verification_token",
    "app_id": "cli_xxx"
  },
  "event": {
    "sender": {
      "sender_id": {
        "user_id": "ou_xxx",
        "open_id": "ou_xxx"
      },
      "sender_type": "user"
    },
    "message": {
      "message_id": "om_xxx",
      "chat_id": "oc_xxx",
      "chat_type": "p2p",
      "message_type": "text",
      "content": "{\"text\":\"Help me with ISSUE-1234\"}"
    }
  }
}
```

Response:
```json
{
  "challenge": "..." // For URL verification
}
```

Processing Flow:
1. Validate signature
2. Handle URL verification (first-time setup)
3. Parse event type and extract message content
4. Authenticate user via Lark user_id
5. Check RBAC based on job_title
6. Route to Agent Orchestrator
7. Return 200 OK immediately (async processing)
  
## 11.2 Agent Orchestrator Internal API

#### POST /agent/invoke

Description: Internal API for agent orchestration (called from webhook handler)

Request Body:

```json
{
  "user_id": "uuid-xxx",
  "user_role": "fc",
  "lark_chat_id": "oc_xxx",
  "message": "Help me with ISSUE-1234",
  "context": {
    "issue_id": "ISSUE-1234", // If parsed from message
    "conversation_history": [] // Recent messages from PostgreSQL
  }
}
```

Response:

```json
{
  "agent_response": "I'll help you with ISSUE-1234. Let me fetch the details...",
  "actions": [
    {
      "type": "fetch_issue",
      "issue_id": "ISSUE-1234"
    },
    {
      "type": "rag_query",
      "query": "payroll posting GL mapping",
      "top_k": 5
    }
  ],
  "conversation_id": "uuid-yyy"
}
```

### 11.3 Admin Console API

#### GET /admin/services/health

Description: Get health status of all services

Authentication: JWT (Admin role required)

Response:
```json
{
  "services": [
    {
      "name": "Agent Orchestrator",
      "status": "UP",
      "last_ping": "2025-10-21T10:30:00Z",
      "metrics": {
        "p50_latency_ms": 2100,
        "p95_latency_ms": 8300,
        "p99_latency_ms": 14200,
        "error_rate": 0.002
      }
    },
    {
      "name": "ChromaDB",
      "status": "UP",
      "last_ping": "2025-10-21T10:29:57Z",
      "metrics": {
        "query_latency_p95_ms": 420,
        "collections": 3,
        "total_chunks": 45231
      }
    },
    {
      "name": "GitHub MCP",
      "status": "DEGRADED",
      "last_ping": "2025-10-21T10:29:15Z",
      "metrics": {
        "p95_latency_ms": 8200,
        "threshold_ms": 5000
      },
      "alert": "Elevated latency may impact code search"
    }
  ]
}
```

#### POST /admin/documents/upload

Description: Upload document for ingestion

Authentication: JWT (Admin role required)

Request Body (multipart/form-data):
- file: Binary file (PDF/DOCX/PPTX)
- metadata: JSON string

```json
{
  "system": "PeopleNaveeX",
  "module": "Payroll",
  "version": "17.8.6.47",
  "tags": ["configuration", "gl-mapping"]
}
```
  
Response:
```json
{
  "job_id": "uuid-xxx",
  "status": "pending",
  "filename": "Payroll_Config_v17.8.pdf",
  "estimated_duration_seconds": 120
}```

#### GET /admin/documents/jobs/{job_id}

Description: Get ingestion job status

Authentication: JWT (Admin role required)

Response:
```json
{
  "job_id": "uuid-xxx",
  "status": "processing",
  "filename": "Payroll_Config_v17.8.pdf",
  "chunks_total": 120,
  "chunks_processed": 78,
  "progress_percent": 65,
  "started_at": "2025-10-21T09:15:00Z",
  "estimated_completion": "2025-10-21T09:17:00Z"
}
```

#### POST /admin/keys/rotate

Description: Rotate API key for a service and environment

Authentication: JWT (Admin role required)

Request Body:
```json
{
  "service": "agent",
  "environment": "prod",
  "expires_in_days": 90
}
```

Response:
```json
{
  "key_id": "uuid-xxx",
  "key_ref": "vault-ref-xxx",
  "service": "agent",
  "environment": "prod",
  "created_at": "2025-10-21T10:35:00Z",
  "expires_at": "2026-01-19T10:35:00Z",
  "audit_id": "audit-uuid-yyy"
}
```

---
## 12. Integration Specifications

### 12.1 Lark Platform Integration

#### 12.1.1 Lark App Configuration

**App Type:** Custom Enterprise App  
**Capabilities:**
- Bot (for messaging)
- Base API (for issue and document metadata access)
- OAuth 2.0 (for user authentication)

**Required Permissions:**
- `im:message` (Send and receive messages)
- `im:message.p2p` (Private chat)
- `im:message.group` (Group chat)
- `im:chat` (Access chat info)
- `contact:user.base` (Read user basic info)
- `contact:user.employee` (Read user employment info for job_title)
- `bitable:app` (Read Lark Base data)
- `drive:file` (Upload/download files for artifacts)

**Webhook Events:**
- `im.message.receive_v1` (User sends message to bot)
- `card.action.trigger` (User clicks button on interactive card)

**OAuth Redirect URI:** `https://agent.projectclover.internal/auth/lark/callback`

#### 12.1.2 Lark Base API Usage

**Endpoint:** `https://open.larksuite.com/open-apis/bitable/v1/apps/{app_token}/tables/{table_id}/records`

**Authentication:** Tenant access token (for bot) or User access token (for user-scoped queries)

**Example: Fetch Issue by ID**
```bash
GET /open-apis/bitable/v1/apps/{app_token}/tables/{issues_table_id}/records/search
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "filter": {
    "conjunction": "and",
    "conditions": [
      {
        "field_name": "Issue ID",
        "operator": "is",
        "value": ["ISSUE-1234"]
      }
    ]
  }
}
```

**Response:**
```json
{
  "code": 0,
  "msg": "success",
  "data": {
    "items": [
      {
        "record_id": "recXXX",
        "fields": {
          "Issue ID": "ISSUE-1234",
          "Title": "Payroll posting failure",
          "Description": "Users report that payroll posting fails...",
          "System": "PeopleNaveeX",
          "Module": "Payroll",
          "Status": "Open",
          "Priority": "High"
        }
      }
    ]
  }
}
```

**Rate Limits:**
- Tenant access token: 100 requests/minute
- User access token: 50 requests/minute
- Implement exponential backoff for retries
- Cache frequently accessed records (TTL: 5 minutes)
  
#### 12.1.3 Lark Messaging API

**Send Message Endpoint:** `POST /open-apis/im/v1/messages`

**Example: Send Text Message**
```bash
POST /open-apis/im/v1/messages?receive_id_type=chat_id
Authorization: Bearer {bot_token}
Content-Type: application/json

{
  "receive_id": "oc_xxx",
  "msg_type": "text",
  "content": "{\"text\":\"Based on the documentation, here's how to resolve...\"}"
}
```

**Example: Send Interactive Card**
```bash
POST /open-apis/im/v1/messages?receive_id_type=chat_id
Authorization: Bearer {bot_token}
Content-Type: application/json

{
  "receive_id": "oc_xxx",
  "msg_type": "interactive",
  "content": "{\"type\":\"template\",\"data\":{\"template_id\":\"ctp_xxx\",\"template_variable\":{...}}}"
}
```

**Example: Upload File**
```bash
POST /open-apis/im/v1/files
Authorization: Bearer {bot_token}
Content-Type: multipart/form-data

file_type=stream
file_name=test_results.log
file={binary_data}
```

### 12.2 GitHub MCP Integration

**MCP Server:** `@modelcontextprotocol/server-github`

**Configuration:**
```json
{
  "mcpServers": {
    "github": {
      "command": "npx",
      "args": [
        "-y",
        "@modelcontextprotocol/server-github",
        "--owner", "DirectBusinessTech",
        "--repo", "peoplenavex-backend"
      ],
      "env": {
        "GITHUB_TOKEN": "${GITHUB_TOKEN}"
      }
    }
  }
}
```

**Available Tools:**
- `github_search_code`: Search code in repository
- `github_get_file_contents`: Retrieve file contents
- `github_list_commits`: List recent commits
- `github_get_issue`: Get issue details (if using GitHub Issues)

**Usage Example:**
```python
# Agent invokes GitHub MCP tool
result = await mcp_client.call_tool(
    server="github",
    tool="github_search_code",
    arguments={
        "query": "function validatePayrollPosting",
        "path": "src/payroll"
    }
)
```

**Response Caching:**
- Cache file contents for 5 minutes (frequently accessed files)
- Cache search results for 1 minute
- Store metadata (file paths, line ranges) in PostgreSQL for telemetry
  
### 12.3 Playwright MCP Integration

**MCP Server:** `@modelcontextprotocol/server-playwright`

**Configuration:**
```json
{
  "mcpServers": {
    "playwright": {
      "command": "npx",
      "args": [
        "-y",
        "@modelcontextprotocol/server-playwright",
        "--browser", "chromium",
        "--headless"
      ]
    }
  }
}
```

**Available Tools:**
- `playwright_generate`: Generate test script from description
- `playwright_run`: Execute test script
- `playwright_screenshot`: Capture screenshot
- `playwright_record`: Record video of test execution

**Sandbox Environment:**
- Containerized Playwright runner (Docker)
- Network isolation (no access to production systems)
- Resource limits: 2 CPU cores, 4GB RAM, 10-minute timeout
- Cleanup after execution

**Artifact Storage:**
- Screenshots/videos uploaded to Lark via file upload API
- Logs stored in PostgreSQL (test_runs table)
- Large artifacts (>10MB) stored in S3-compatible storage; URI shared  

---
## 13. Deployment Architecture

### 13.1 Infrastructure Components

```
┌─────────────────────────────────────────────────────────────────┐
│                         Cloud/On-Premise                         │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │ Load Balancer / API Gateway                             │   │
│  │ - SSL/TLS termination                                   │   │
│  │ - Rate limiting                                         │   │
│  │ - Request routing                                       │   │
│  └─────────────────────────────────────────────────────────┘   │
│         ↓                              ↓                         │
│  ┌────────────────────┐  ┌────────────────────────────────┐   │
│  │ Admin Console      │  │ Agent Orchestrator             │   │
│  │ (React App)        │  │ (FastAPI)                      │   │
│  │ - Nginx container  │  │ - Multiple replicas (3)        │   │
│  │ - Static assets    │  │ - Auto-scaling (CPU > 70%)     │   │
│  └────────────────────┘  └────────────────────────────────┘   │
│                                  ↓                               │
│                     ┌────────────────────────┐                  │
│                     │ Ingestion Service      │                  │
│                     │ (FastAPI)              │                  │
│                     │ - 2 replicas           │                  │
│                     │ - Queue-based (Celery) │                  │
│                     └────────────────────────┘                  │
│                                                                   │
│  ┌────────────────────────────────────────────────────────┐   │
│  │ Data Layer                                              │   │
│  │                                                          │   │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐   │   │
│  │  │ PostgreSQL  │  │  ChromaDB   │  │ Redis Cache │   │   │
│  │  │ - Primary   │  │ - Persistent│  │ - Session   │   │   │
│  │  │ - Replica   │  │   volume    │  │ - Rate limit│   │   │
│  │  └─────────────┘  └─────────────┘  └─────────────┘   │   │
│  └────────────────────────────────────────────────────────┘   │
│                                                                   │
│  ┌────────────────────────────────────────────────────────┐   │
│  │ Supporting Services                                     │   │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐   │   │
│  │  │ Secrets     │  │ Object      │  │ Monitoring  │   │   │
│  │  │ Vault       │  │ Storage     │  │ Stack       │   │   │
│  │  │ (API keys)  │  │ (Artifacts) │  │ (Prom+Graf) │   │   │
│  │  └─────────────┘  └─────────────┘  └─────────────┘   │   │
│  └────────────────────────────────────────────────────────┘   │
│                                                                   │
└─────────────────────────────────────────────────────────────────┘
```  

### 13.2 Container Specifications

#### Agent Orchestrator (FastAPI)
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**Environment Variables:**
- `DATABASE_URL`: PostgreSQL connection string
- `CHROMADB_URL`: ChromaDB server URL
- `LARK_APP_ID`, `LARK_APP_SECRET`: Lark app credentials
- `GITHUB_TOKEN`: GitHub personal access token
- `OPENAI_API_KEY`: For LLM (if using OpenAI)

**Resources:**
- Requests: 500m CPU, 1GB RAM
- Limits: 2 CPU cores, 4GB RAM
- Replicas: 3 (min), 10 (max)
- Auto-scaling: Target CPU 70%

#### Ingestion Service (FastAPI + Celery)
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
CMD ["celery", "-A", "tasks", "worker", "--loglevel=info"]
```

**Environment Variables:**
- `DATABASE_URL`: PostgreSQL connection string
- `CHROMADB_URL`: ChromaDB server URL
- `REDIS_URL`: Redis broker for Celery
- `LARK_BASE_TOKEN`: Lark Base API token

**Resources:**
- Requests: 1 CPU core, 2GB RAM
- Limits: 2 CPU cores, 4GB RAM
- Replicas: 2 (fixed)

#### Admin Console (Nginx + React)
```dockerfile
# Build stage
FROM node:18 AS build
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build

# Production stage
FROM nginx:alpine
COPY --from=build /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
```

**Resources:**
- Requests: 100m CPU, 256MB RAM
- Limits: 500m CPU, 512MB RAM
- Replicas: 2
  
### 12.3 Database Deployment

#### PostgreSQL
- **Version:** PostgreSQL 15
- **Deployment:** Primary + 1 read replica
- **Backup:** Daily full backup + PITR (7-day retention)
- **Resources:** 4 CPU cores, 16GB RAM, 500GB SSD
- **Connection Pool:** PgBouncer with 100 max connections

#### ChromaDB
- **Version:** ChromaDB 0.6.3
- **Deployment:** Single instance with persistent volume
- **Volume:** 1TB SSD
- **Backup:** Daily volume snapshots
- **Resources:** 2 CPU cores, 8GB RAM

#### Redis
- **Version:** Redis 7
- **Deployment:** Single instance (no persistence needed for cache)
- **Resources:** 1 CPU core, 2GB RAM
  
12.4 Networking

**Internal Network (VPC):**
- Subnet: 10.0.0.0/16
- Agent Orchestrator: 10.0.1.0/24
- Ingestion Service: 10.0.2.0/24
- Databases: 10.0.3.0/24
- No public internet access (NAT gateway for outbound only)

**External Access:**
- Load Balancer: Public IP with SSL/TLS (443)
- Webhook endpoint: `/webhooks/lark/events` (public)
- Admin Console: VPN or IP whitelist (internal access only)

**Firewall Rules:**
- Allow inbound: 443 (HTTPS) from Lark platform IP ranges
- Allow inbound: 443 (HTTPS) from company VPN IP ranges (Admin Console)
- Allow outbound: 443 (HTTPS) to Lark API, GitHub API, OpenAI API
- Deny all other inbound traffic
  

---

## 13. Development & Testing Strategy

### 13.1 Development Phases

**Phase 1: Foundation (Weeks 1-4)**
- Set up infrastructure (PostgreSQL, ChromaDB, Redis)
- Implement Admin Console (authentication, basic UI)
- Implement Ingestion Service (document parsing, chunking, ChromaDB upsert)
- Set up Lark app and webhook receiver
- Basic agent orchestrator (echo bot)

**Phase 2: Core Features (Weeks 5-10)**
- LangGraph agent graph implementation
- RAG pipeline (ChromaDB retrieval + LLM generation)
- Lark Base integration (issue fetching)
- Slash commands (`/issue`, `/search`, `/help`)
- Interactive cards for issue selection
- Conversation storage in PostgreSQL

**Phase 3: Advanced Features (Weeks 11-14)**
- GitHub MCP integration (code search, file retrieval)
- Playwright MCP integration (test generation, execution)
- Test results formatting and artifact upload
- Developer escalation (`@mention` handling)
- Admin Console: Services health, Key management, User management

**Phase 4: Polish & Launch (Weeks 15-16)**
- Performance optimization (caching, indexing)
- Security hardening (penetration testing, secrets rotation)
- User acceptance testing (UAT) with pilot group
- Documentation (user guides, runbooks)
- Production deployment
  
### 13.2 Testing Strategy

#### 13.2.1 Unit Tests
- **Coverage Target:** ≥80% for all services
- **Framework:** pytest (Python), Vitest (React)
- **Scope:**
  - Agent graph nodes (intent parsing, tool invocation, response formatting)
  - Database models and CRUD operations
  - Ingestion pipeline (parsing, chunking, embedding)
  - Authentication and authorization logic

**Example Test:**
```python
def test_issue_context_extraction():
    message = "/issue ISSUE-1234"
    result = extract_issue_id(message)
    assert result == "ISSUE-1234"

def test_rag_retrieval():
    query = "payroll GL mapping"
    results = chromadb_client.query(query, top_k=5)
    assert len(results) > 0
    assert all(r["score"] > 0.5 for r in results)
```

#### 13.2.2 Integration Tests
- **Framework:** pytest with Docker Compose
- **Scope:**
  - Webhook event processing (Lark → Agent Orchestrator → PostgreSQL)
  - End-to-end RAG pipeline (query → ChromaDB → LLM → response)
  - Document ingestion (upload → parse → embed → ChromaDB + Lark Base sync)
  - Test execution (generate → Playwright MCP → results → artifacts)

**Example Test:**
```python
@pytest.mark.integration
def test_e2e_issue_query():
    # Simulate Lark webhook event
    event = {
        "event": {
            "message": {
                "content": "/issue ISSUE-1234"
            },
            "sender": {"user_id": "test_user"}
        }
    }
    response = client.post("/webhooks/lark/events", json=event)
    assert response.status_code == 200
    
    # Verify issue fetched from Lark Base (mock)
    # Verify response sent to Lark (mock)
    # Verify conversation stored in PostgreSQL
```

#### 13.2.3 End-to-End Tests
- **Framework:** Playwright (for Admin Console UI), API tests for bot
- **Scope:**
  - User flows: FC queries issue → receives RAG answer → escalates to Dev
  - Admin flows: Upload document → monitor ingestion → verify in ChromaDB
  - Error scenarios: Invalid issue ID, ChromaDB unavailable, MCP timeout
    
#### 13.2.4 Load Testing
- **Tool:** Locust or K6
- **Scenarios:**
  - 100 concurrent users sending messages to bot
  - 50 document ingestion jobs in parallel
  - 20 concurrent Playwright test executions
- **Metrics:** Response time p95, error rate, database connection pool usage
  
#### 13.2.5 Security Testing
- **Penetration Testing:** Engage external security firm
- **OWASP Top 10:** SQL injection, XSS, CSRF, authentication bypass
- **Secrets Scanning:** TruffleHog, GitGuardian
- **Dependency Vulnerabilities:** Snyk, OWASP Dependency-Check
  
### 13.3 CI/CD Pipeline

```
[Git Push] → [GitHub Actions]
   ↓
[Linting & Formatting] (Ruff, Black, ESLint, Prettier)
   ↓
[Unit Tests] (pytest, Vitest)
   ↓
[Build Docker Images]
   ↓
[Push to Container Registry]
   ↓
[Deploy to Staging]
   ↓
[Integration Tests] (pytest with live services)
   ↓
[E2E Tests] (Playwright, API tests)
   ↓
[Manual Approval] (for Production)
   ↓
[Deploy to Production] (Blue-Green deployment)
   ↓
[Smoke Tests]
   ↓
[Monitor & Alert]
```

---

## 14. Operational Procedures

### 14.1 Deployment Procedure

**Pre-Deployment Checklist:**
- [ ] All tests passing in staging
- [ ] Database migrations tested
- [ ] Secrets rotated (if scheduled)
- [ ] Rollback plan documented
- [ ] Stakeholders notified (maintenance window)

**Deployment Steps:**
1. **Maintenance Mode:** Post announcement in Lark (if downtime expected)
2. **Database Migration:** Run Alembic migrations on primary PostgreSQL
3. **Blue-Green Swap:**
   - Deploy new version to "green" environment
   - Run smoke tests on green
   - Switch load balancer to green
   - Monitor for 15 minutes
   - Keep blue environment for quick rollback (24 hours)
4. **Verification:** Run automated smoke tests, check logs
5. **Announcement:** Notify users that new version is live

**Rollback Procedure:**
1. Switch load balancer back to blue environment
2. Revert database migration (if applicable)
3. Notify stakeholders of rollback
4. Investigate root cause before retry
  
### 14.2 Monitoring & Alerting

**Metrics to Monitor:**
- **Application:**
  - Request rate (requests/second)
  - Response time (p50, p95, p99)
  - Error rate (%)
  - Active users (concurrent)
- **Database:**
  - Connection pool usage (%)
  - Query latency (ms)
  - Replication lag (seconds)
- **Infrastructure:**
  - CPU usage (%)
  - Memory usage (%)
  - Disk I/O (IOPS)
  - Network throughput (Mbps)

**Alerts:**
- **Critical (PagerDuty):**
  - Service down (health check fail)
  - Error rate > 10% for 5 minutes
  - Database connection pool exhausted
- **Warning (Slack):**
  - Error rate > 5% for 5 minutes
  - Response time p95 > 15s for 10 minutes
  - Disk usage > 80%
- **Info (Email):**
  - Nightly backup completion status
  - Weekly metrics summary

**Dashboards:**
- **Executive Dashboard:** High-level metrics (active users, query volume, uptime)
- **Engineering Dashboard:** Detailed metrics (latencies, error traces, resource usage)
- **Admin Dashboard:** Service health (integrated in Admin Console)
  
### 14.3 Incident Response

**Severity Levels:**
- **P0 (Critical):** Service completely down, data loss risk
- **P1 (High):** Major functionality broken, significant user impact
- **P2 (Medium):** Partial functionality degraded, workaround available
- **P3 (Low):** Minor issue, minimal user impact

**Incident Response Process:**
1. **Detection:** Automated alert or user report
2. **Triage:** On-call engineer assesses severity
3. **Response:**
   - P0: Engage entire team, consider rollback
   - P1: Engage relevant team members, investigate root cause
   - P2-P3: Investigate during business hours, schedule fix
4. **Resolution:** Deploy fix or rollback
5. **Post-Incident Review (PIR):** Document root cause, actions taken, prevention measures

**Communication:**
- **Internal:** Slack incident channel, status page
- **External (Users):** Lark bot message (if service down)
  
### 14.4 Backup & Recovery

**Backup Schedule:**
- **PostgreSQL:** Daily full backup at 2 AM UTC, retain 30 days
- **ChromaDB:** Daily volume snapshot at 3 AM UTC, retain 7 days
- **Configuration:** Version-controlled in Git

**Recovery Procedures:**
- **PostgreSQL:** Restore from latest backup + replay WAL logs (PITR)
- **ChromaDB:** Restore from volume snapshot
- **Disaster Recovery:** RTO (Recovery Time Objective): 4 hours, RPO (Recovery Point Objective): 24 hours

**Backup Testing:** Quarterly restore drill to verify backup integrity

---

## 15. Security & Compliance

### 15.1 Authentication & Authorization

**Lark Bot Users (FCs/Developers):**
- **Method:** Lark OAuth 2.0
- **Flow:**
  1. User sends message to bot
  2. Webhook includes `user_id` and `open_id`
  3. Agent validates token with Lark API
  4. Fetches user profile (name, email, job_title)
  5. Maps job_title to role (FC or Developer)
  6. Caches user info in PostgreSQL (5-minute TTL)

**Admin Console Users:**
- **Method:** Email + password (Argon2 hash)
- **Flow:**
  1. User submits credentials
  2. Backend verifies password hash
  3. Issues JWT access token (15-minute TTL)
  4. Issues JWT refresh token (7-day TTL)
  5. Client stores tokens in httpOnly cookies
- **MFA (Phase 2):** TOTP (Google Authenticator, Authy)

**API Keys (Service-to-Service):**
- **Storage:** HashiCorp Vault or AWS Secrets Manager
- **Rotation:** Every 90 days (automated via Admin Console)
- **Scope:** Per environment (dev/staging/prod) and service
  
### 15.2 Data Protection

**Encryption in Transit:**
- **TLS 1.3** for all external communications (Lark, GitHub, OpenAI APIs)
- **Certificate Management:** Let's Encrypt with auto-renewal

**Encryption at Rest:**
- **PostgreSQL:** LUKS encryption on volume
- **ChromaDB:** Volume encryption (cloud provider managed)
- **Backups:** Encrypted before storage (AES-256)

**Data Minimization:**
- Only store necessary user data (no PII beyond name/email)
- Redact sensitive data in logs (passwords, API keys, tokens)

**Access Control:**
- **Principle of Least Privilege:** Services only access data they need
- **Network Segmentation:** Databases in private subnet, no public access
- **Audit Logging:** All data access logged (who, what, when)
  
### 15.3 Vulnerability Management

**Dependency Scanning:**
- **Python:** Safety, Snyk
- **JavaScript:** npm audit, Snyk
- **Docker Images:** Trivy, Clair
- **Frequency:** Daily scans in CI/CD pipeline

**Patching Policy:**
- **Critical vulnerabilities:** Patch within 7 days
- **High vulnerabilities:** Patch within 30 days
- **Medium/Low vulnerabilities:** Patch in next release cycle

**Security Updates:**
- Subscribe to security advisories (GitHub, CVE feeds)
- Test patches in staging before production
  
### 15.4 Compliance

**Internal Policies:**
- Data Governance Policy: Defines data classification, retention, access
- Acceptable Use Policy: Defines proper use of Project Clover
- Incident Response Policy: Outlines procedures for security incidents

**Audit Logs:**
- **Retention:** 1 year
- **Storage:** Immutable log storage (append-only)
- **Access:** Read-only for compliance team

**User Consent:**
- Users accept Terms of Service on first interaction with bot
- Privacy notice explains data collection and usage
  

---

## 16. Maintenance & Support

### 16.1 Scheduled Maintenance

**Frequency:** Monthly (first Sunday, 2 AM - 6 AM UTC)

**Activities:**
- Database maintenance (vacuum, reindex, analyze)
- Certificate renewal (if not automated)
- Dependency updates (security patches)
- Backup restoration testing

**Communication:**
- Announce 1 week in advance via Lark message
- Post maintenance window in Admin Console
- Send reminder 24 hours before
  
### 16.2 User Support

**Support Channels:**
- **Primary:** Lark bot (users can ask `/help` or "How do I...?")
- **Secondary:** IT helpdesk email (for technical issues)
- **Admin:** Direct Slack channel to R&D team

**Escalation:**
- **L1 (User):** Bot provides self-service help
- **L2 (IT Helpdesk):** Basic troubleshooting (password reset, access issues)
- **L3 (R&D Team):** Complex issues, bugs, feature requests

**Response SLA:**
- **P0 (Critical):** Acknowledge within 15 minutes, resolve within 4 hours
- **P1 (High):** Acknowledge within 1 hour, resolve within 8 hours
- **P2 (Medium):** Acknowledge within 4 hours, resolve within 3 days
- **P3 (Low):** Acknowledge within 1 business day, resolve within 2 weeks
  
### 16.3 Documentation

**User Documentation:**
- **Quick Start Guide:** How to interact with Lark bot (for FCs/Devs)
- **Admin Guide:** How to use Admin Console (for Admins)
- **FAQ:** Common questions and troubleshooting tips

**Technical Documentation:**
- **Architecture Diagrams:** System overview, data flow, deployment
- **API Documentation:** OpenAPI/Swagger specs for all APIs
- **Runbooks:** Step-by-step procedures for common operations
- **Development Guide:** How to set up local environment, run tests, contribute

**Location:** Internal wiki or documentation portal


---

## 17. Success Criteria & Metrics

### 17.1 Launch Criteria (Go/No-Go)

**Must-Have:**
- [ ] All P0 and P1 bugs fixed
- [ ] Security audit passed
- [ ] Load testing passed (100 concurrent users)
- [ ] UAT completed with pilot group (10 users)
- [ ] Documentation complete (user guides, runbooks)
- [ ] Monitoring and alerting configured
- [ ] Backup and recovery tested
- [ ] Rollback plan documented

**Nice-to-Have:**
- [ ] All P2 bugs fixed
- [ ] Performance optimization (p95 < 5s)
- [ ] Advanced features (GitHub MCP, Playwright) fully tested

### 17.2 Post-Launch Metrics (First 90 Days)

**Adoption:**
- **Target:** ≥80% weekly active users (FCs + Developers)
- **Measure:** Unique users sending ≥1 message/week

**Engagement:**
- **Target:** ≥10 messages/user/week (average)
- **Measure:** Total messages / unique users

**Self-Service Rate:**
- **Target:** ≥40% of FC inquiries resolved without dev escalation
- **Measure:** (Total queries - escalations) / total queries

**Time to Resolution (TTR):**
- **Target:** ≥30% reduction vs. baseline (pre-Clover)
- **Measure:** Time from issue reported to resolved (tracked in Lark Base)

**User Satisfaction:**
- **Target:** ≥4.0/5.0 average rating
- **Measure:** Monthly survey sent via Lark bot

**System Performance:**
- **Target:** 99.5% uptime, p95 response time ≤ 10s
- **Measure:** Uptime monitoring, response time logs

**Test Automation:**
- **Target:** ≥25% of escalations include auto-generated test by Day 90
- **Measure:** Test runs / total escalations
  
### 17.3 Long-Term Success (6-12 Months)

**Business Impact:**
- **Productivity Gain:** ≥2 hours/week saved per FC (self-service)
- **Cost Savings:** Reduced dev escalations = more dev time for new features
- **Knowledge Retention:** Centralized documentation reduces onboarding time

**System Maturity:**
- **Reliability:** 99.9% uptime
- **Performance:** p95 response time ≤ 5s
- **Scale:** Support 200+ concurrent users, 50K+ documents

**Feature Expansion:**
- **Phase 2:** Auto-PR creation, advanced analytics, MFA
- **Phase 3:** Multi-language support, integration with more tools (Jira, Confluence)
 

---

## 18. Risks & Mitigation

| Risk | Impact | Likelihood | Mitigation |
|------|--------|------------|------------|
| Lark API rate limits exceed capacity | High | Medium | Implement caching, request batching, exponential backoff |
| ChromaDB performance degrades with scale | High | Medium | Optimize indexing, consider sharding or migration to Pinecone/Weaviate |
| LLM API (OpenAI) downtime or cost overruns | High | Low | Implement fallback to local LLM (Llama 3), set budget alerts |
| User adoption lower than expected | High | Medium | Conduct pilot program, gather feedback, iterate quickly |
| Security breach (unauthorized access) | Critical | Low | Regular security audits, penetration testing, least privilege access |
| Data loss (database corruption) | Critical | Low | Automated backups, PITR, quarterly restore drills |
| GitHub MCP rate limits | Medium | Medium | Cache frequent queries, implement request throttling |
| Playwright sandbox escape | High | Low | Use isolated containers, network restrictions, resource limits |
| Admin Console authentication bypass | High | Low | Security audit, MFA (Phase 2), rate limiting on login |
| Lark platform changes break integration | Medium | Medium | Monitor Lark API changelog, maintain test coverage for integration points |


---

## 19. Project Timeline & Deliverables

### 19.1 Timeline Overview

**Project Duration:** 3 weeks (15 working days)  
**Team Structure:**
- 1 Backend Developer (Agent Orchestrator, Ingestion Service)
- 1 Frontend Developer (Admin Console)
- 1 DevOps Engineer (Infrastructure, Deployment)
- 1 QA Engineer (Testing, Documentation)
- 1 Project Lead (Coordination, Reviews)

**Critical Path:**
Week 1: Infrastructure + Core Backend  
Week 2: Integrations + Admin Console  
Week 3: Testing + Polish + Launch

### 19.2 Detailed Daily Schedule

#### **Week 1: Foundation & Core Backend (Days 1-5)**

##### **Day 1 (Monday) - Environment Setup**
**Owner:** DevOps Engineer  
**Deliverables:**
- ✅ Cloud infrastructure provisioned (VPC, subnets, security groups)
- ✅ PostgreSQL database deployed (primary + replica)
- ✅ ChromaDB server deployed with persistent volume
- ✅ Redis cache deployed
- ✅ Secrets Vault configured (HashiCorp Vault or AWS Secrets Manager)
- ✅ Development environments set up for all team members
- ✅ Git repository initialized with branch strategy

**Milestone:** Infrastructure ready for development

---

##### **Day 2 (Tuesday) - Database Schema & Lark App Setup**
**Owner:** Backend Developer + Project Lead  
**Deliverables:**
- ✅ PostgreSQL schema created (all tables from Section 9.1)
- ✅ Alembic migrations configured
- ✅ Database seeded with test data
- ✅ Lark app created and configured in Lark Developer Console
- ✅ Lark app permissions configured (im:message, bitable:app, etc.)
- ✅ Webhook URL registered (placeholder endpoint)
- ✅ Lark Base tables created (Issues, Document Metadata)

**Milestone:** Data layer ready + Lark app configured

---

##### **Day 3 (Wednesday) - Webhook Receiver & Authentication**
**Owner:** Backend Developer  
**Deliverables:**
- ✅ FastAPI webhook receiver service created
- ✅ Webhook signature validation implemented
- ✅ Lark OAuth integration implemented
- ✅ User authentication flow (Lark token validation)
- ✅ RBAC logic (job_title → role mapping)
- ✅ User data cached in PostgreSQL
- ✅ Basic "echo bot" responding to messages

**Testing:**
- Send test message to Lark bot → Receive echo response
- Verify user authentication and role assignment

**Milestone:** Lark bot can receive and respond to messages

---

##### **Day 4 (Thursday) - Ingestion Service Foundation**
**Owner:** Backend Developer  
**Deliverables:**
- ✅ Ingestion FastAPI service created
- ✅ Document parser implemented (PDF/DOCX/PPTX support)
- ✅ Text chunking logic (500 tokens, 50 overlap)
- ✅ Embedding generation (OpenAI API or local model)
- ✅ ChromaDB client integration
- ✅ Document upsert to ChromaDB with metadata
- ✅ Job status tracking in PostgreSQL

**Testing:**
- Upload test PDF → Verify chunks in ChromaDB
- Check job status in PostgreSQL

**Milestone:** Document ingestion pipeline functional

---

##### **Day 5 (Friday) - Agent Orchestrator Setup**
**Owner:** Backend Developer  
**Deliverables:**
- ✅ LangGraph agent graph scaffolding
- ✅ Intent parsing node (slash commands + NLU)
- ✅ Basic RAG retrieval node (ChromaDB query)
- ✅ Response formatting node (Lark message format)
- ✅ Conversation storage in PostgreSQL
- ✅ Integration with webhook receiver

**Testing:**
- Ask bot a question → Retrieve docs from ChromaDB → Receive formatted answer
- Verify conversation stored in PostgreSQL

**Milestone:** Basic RAG pipeline functional (Week 1 Complete)

---

#### **Week 2: Integrations & Admin Console (Days 6-10)**

##### **Day 6 (Monday) - Lark Base Integration**
**Owner:** Backend Developer  
**Deliverables:**
- ✅ Lark Base API client implemented
- ✅ Issue fetching by ID (`/issue` command)
- ✅ Interactive card for issue selection
- ✅ Issue context storage in conversation
- ✅ Smart link detection (auto-parse Base URLs)
- ✅ Rate limiting and caching for Base API

**Testing:**
- `/issue ISSUE-1234` → Bot fetches and displays issue
- Issue context retained in follow-up questions

**Milestone:** Issue context integration complete

---

##### **Day 7 (Tuesday) - GitHub MCP Integration**
**Owner:** Backend Developer  
**Deliverables:**
- ✅ GitHub MCP client configured
- ✅ Code search tool integration
- ✅ File contents retrieval
- ✅ Response caching in PostgreSQL
- ✅ Formatted code snippets in Lark messages

**Testing:**
- "Find the login validation code" → Returns file paths and snippets
- Verify caching works for repeated queries

**Milestone:** GitHub MCP integration complete

---

##### **Day 8 (Wednesday) - Playwright MCP Integration**
**Owner:** Backend Developer + DevOps Engineer  
**Deliverables:**
- ✅ Playwright MCP client configured
- ✅ Test generation tool integration
- ✅ Test execution in sandboxed Docker container
- ✅ Artifact capture (logs, screenshots, videos)
- ✅ Artifact upload to Lark file API
- ✅ Test run tracking in PostgreSQL
- ✅ Interactive buttons for test controls

**Testing:**
- "Generate a test for login" → Displays test script
- Click [▶️ Run] → Executes test → Returns results with artifacts

**Milestone:** Playwright MCP integration complete

---

##### **Day 9 (Thursday) - Admin Console Foundation**
**Owner:** Frontend Developer  
**Deliverables:**
- ✅ React + Vite + Tailwind + shadcn project initialized
- ✅ Direc branding applied (colors, fonts, logo)
- ✅ Login page with email/password authentication
- ✅ JWT token management (access + refresh)
- ✅ Dashboard layout with navigation
- ✅ Services health page (status cards)

**Testing:**
- Admin login → Access dashboard
- View service health status (mocked data)

**Milestone:** Admin Console foundation ready

---

##### **Day 10 (Friday) - Admin Console Core Features**
**Owner:** Frontend Developer + Backend Developer  
**Deliverables:**
- ✅ Knowledge Base page (document upload UI)
- ✅ Document upload API integrated
- ✅ Ingestion progress tracking (real-time updates)
- ✅ Document list with search and filters
- ✅ Key Management page (list, rotate, revoke)
- ✅ User Management page (list, invite, deactivate)
- ✅ Admin API endpoints for all features

**Testing:**
- Upload document → Monitor progress → Verify in ChromaDB
- Rotate API key → Verify service reloads config
- Invite user → Verify email sent (mock)

**Milestone:** Admin Console core features complete (Week 2 Complete)

---

#### **Week 3: Advanced Features, Testing & Launch (Days 11-15)**

##### **Day 11 (Monday) - Conversation Search & Escalation**
**Owner:** Backend Developer  
**Deliverables:**
- ✅ `/search` command implementation
- ✅ Full-text search on conversations (PostgreSQL)
- ✅ Search results formatting with [View] buttons
- ✅ Conversation history retrieval
- ✅ `@mention` detection and escalation logic
- ✅ Escalation bundle compilation
- ✅ Developer notification via Lark DM

**Testing:**
- `/search payroll` → Returns relevant conversations
- `@developer` in chat → Developer receives escalation notification

**Milestone:** Conversation search and escalation complete

---

##### **Day 12 (Tuesday) - Polish & Edge Cases**
**Owner:** Backend Developer + Frontend Developer  
**Deliverables:**
- ✅ Error handling for all user flows
- ✅ Graceful degradation (ChromaDB down, MCP timeout)
- ✅ Rate limiting on webhook endpoint
- ✅ Loading indicators and progress bars
- ✅ Help command (`/help`) with usage guide
- ✅ Auto-summarization for conversations
- ✅ Lark Base metadata sync (document ingestion)

**Testing:**
- Simulate service failures → Verify error messages
- Test rate limiting → Verify backoff behavior

**Milestone:** All edge cases handled

---

##### **Day 13 (Wednesday) - Integration & E2E Testing**
**Owner:** QA Engineer + All Developers  
**Deliverables:**
- ✅ Integration test suite (pytest)
- ✅ E2E test scenarios:
  - FC flow: Issue query → RAG answer → Escalation
  - Developer flow: Code search → Test generation → Execution
  - Admin flow: Document upload → Key rotation → User management
- ✅ Load testing (100 concurrent users)
- ✅ Security testing (OWASP Top 10)
- ✅ Bug fixes from testing

**Testing:**
- Run all automated tests → Verify pass rate ≥95%
- Load test → Verify p95 latency ≤10s

**Milestone:** All testing complete, bugs triaged

---

##### **Day 14 (Thursday) - UAT & Documentation**
**Owner:** Project Lead + QA Engineer  
**Deliverables:**
- ✅ User Acceptance Testing with pilot group (5-10 users)
- ✅ User feedback collected and prioritized
- ✅ Critical bugs fixed
- ✅ User documentation:
  - Quick Start Guide (Lark bot usage)
  - Admin Guide (web console)
  - FAQ
- ✅ Technical documentation:
  - Architecture diagrams finalized
  - API documentation (Swagger)
  - Runbooks (deployment, incident response)
- ✅ Training materials prepared

**Testing:**
- Pilot users complete test scenarios
- Feedback survey (satisfaction, ease of use)

**Milestone:** UAT complete, documentation ready

---

##### **Day 15 (Friday) - Production Deployment & Launch**
**Owner:** DevOps Engineer + Project Lead  
**Deliverables:**
- ✅ Production environment configured
- ✅ Database migrations applied
- ✅ Secrets rotated for production
- ✅ Blue-green deployment executed
- ✅ Smoke tests passed
- ✅ Monitoring and alerting verified
- ✅ Launch announcement posted in Lark
- ✅ Training session for all users
- ✅ On-call rotation established

**Go-Live Checklist:**
- [ ] All P0/P1 bugs resolved
- [ ] Security audit passed
- [ ] Load testing passed
- [ ] UAT feedback addressed
- [ ] Rollback plan documented
- [ ] Team briefed on support procedures

**Milestone:** Project Clover LIVE! 🍀

---

### 19.3 Deliverable Summary by Week

| Week | Key Deliverables | Status Gate |
|------|------------------|-------------|
| **Week 1** | Infrastructure, Database, Webhook Receiver, Ingestion Service, Basic RAG | ✅ Bot can respond to queries with doc retrieval |
| **Week 2** | Lark Base Integration, GitHub MCP, Playwright MCP, Admin Console (80%) | ✅ All integrations functional, Admin can upload docs |
| **Week 3** | Search/Escalation, Polish, Testing, UAT, Documentation, Launch | ✅ Production deployment successful, users onboarded |

### 19.4 Risk Mitigation Schedule

| Risk | Mitigation Schedule |
|------|---------------------|
| **Lark API rate limits** | Day 6: Implement caching and backoff logic |
| **ChromaDB performance issues** | Day 5: Load test with 10K chunks; optimize if needed |
| **MCP integration delays** | Days 7-8: Allocate buffer time; have fallback plan (mock responses) |
| **UAT reveals critical bugs** | Day 14: Reserve day for bug fixes; delay launch if P0 found |
| **Deployment issues** | Day 15 morning: Dry-run deployment in staging; rollback plan ready |


### 19.5 Daily Standup Format

**Time:** 9:00 AM daily  
**Duration:** 15 minutes  
**Attendees:** All team members

**Agenda:**
1. **Yesterday:** What did I complete?
2. **Today:** What will I work on?
3. **Blockers:** Any impediments?
4. **Dependencies:** Waiting on anyone?

**Tracking:** Update project board (Jira/Trello) after standup

### 19.6 Weekly Review Meetings

**Friday End-of-Week Review:**
- **Duration:** 30 minutes
- **Agenda:**
  1. Demo completed features
  2. Review milestone achievements
  3. Identify risks for next week
  4. Adjust plan if needed

**Attendees:** Team + Stakeholders (R&D Head, Supervisors)


---

## 20. Appendix

### 20.1 Glossary

- **FC (Functional Consultant):** User role responsible for business process configuration and support
- **MCP (Model Context Protocol):** Standard protocol for connecting AI models to external tools
- **RAG (Retrieval-Augmented Generation):** Technique combining document retrieval with LLM generation
- **Lark Base:** Lark's database/spreadsheet product (similar to Airtable)
- **ChromaDB:** Open-source vector database for embeddings
- **LangGraph:** Framework for building stateful agent graphs
- **Playwright:** Browser automation framework for testing
  
### 20.2 References

- **Lark Developer Documentation:** https://open.larksuite.com/document
- **ChromaDB Documentation:** https://docs.trychroma.com/
- **LangChain Documentation:** https://python.langchain.com/
- **Playwright Documentation:** https://playwright.dev/
- **MCP Specification:** https://modelcontextprotocol.io/
  
### 20.3 Change Log

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0.0 | 2025-10-19 | R&D AI Systems | Initial release |
| 1.0.1 | 2025-10-19 | R&D AI Systems | GitHub MCP (no embedding), PostgreSQL, Playwright, key rotation |
| 2.0.0 | 2025-10-21 | R&D AI Systems | Major architectural change: Lark Bot interface, separate Admin Console, webhook-based architecture, conversation storage in PostgreSQL |

---

### 21. Approval

**Prepared By:** R&D – AI Systems Group  
**Reviewed By:** _[Name, Title]_  
**Approved By:** _[Name, Title]_  
**Date:** _[Date]_

---

End of Document