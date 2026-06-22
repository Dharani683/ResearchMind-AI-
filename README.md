# ResearchMind AI

An AI-powered research assistant that helps you upload, organize, and interact with academic papers through an intelligent chat interface.

**Phase 1** establishes the full-stack foundation with a React frontend and FastAPI backend.

## Tech Stack

### Frontend
- React 18
- Vite
- TailwindCSS
- React Router

### Backend
- FastAPI
- Python
- Uvicorn
- CORS middleware

## Folder Structure

```
researchmind-ai/
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   └── Navbar.jsx
│   │   ├── pages/
│   │   │   ├── Home.jsx
│   │   │   ├── Dashboard.jsx
│   │   │   ├── Upload.jsx
│   │   │   └── Chat.jsx
│   │   ├── services/
│   │   │   └── api.js
│   │   ├── App.jsx
│   │   ├── main.jsx
│   │   └── index.css
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js
│   ├── tailwind.config.js
│   ├── postcss.config.js
│   └── .env.example
│
├── backend/
│   ├── app/
│   │   ├── routes/
│   │   │   └── health.py
│   │   ├── core/
│   │   │   └── config.py
│   │   ├── main.py
│   │   └── __init__.py
│   ├── requirements.txt
│   └── .env.example
│
├── README.md
└── .gitignore
```

## Frontend Setup

1. Navigate to the frontend directory:

   ```bash
   cd frontend
   ```

2. Copy the environment example file:

   ```bash
   cp .env.example .env
   ```

3. Install dependencies:

   ```bash
   npm install
   ```

4. Start the development server:

   ```bash
   npm run dev
   ```

   The frontend will be available at `http://localhost:5173`.

## Backend Setup

1. Navigate to the backend directory:

   ```bash
   cd backend
   ```

2. Create and activate a virtual environment:

   ```bash
   python -m venv venv
   ```

   **Windows:**
   ```bash
   venv\Scripts\activate
   ```

   **macOS/Linux:**
   ```bash
   source venv/bin/activate
   ```

3. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. Copy the environment example file:

   ```bash
   cp .env.example .env
   ```

5. Start the development server:

   ```bash
   uvicorn app.main:app --reload --port 8000
   ```

   The backend will be available at `http://localhost:8000`.

## API Endpoints

| Method | Endpoint  | Response |
|--------|-----------|----------|
| GET    | `/`       | `{ "message": "ResearchMind AI backend is running" }` |
| GET    | `/health` | `{ "status": "healthy", "service": "ResearchMind AI" }` |

Interactive API docs are available at `http://localhost:8000/docs`.

## Manual Testing Checklist

### Backend

- [ ] Start the backend server with Uvicorn
- [ ] Visit `http://localhost:8000/` and confirm the root message response
- [ ] Visit `http://localhost:8000/health` and confirm the health check response
- [ ] Visit `http://localhost:8000/docs` and verify Swagger UI loads

### Frontend

- [ ] Start the frontend dev server with `npm run dev`
- [ ] Confirm the landing page loads at `http://localhost:5173`
- [ ] Verify the navbar displays Home, Dashboard, Upload, and Chat links
- [ ] Navigate to `/dashboard` and confirm the placeholder page renders
- [ ] Navigate to `/upload` and confirm the placeholder page renders
- [ ] Navigate to `/chat` and confirm the placeholder page renders
- [ ] Confirm active nav link highlighting works on each route

### Integration

- [ ] Copy `.env.example` to `.env` in both frontend and backend
- [ ] Confirm CORS allows frontend requests to the backend (no browser CORS errors)
- [ ] Optionally test the API service by calling `api.getHealth()` from the browser console

## What's Next

Phase 2 will add PDF upload, vector search, and AI chat capabilities. Authentication is not included in Phase 1.
