-- =========================================================================
-- ResearchMind AI - Master Database Schema
-- =========================================================================
-- This file consolidates all tables for ResearchMind AI (Phases 1-12).
-- Execute this script in the Supabase SQL Editor to set up the database.
-- =========================================================================

-- 1. Users Table
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT DEFAULT 'student',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 2. Documents Table
CREATE TABLE IF NOT EXISTS documents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    file_name TEXT NOT NULL,
    file_path TEXT NOT NULL,
    file_size INTEGER,
    content_type TEXT,
    status TEXT DEFAULT 'pending',
    pages_processed INTEGER DEFAULT 0,
    chunks_created INTEGER DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 3. Document Chunks Table
CREATE TABLE IF NOT EXISTS document_chunks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id UUID NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    page_number INTEGER NOT NULL,
    chunk_index INTEGER NOT NULL,
    chunk_text TEXT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 4. Chat History Table
CREATE TABLE IF NOT EXISTS chat_history (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    document_id UUID NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    question TEXT NOT NULL,
    answer TEXT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 5. Answer Citations Table
CREATE TABLE IF NOT EXISTS answer_citations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    chat_id UUID REFERENCES chat_history(id) ON DELETE CASCADE,
    document_id UUID REFERENCES documents(id) ON DELETE CASCADE,
    page_number INTEGER NOT NULL,
    chunk_index INTEGER NOT NULL,
    score FLOAT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 6. Research Reports Table
CREATE TABLE IF NOT EXISTS research_reports (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    document_id UUID NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    report_type TEXT, -- e.g. 'research', 'interview_questions'
    content JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 7. Study Notes Table
CREATE TABLE IF NOT EXISTS study_notes (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    document_id UUID NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    notes_type TEXT, -- e.g. 'notes'
    content JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 8. Multi Document Sessions Table
CREATE TABLE IF NOT EXISTS multi_document_sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    document_ids JSONB NOT NULL,
    session_type TEXT, -- e.g. 'multi-ask', 'compare', 'multi-summary'
    query TEXT,
    result JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 9. Generated Outputs Table
CREATE TABLE IF NOT EXISTS generated_outputs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    document_ids JSONB NOT NULL,
    output_type TEXT NOT NULL, -- e.g. 'ppt', 'pdf', 'docx'
    file_name TEXT NOT NULL,
    file_path TEXT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 10. Agent Runs Table
CREATE TABLE IF NOT EXISTS agent_runs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    agent_name TEXT NOT NULL,
    task_type TEXT NOT NULL,
    input JSONB NOT NULL,
    output JSONB NOT NULL,
    execution_time FLOAT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 11. Activity Logs Table
CREATE TABLE IF NOT EXISTS activity_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    activity_type TEXT NOT NULL, -- e.g. 'upload', 'ask', 'report', 'ppt', 'agent', 'delete', 'reindex'
    metadata JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- =========================================================================
-- ROW LEVEL SECURITY (RLS) POLICIES & GRANTS
-- =========================================================================

-- Grant database table access rights to API clients
GRANT ALL ON TABLE users TO anon, authenticated, service_role;
GRANT ALL ON TABLE documents TO anon, authenticated, service_role;
GRANT ALL ON TABLE document_chunks TO anon, authenticated, service_role;
GRANT ALL ON TABLE chat_history TO anon, authenticated, service_role;
GRANT ALL ON TABLE answer_citations TO anon, authenticated, service_role;
GRANT ALL ON TABLE research_reports TO anon, authenticated, service_role;
GRANT ALL ON TABLE study_notes TO anon, authenticated, service_role;
GRANT ALL ON TABLE multi_document_sessions TO anon, authenticated, service_role;
GRANT ALL ON TABLE generated_outputs TO anon, authenticated, service_role;
GRANT ALL ON TABLE agent_runs TO anon, authenticated, service_role;
GRANT ALL ON TABLE activity_logs TO anon, authenticated, service_role;

-- -------------------------------------------------------------------------
-- DEVELOPMENT ONLY: RLS Disabled
-- -------------------------------------------------------------------------
-- Row Level Security (RLS) is disabled below for ease of local development.
-- DO NOT RUN THESE DISABLE STATEMENTS IN A PRODUCTION ENVIRONMENT.

ALTER TABLE users DISABLE ROW LEVEL SECURITY;
ALTER TABLE documents DISABLE ROW LEVEL SECURITY;
ALTER TABLE document_chunks DISABLE ROW LEVEL SECURITY;
ALTER TABLE chat_history DISABLE ROW LEVEL SECURITY;
ALTER TABLE answer_citations DISABLE ROW LEVEL SECURITY;
ALTER TABLE research_reports DISABLE ROW LEVEL SECURITY;
ALTER TABLE study_notes DISABLE ROW LEVEL SECURITY;
ALTER TABLE multi_document_sessions DISABLE ROW LEVEL SECURITY;
ALTER TABLE generated_outputs DISABLE ROW LEVEL SECURITY;
ALTER TABLE agent_runs DISABLE ROW LEVEL SECURITY;
ALTER TABLE activity_logs DISABLE ROW LEVEL SECURITY;

-- -------------------------------------------------------------------------
-- PRODUCTION SECURITY: RLS Policy References (Commented Out)
-- -------------------------------------------------------------------------
-- To secure your database in production, comment out the DISABLE commands above,
-- uncomment the ENABLE commands below, and configure policies for each table.

-- ALTER TABLE users ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE documents ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE document_chunks ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE chat_history ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE answer_citations ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE research_reports ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE study_notes ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE multi_document_sessions ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE generated_outputs ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE agent_runs ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE activity_logs ENABLE ROW LEVEL SECURITY;

-- EXAMPLE PRODUCTION POLICIES:
-- CREATE POLICY "Users can only read and write their own profile data" ON users FOR ALL USING (auth.uid() = id);
-- CREATE POLICY "Users can only read and write their own documents" ON documents FOR ALL USING (auth.uid() = user_id);
-- CREATE POLICY "Users can only read and write their own chunks" ON document_chunks FOR ALL USING (EXISTS (SELECT 1 FROM documents WHERE documents.id = document_id AND documents.user_id = auth.uid()));
-- CREATE POLICY "Users can only read and write their own chat history" ON chat_history FOR ALL USING (auth.uid() = user_id);
-- CREATE POLICY "Users can only read and write their own citations" ON answer_citations FOR ALL USING (EXISTS (SELECT 1 FROM chat_history WHERE chat_history.id = chat_id AND chat_history.user_id = auth.uid()));
-- CREATE POLICY "Users can only read and write their own reports" ON research_reports FOR ALL USING (auth.uid() = user_id);
-- CREATE POLICY "Users can only read and write their own notes" ON study_notes FOR ALL USING (auth.uid() = user_id);
-- CREATE POLICY "Users can only read and write their own sessions" ON multi_document_sessions FOR ALL USING (auth.uid() = user_id);
-- CREATE POLICY "Users can only read and write their own outputs" ON generated_outputs FOR ALL USING (auth.uid() = user_id);
-- CREATE POLICY "Users can only read and write their own agent run history" ON agent_runs FOR ALL USING (auth.uid() = user_id);
-- CREATE POLICY "Users can only read and write their own logs" ON activity_logs FOR ALL USING (auth.uid() = user_id);
