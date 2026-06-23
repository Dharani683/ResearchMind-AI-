-- Migration: supabase_multi_doc_phase9.sql
-- Create multi_document_sessions table

CREATE TABLE IF NOT EXISTS multi_document_sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL,
    document_ids JSONB NOT NULL,
    session_type TEXT, -- e.g. 'multi-ask', 'compare', 'multi-summary'
    query TEXT,
    result JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Disable Row Level Security (RLS) for anonymous access
ALTER TABLE multi_document_sessions DISABLE ROW LEVEL SECURITY;

GRANT ALL ON TABLE multi_document_sessions TO anon, authenticated, service_role;
