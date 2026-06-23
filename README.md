# ResearchMind AI — Production-Ready AI Research Platform

ResearchMind AI is an enterprise-grade, high-performance AI research platform designed for searching, analyzing, comparing, and summarizing scientific papers and PDF documents. Powered by a React frontend, FastAPI backend, Supabase database, FAISS vector indexing, Google Gemini AI, and LangGraph multi-agent orchestration, it is built to satisfy elite portfolio, internship, startup, and hackathon requirements.

---

## 🚀 Key Features

*   **Production-Quality UI/UX:** Responsive dark mode layout featuring sleek glassmorphism panels, interactive timeline, and layout grids.
*   **Secure Authentication:** Supabase-backed JSON Web Token (JWT) user accounts with secure validation, expiration controls, and protected front-end routing.
*   **Advanced Document Processing:** Parallelized PDF text extraction, dynamic chunking, and metadata mapping.
*   **FAISS Vector Indexing & RAG:** Local FAISS database storing semantic embeddings with quick RAG queries and exact citation/source tracking.
*   **Multi-Document Cross Analysis:** Ability to query and compare multiple documents, extract similarities, highlight differences, and compile summaries.
*   **LangGraph Multi-Agent Orchestration:** Specialized agents (Supervisor, Researcher, Summary, Report Writer, Note Generator, Question, Presentation, Citation) coordinating workflows for complex research goals.
*   **AI-Powered Research Reports:** Automated generation of Executive Summary, Key Findings, Important Concepts, Technical Insights, and Action Items.
*   **Study Notes Generation:** Auto-generated Quick Notes, Detailed Notes, and Revision Notes from document content.
*   **Interview Question Generator:** Beginner, Intermediate, and Advanced questions with answers and source citations.
*   **Dynamic Outputs:** Automatic generation of premium PPTX presentation decks and clean PDF/DOCX research reports.
*   **Admin Analytics & Observability:** Operation metrics dashboard tracking users, documents, chunks, and token outputs alongside a user activity timeline.
*   **Robust Gemini JSON Parsing:** Safe JSON cleaning with markdown fence stripping, smart-quote normalization, trailing comma removal, and graceful fallback — never crashes on malformed LLM output.
*   **Robust Hardening:** Global error boundaries, structured logging, consistent API response formatting, and fallback strategies.

---

## 🛠️ Tech Stack

*   **Frontend:** React 18, Vite, Vanilla CSS, TailwindCSS, HTML5, Lucide Icons, React Router.
*   **Backend:** FastAPI, Python 3.11+, Uvicorn, Supabase Python Client, JWT Security.
*   **AI Engine:** Google Gemini API, LangGraph (StateGraph), LangChain, HuggingFace SentenceTransformers (local embeddings), FAISS Vector store.
*   **Output Generation:** `python-pptx`, `reportlab`, `python-docx`.
*   **Database:** Supabase (PostgreSQL) with Row Level Security.

---

## 📂 Folder Structure

```
ResearchMind-AI/
├── frontend/
│   ├── src/
│   │   ├── components/       # Shared UI Components (Navbar, ProtectedRoute, SourceViewer)
│   │   ├── context/          # State Contexts (AuthContext)
│   │   ├── pages/            # Page Components (Dashboard, Analytics, Profile, Chat, Agents, ResearchDashboard, etc.)
│   │   ├── services/         # API Clients & Helpers (api.js)
│   │   ├── App.jsx           # Routing Setup
│   │   ├── main.jsx          # Entry point
│   │   └── index.css         # Styling stylesheet
│   ├── index.html
│   └── package.json
│
├── backend/
│   ├── app/
│   │   ├── agents/           # LangGraph Multi-Agent System (Supervisor, Research, Summary, Notes, Question, Report, Presentation, Citation)
│   │   ├── core/             # Configuration, Database, Security, LLM client, JSON Helper
│   │   ├── models/           # Pydantic validation schemas
│   │   ├── routes/           # API routes (Auth, Documents, Analytics, Agents, Outputs, Health)
│   │   ├── services/         # Core business logic (Research Agent, Notes, Interview, PPT, Report, RAG, FAISS, Comparison)
│   │   └── main.py           # Application Entrypoint
│   ├── docs/                 # Platform Architecture Documentation
│   ├── requirements.txt      # Backend Pip Dependencies
│   └── supabase_schema.sql   # SQL DB initialization script
│
├── README.md
└── .gitignore
```

