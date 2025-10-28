-- Project Clover Database Schema
-- PostgreSQL 15+
-- Created: 2025-10-24

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- =============================================================================
-- USERS TABLE
-- =============================================================================
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255), -- NULL for Lark-authenticated users
    full_name VARCHAR(255) NOT NULL,
    role VARCHAR(50) NOT NULL, -- 'admin', 'fc', 'developer'
    lark_user_id VARCHAR(100) UNIQUE, -- Lark user ID for OAuth users
    lark_job_title VARCHAR(100), -- For RBAC mapping
    status VARCHAR(20) DEFAULT 'active', -- 'active', 'inactive', 'deactivated'
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    last_login_at TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);
CREATE INDEX IF NOT EXISTS idx_users_lark_user_id ON users(lark_user_id);
CREATE INDEX IF NOT EXISTS idx_users_role ON users(role);

-- =============================================================================
-- CONVERSATIONS TABLE
-- =============================================================================
CREATE TABLE IF NOT EXISTS conversations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    lark_chat_id VARCHAR(100), -- Reference to Lark thread
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    summary TEXT, -- Auto-generated summary for search
    tags TEXT[], -- Array of tags
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    archived_at TIMESTAMP -- NULL if active
);

CREATE INDEX IF NOT EXISTS idx_conversations_user_id ON conversations(user_id);
CREATE INDEX IF NOT EXISTS idx_conversations_lark_chat_id ON conversations(lark_chat_id);
CREATE INDEX IF NOT EXISTS idx_conversations_created_at ON conversations(created_at);
CREATE INDEX IF NOT EXISTS idx_conversations_tags ON conversations USING GIN(tags);

-- Enable full-text search on summary
CREATE INDEX IF NOT EXISTS idx_conversations_summary_fts ON conversations
    USING GIN(to_tsvector('english', summary));

-- =============================================================================
-- MESSAGES TABLE
-- =============================================================================
CREATE TABLE IF NOT EXISTS messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    conversation_id UUID REFERENCES conversations(id) ON DELETE CASCADE,
    role VARCHAR(20) NOT NULL, -- 'user', 'agent'
    content TEXT NOT NULL,
    tool_calls JSONB, -- Array of tool invocations
    sources JSONB, -- Array of citations/sources
    context_data JSONB, -- Issue context, retrieved docs, etc.
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_messages_conversation_id ON messages(conversation_id);
CREATE INDEX IF NOT EXISTS idx_messages_created_at ON messages(created_at);
CREATE INDEX IF NOT EXISTS idx_messages_role ON messages(role);

-- =============================================================================
-- API KEYS TABLE
-- =============================================================================
CREATE TABLE IF NOT EXISTS api_keys (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    service VARCHAR(50) NOT NULL, -- 'agent', 'lark', 'github', 'playwright'
    environment VARCHAR(20) NOT NULL, -- 'dev', 'staging', 'prod'
    key_ref VARCHAR(255) NOT NULL, -- Reference to vault (not the actual secret)
    created_by UUID REFERENCES users(id),
    created_at TIMESTAMP DEFAULT NOW(),
    expires_at TIMESTAMP,
    revoked_at TIMESTAMP, -- NULL if active
    status VARCHAR(20) DEFAULT 'active' -- 'active', 'expired', 'revoked'
);

CREATE INDEX IF NOT EXISTS idx_api_keys_service_env ON api_keys(service, environment);
CREATE INDEX IF NOT EXISTS idx_api_keys_status ON api_keys(status);

-- =============================================================================
-- DOCUMENT INGEST JOBS TABLE
-- =============================================================================
CREATE TABLE IF NOT EXISTS doc_ingest_jobs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    filename VARCHAR(255) NOT NULL,
    file_size_bytes INT,
    format VARCHAR(10), -- 'pdf', 'docx', 'pptx'
    metadata JSONB, -- system, module, version, tags
    status VARCHAR(20) DEFAULT 'pending', -- 'pending', 'processing', 'completed', 'failed'
    chunks_total INT,
    chunks_processed INT,
    chromadb_collection VARCHAR(100),
    lark_base_record_id VARCHAR(100), -- Reference to synced Lark Base record
    error_message TEXT,
    created_by UUID REFERENCES users(id),
    created_at TIMESTAMP DEFAULT NOW(),
    started_at TIMESTAMP,
    finished_at TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_doc_ingest_jobs_status ON doc_ingest_jobs(status);
CREATE INDEX IF NOT EXISTS idx_doc_ingest_jobs_created_at ON doc_ingest_jobs(created_at);

-- =============================================================================
-- TEST RUNS TABLE
-- =============================================================================
CREATE TABLE IF NOT EXISTS test_runs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    conversation_id UUID REFERENCES conversations(id) ON DELETE SET NULL,
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    test_name VARCHAR(255),
    test_script TEXT, -- Full Playwright test code
    execution_params JSONB, -- Base URL, credentials, etc.
    status VARCHAR(20) DEFAULT 'pending', -- 'pending', 'running', 'passed', 'failed', 'flaky'
    duration_ms INT,
    result_json JSONB, -- Detailed results, steps, errors
    artifacts_uris TEXT[], -- Array of URIs for logs, screenshots, videos
    created_at TIMESTAMP DEFAULT NOW(),
    started_at TIMESTAMP,
    finished_at TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_test_runs_conversation_id ON test_runs(conversation_id);
