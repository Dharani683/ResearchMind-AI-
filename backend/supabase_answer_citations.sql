-- Migration: supabase_answer_citations.sql
-- Create answer_citations table

CREATE TABLE IF NOT EXISTS answer_citations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    chat_id UUID REFERENCES chat_history(id) ON DELETE CASCADE,
    document_id UUID REFERENCES documents(id) ON DELETE CASCADE,
    page_number INTEGER NOT NULL,
    chunk_index INTEGER NOT NULL,
    score FLOAT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Disable Row Level Security (RLS) for anonymous access
ALTER TABLE answer_citations DISABLE ROW LEVEL SECURITY;

GRANT ALL ON TABLE answer_citations TO anon, authenticated, service_role;