---

## 🏗️ Architecture Overview

```
User Browser
    │
    ▼
React Frontend (Vite)
    │  REST API calls
    ▼
FastAPI Backend
    ├── Auth Routes          → JWT / Supabase Auth
    ├── Document Routes      → Upload, Index, RAG Q&A, Research Report, Notes, Interview Qs
    ├── Agent Routes         → LangGraph Orchestration
    ├── Analytics Routes     → Dashboard Metrics
    └── Output Routes        → PPT / PDF / DOCX Generation
         │
         ├── Supabase (PostgreSQL)  → Document metadata, chunks, sessions, logs
         ├── FAISS (Local)          → Vector index for semantic search
         ├── Google Gemini API      → LLM responses (structured JSON)
         └── HuggingFace            → Sentence embeddings (local, offline)
```

### LangGraph Agent Flow

```
Supervisor Agent
    │
    ├── → Research Agent   (retrieves relevant chunks)
    │       │
    │       ├── → Summary Agent       → Citation Agent → Composer
    │       ├── → Notes Agent         → Citation Agent → Composer
    │       ├── → Question Agent      → Citation Agent → Composer
    │       ├── → Report Agent        → Citation Agent → Composer
    │       └── → Presentation Agent  → Citation Agent → Composer
    │
    └── Composer Agent (final response assembler)
```

---

## ⚙️ Environment Setup & Installation

### Prerequisites

