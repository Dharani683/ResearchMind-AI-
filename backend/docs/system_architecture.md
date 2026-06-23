# ResearchMind AI — System & Architecture Documentation

This document describes the high-level design, database schemas, agent workflows, and deployment procedures for ResearchMind AI.

---

## 🏛️ System Architecture

ResearchMind AI follows a modular, decoupled full-stack architecture optimized for private AI research assistants:

```mermaid
graph TD
    User[React Frontend Client] <-->|HTTPS / JSON / JWT| Gateway[FastAPI Backend Server]
    Gateway <-->|SQL Client| Supabase[(Supabase PostgreSQL)]
    Gateway -->|SentenceTransformers| LocalEmbeddings(Local Embedding Engine)
    Gateway -->|FAISS Storage| DiskStorage[Local Disk storage]
    Gateway <-->|LangGraph Engine| MultiAgentSystem[LangGraph Multi-Agent Workflows]
    MultiAgentSystem <-->|Chat Models| OpenAI[OpenAI / LLM API Provider]
```

### 1. Presentation Layer (Frontend)
*   React 18 application built with Vite for optimal development speeds and clean bundle builds.
*   Uses a centralized API service module ([api.js](file:///c:/Users/ASUS/OneDrive/Desktop/ResearchMind-AI-/frontend/src/services/api.js)) configured with request interceptors to automatically append JWT bearer headers.
*   Protects routes using a `<ProtectedRoute>` component mapping state directly from the centralized `AuthContext`.

### 2. Application Layer (Backend)
*   Built using FastAPI, exposing REST endpoints.
*   Standardized error boundaries formatting all exceptions into structured `{"success": false, "message": "...", "error_code": "..."}` JSON payloads.
*   Stateless authentication validated against a cryptographically secured HS256 JWT key on each protected request.

### 3. Data & Indexing Layer
*   **Structured Metadata:** Supabase PostgreSQL houses user credentials, document registries, chunks metadata, chat history records, and operation timelines.
*   **Vector Engine:** SentenceTransformers (`all-MiniLM-L6-v2`) runs locally to compute dense semantic vector embeddings.
*   **Vector Database:** Managed locally via FAISS (Facebook AI Similarity Search) indices saved per document.

---

## 🗄️ Database Design

### Table Schema Definitions

#### 1. `users`
Tracks authenticated user registry data:
*   `id`: UUID (Primary Key, default `gen_random_uuid()`)
*   `name`: TEXT (User Display name)
*   `email`: TEXT (Unique index)
*   `password_hash`: TEXT (Hashed via bcrypt)
*   `role`: TEXT (default `'student'`)
*   `created_at`: TIMESTAMP WITH TIME ZONE (default `NOW()`)
*   `updated_at`: TIMESTAMP WITH TIME ZONE (default `NOW()`)

#### 2. `documents`
Stores file registry references:
*   `id`: UUID (Primary Key)
*   `user_id`: UUID
*   `file_name`: TEXT
*   `file_path`: TEXT
*   `file_size`: INTEGER
*   `content_type`: TEXT
*   `status`: TEXT (default `'pending'`, states: `pending`, `processing`, `completed`, `failed`)
*   `pages_processed`: INTEGER (default `0`)
*   `chunks_created`: INTEGER (default `0`)
*   `created_at`: TIMESTAMP WITH TIME ZONE (default `NOW()`)

#### 3. `activity_logs`
Audit log history for user activity streams:
*   `id`: UUID (Primary Key)
*   `user_id`: UUID
*   `activity_type`: TEXT (e.g. `'upload'`, `'ask'`, `'reindex'`, `'delete'`)
*   `metadata`: JSONB (Stores action-specific context like query details or document names)
*   `created_at`: TIMESTAMP WITH TIME ZONE (default `NOW()`)

---

## 🤖 Agent Architecture (LangGraph Multi-Agent)

ResearchMind AI coordinates complex tasks using a supervisor-agent hierarchy powered by LangGraph:

```mermaid
graph TD
    SupervisorAgent[Supervisor Node] -->|routes to| Researcher[Researcher Node]
    SupervisorAgent -->|routes to| ReportWriter[Report Writer Node]
    SupervisorAgent -->|routes to| NoteGenerator[Note Generator Node]
    Researcher -->|returns result| SupervisorAgent
    ReportWriter -->|returns result| SupervisorAgent
    NoteGenerator -->|returns result| SupervisorAgent
```

1.  **Supervisor Node:** Evaluates the user query, determines which specialized agent is best suited to answer, and routes execution to it.
2.  **Researcher Node:** Queries local document chunks using similarity search and outputs focused summaries.
3.  **Report Writer Node:** Compiles research drafts and compiles them into professional document structure.
4.  **Note Generator Node:** Extracts takeaways, glossaries, and interview questions.

---

## 🚢 Deployment Guide

1.  **Dockerization:** Build a standard Docker container for the FastAPI app. Ensure that local FAISS directory is mounted as a persistent volume.
2.  **State Persistence:** Ensure the FAISS indices folder (`backend/data/faiss`) is mounted to an AWS EBS volume or persistent disk if hosted on cloud platforms like Render or Fly.io.
3.  **Database:** Use Supabase Cloud instance for PostgreSQL tables. Disable row-level security or use authorized API client keys for private requests.
