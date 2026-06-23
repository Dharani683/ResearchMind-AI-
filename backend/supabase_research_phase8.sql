-- Migration: supabase_research_phase8.sql
-- Create research_reports and study_notes tables

CREATE TABLE IF NOT EXISTS research_reports (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL,
    document_id UUID NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    report_type TEXT, -- e.g. 'research', 'interview_questions'
    content JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS study_notes (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL,
    document_id UUID NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    notes_type TEXT, -- e.g. 'notes'
    content JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Disable Row Level Security (RLS) for anonymous access
ALTER TABLE research_reports DISABLE ROW LEVEL SECURITY;
ALTER TABLE study_notes DISABLE ROW LEVEL SECURITY;

GRANT ALL ON TABLE research_reports TO anon, authenticated, service_role;
GRANT ALL ON TABLE study_notes TO anon, authenticated, service_role;