- Python 3.11+
- Node.js 18+
- A [Supabase](https://supabase.com) project
- A [Google AI Studio](https://aistudio.google.com) account for Gemini API key

### Backend Setup

1.  Navigate to the backend directory:
    ```bash
    cd backend
    ```

2.  Create and activate a virtual environment:
    ```bash
    python -m venv venv
    # Windows:
    venv\Scripts\activate
    # macOS/Linux:
    source venv/bin/activate
    ```

3.  Install dependencies:
    ```bash
    pip install -r requirements.txt
    ```

4.  Create a `.env` file in the `backend/` directory:
    ```env
    APP_NAME=ResearchMind AI
    FRONTEND_URL=http://localhost:5173
    SUPABASE_URL=https://your-project.supabase.co
    SUPABASE_KEY=your-supabase-anon-or-service-key
    JWT_SECRET_KEY=your-strong-random-jwt-secret
    JWT_ALGORITHM=HS256
    GEMINI_API_KEY=your-google-gemini-api-key
    ```

5.  Initialize database tables by running the following SQL scripts in your Supabase SQL Editor **in order**:
    - `backend/supabase_schema.sql`
    - `backend/supabase_document_chunks.sql`
    - `backend/supabase_answer_citations.sql`
    - `backend/supabase_research_phase8.sql`
    - `backend/supabase_multi_doc_phase9.sql`
    - `backend/supabase_outputs_phase10.sql`
    - `backend/supabase_agents_phase11.sql`
    - `backend/supabase_production_phase12.sql`

6.  Run the backend server:
    ```bash
    uvicorn app.main:app --reload --port 8000
    ```

### Frontend Setup

1.  Navigate to the frontend directory:
    ```bash
    cd frontend
    ```

2.  Install packages:
    ```bash
    npm install
    ```

3.  Create a `.env` file in the `frontend/` directory:
    ```env
    VITE_API_URL=http://localhost:8000
    ```

4.  Run development server:
    ```bash
    npm run dev
    ```

---

## 🔑 Environment Variables

| Variable | Description | Required |
|---|---|---|
| `SUPABASE_URL` | Your Supabase project URL | ✅ |
| `SUPABASE_KEY` | Supabase anon or service role key | ✅ |
| `JWT_SECRET_KEY` | Secret key for JWT signing | ✅ |
| `JWT_ALGORITHM` | JWT algorithm (default: `HS256`) | ✅ |
| `GEMINI_API_KEY` | Google Gemini API key from AI Studio | ✅ |
| `FRONTEND_URL` | Frontend origin for CORS (e.g. `http://localhost:5173`) | ✅ |
| `APP_NAME` | Application display name | Optional |

---

## 📡 API Endpoints Summary

### Authentication
*   `POST /auth/register` — Create user account
*   `POST /auth/login` — Obtain JWT access token
*   `GET /auth/me` — Retrieve authenticated user info

### Documents & Indexing
*   `GET /documents` — List user documents
*   `POST /documents/upload` — Upload PDF document
*   `GET /documents/{id}` — Get document details
*   `PATCH /documents/{id}/rename` — Rename document
*   `POST /documents/{id}/index` — Build FAISS vector index
*   `POST /documents/{id}/reindex` — Force re-index
*   `DELETE /documents/{id}` — Delete document and all indexed chunks
*   `GET /documents/{id}/download` — Download original uploaded PDF

### Research & AI Analysis
*   `POST /documents/{id}/ask` — RAG question answering
*   `POST /documents/{id}/research-report` — Generate AI research report
*   `POST /documents/{id}/study-notes` — Generate study notes
*   `POST /documents/{id}/interview-questions` — Generate interview questions
*   `GET /documents/{id}/research-history` — Get past reports and notes

### Multi-Document Analysis
*   `POST /documents/multi-search` — Semantic search across multiple documents
*   `POST /documents/multi-ask` — RAG Q&A across multiple documents
*   `POST /documents/compare` — Compare multiple documents
*   `POST /documents/multi-summary` — Combined summary across documents

### Analytics & Activity
*   `GET /analytics/dashboard` — Get dashboard metrics summary
*   `GET /analytics/timeline` — Retrieve user activity logs

### Multi-Agent Workflows
*   `POST /agents/research` — Trigger LangGraph Agent workflow

### Generated Outputs
*   `POST /outputs/generate-ppt` — Compile PPTX slides
*   `POST /outputs/generate-report` — Compile PDF/DOCX report
*   `GET /outputs` — List generated outputs
*   `GET /outputs/{id}/download` — Download PPT/Report

---

## 📸 Screenshots

> The platform features a dark-mode glassmorphism UI with:
> - **Research Dashboard** — Document upload, indexing, RAG Q&A, AI Summary, Notes, Interview Prep
> - **Multi-Document Analysis** — Side-by-side document comparison and cross-document Q&A
> - **Agent Workspace** — LangGraph multi-agent workflow results
> - **Analytics Dashboard** — Usage metrics, document stats, activity timeline
> - **Export Page** — Generate downloadable PPT presentations and PDF/DOCX reports

---

## 🔮 Future Enhancements

1.  **Semantic Index Clustering:** Graph-based index navigation for visualizing inter-document semantic relations.
2.  **Cross-Lingual Retrieval:** Auto-translating non-English PDFs before indexing to query in a unified language.
3.  **Real-Time Token Usage Audits:** Real-time billing-ready telemetry dashboards tracking API cost per research task.
4.  **Local LLM Integration:** Complete offline deployment support using local Ollama instances.
5.  **Collaborative Workspaces:** Shared document libraries and real-time co-research sessions.
6.  **Citation Graph Visualization:** Interactive knowledge graph linking sources across documents.

---

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.

---

## 🤝 Contributing

Pull requests are welcome. For major changes, please open an issue first to discuss what you would like to change.

---

*Built with ❤️ using FastAPI, React, Google Gemini, FAISS, LangGraph, and Supabase.*
