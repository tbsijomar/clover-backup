-- Script to drop agent-orchestrator tables
-- This is needed because we're changing the ID column types from VARCHAR to UUID
-- Run this script against the project_clover database before restarting the application

-- Drop tables in reverse order of dependencies
DROP TABLE IF EXISTS agent_executions CASCADE;
DROP TABLE IF EXISTS messages CASCADE;
DROP TABLE IF EXISTS conversations CASCADE;
DROP TABLE IF EXISTS user_sessions CASCADE;
DROP TABLE IF EXISTS client_mappings CASCADE;

-- The tables will be automatically recreated by SQLAlchemy with the correct UUID types
