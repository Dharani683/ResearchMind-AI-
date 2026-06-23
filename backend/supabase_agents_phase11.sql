-- Migration: supabase_agents_phase11.sql
-- Create agent_runs table

CREATE TABLE IF NOT EXISTS agent_runs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL,
    agent_name TEXT NOT NULL,
    task_type TEXT NOT NULL,
    input JSONB NOT NULL,
    output JSONB NOT NULL,
    execution_time FLOAT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Disable Row Level Security (RLS) for anonymous access
ALTER TABLE agent_runs DISABLE ROW LEVEL SECURITY;

GRANT ALL ON TABLE agent_runs TO anon, authenticated, service_role;
