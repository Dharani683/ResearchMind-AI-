-- Migration: supabase_outputs_phase10.sql
-- Create generated_outputs table

CREATE TABLE IF NOT EXISTS generated_outputs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL,
    document_ids JSONB NOT NULL,
    output_type TEXT NOT NULL, -- e.g. 'ppt', 'pdf', 'docx'
    file_name TEXT NOT NULL,
    file_path TEXT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Disable Row Level Security (RLS) for anonymous access
ALTER TABLE generated_outputs DISABLE ROW LEVEL SECURITY;

GRANT ALL ON TABLE generated_outputs TO anon, authenticated, service_role;