CREATE INDEX IF NOT EXISTS idx_test_runs_user_id ON test_runs(user_id);
CREATE INDEX IF NOT EXISTS idx_test_runs_status ON test_runs(status);
CREATE INDEX IF NOT EXISTS idx_test_runs_created_at ON test_runs(created_at);

-- =============================================================================
-- AUDIT LOGS TABLE
-- =============================================================================
CREATE TABLE IF NOT EXISTS audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    action VARCHAR(100) NOT NULL, -- 'login', 'logout', 'key_rotate', 'doc_upload', etc.
    resource_type VARCHAR(50), -- 'api_key', 'document', 'user', etc.
    resource_id VARCHAR(255),
    details JSONB, -- Additional context
    ip_address INET,
    user_agent TEXT,
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_audit_logs_user_id ON audit_logs(user_id);
CREATE INDEX IF NOT EXISTS idx_audit_logs_action ON audit_logs(action);
CREATE INDEX IF NOT EXISTS idx_audit_logs_created_at ON audit_logs(created_at);
CREATE INDEX IF NOT EXISTS idx_audit_logs_resource_type ON audit_logs(resource_type);

-- =============================================================================
-- FUNCTION: Update updated_at timestamp
-- =============================================================================
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- =============================================================================
-- TRIGGERS: Auto-update updated_at
-- =============================================================================
CREATE TRIGGER update_users_updated_at BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_conversations_updated_at BEFORE UPDATE ON conversations
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- =============================================================================
-- SEED DATA: Initial Admin User
-- =============================================================================
-- Password: admin123 (hashed with bcrypt)
-- NOTE: Change this password immediately after first login!
INSERT INTO users (email, password_hash, full_name, role, status)
VALUES (
    'tbsi.jomar@gmail.com',
    'cL0v3rAdm!n', -- admin123
    'System Administrator',
    'admin',
    'active'
) ON CONFLICT (email) DO NOTHING;

-- =============================================================================
-- VIEWS: Useful queries
-- =============================================================================

-- Active conversations with user info
CREATE OR REPLACE VIEW active_conversations AS
SELECT
    c.id,
    c.lark_chat_id,
    c.summary,
    c.tags,
    c.created_at,
    c.updated_at,
    u.full_name as user_name,
    u.email as user_email,
    u.role as user_role,
    COUNT(m.id) as message_count
FROM conversations c
LEFT JOIN users u ON c.user_id = u.id
LEFT JOIN messages m ON m.conversation_id = c.id
WHERE c.archived_at IS NULL
GROUP BY c.id, u.full_name, u.email, u.role;

-- Recent test runs with user info
CREATE OR REPLACE VIEW recent_test_runs AS
SELECT
    tr.id,
    tr.test_name,
    tr.status,
    tr.duration_ms,
    tr.created_at,
    tr.finished_at,
    u.full_name as user_name,
    u.email as user_email
FROM test_runs tr
LEFT JOIN users u ON tr.user_id = u.id
ORDER BY tr.created_at DESC
LIMIT 100;

-- Document ingestion status
CREATE OR REPLACE VIEW doc_ingestion_status AS
SELECT
    dij.id,
    dij.filename,
    dij.format,
    dij.status,
    dij.chunks_total,
    dij.chunks_processed,
    CASE
        WHEN dij.chunks_total > 0 THEN
            ROUND((dij.chunks_processed::NUMERIC / dij.chunks_total::NUMERIC) * 100, 2)
        ELSE 0
    END as progress_percent,
    dij.created_at,
    dij.started_at,
    dij.finished_at,
    u.full_name as uploaded_by
FROM doc_ingest_jobs dij
LEFT JOIN users u ON dij.created_by = u.id
ORDER BY dij.created_at DESC;

-- =============================================================================
-- COMMENTS
-- =============================================================================
COMMENT ON TABLE users IS 'User accounts for both Lark-authenticated users and admin console users';
COMMENT ON TABLE conversations IS 'Chat conversations between users and the bot';
COMMENT ON TABLE messages IS 'Individual messages within conversations';
COMMENT ON TABLE api_keys IS 'API keys for various services and environments';
COMMENT ON TABLE doc_ingest_jobs IS 'Document ingestion jobs for ChromaDB';
COMMENT ON TABLE test_runs IS 'Playwright test execution records';
COMMENT ON TABLE audit_logs IS 'Security and activity audit trail';

-- =============================================================================
-- VERIFICATION QUERIES
-- =============================================================================
-- Run these to verify schema creation:
--
-- SELECT table_name FROM information_schema.tables
-- WHERE table_schema = 'public' ORDER BY table_name;
--
-- SELECT tablename, indexname FROM pg_indexes
-- WHERE schemaname = 'public' ORDER BY tablename, indexname;
