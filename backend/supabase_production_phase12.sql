-- Migration: supabase_production_phase12.sql
-- Create activity_logs table

CREATE TABLE IF NOT EXISTS activity_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL,
    activity_type TEXT NOT NULL, -- e.g. 'upload', 'ask', 'report', 'ppt', 'agent', 'delete', 'reindex'
    metadata JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Disable Row Level Security (RLS) for anonymous access
ALTER TABLE activity_logs DISABLE ROW LEVEL SECURITY;

GRANT ALL ON TABLE activity_logs TO anon, authenticated, service_role;
