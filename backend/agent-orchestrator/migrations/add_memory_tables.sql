-- Migration: Add Memory Tables for LangGraph Agent
-- Version: v2.3.0
-- Description: Adds semantic, episodic, and procedural memory tables with caching support
-- Author: Generated for Project Clover
-- Date: 2025-11-05

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "vector";  -- pgvector for episodic memory embeddings

-- ============================================================================
-- 1. SEMANTIC MEMORY (User Facts & Preferences)
-- ============================================================================

CREATE TABLE IF NOT EXISTS semantic_memory (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id VARCHAR(255) NOT NULL,
    namespace VARCHAR(100) NOT NULL,  -- e.g., 'user_preferences', 'client_context', 'domain_knowledge'
    memory_key VARCHAR(255) NOT NULL,
    memory_value JSONB NOT NULL,
    confidence_score FLOAT DEFAULT 1.0 CHECK (confidence_score >= 0 AND confidence_score <= 1),
    source_conversation_id UUID REFERENCES conversations(id) ON DELETE SET NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    last_accessed_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    access_count INTEGER DEFAULT 0,

    UNIQUE(user_id, namespace, memory_key)
);

-- Indexes for semantic memory
CREATE INDEX idx_semantic_memory_user_namespace ON semantic_memory(user_id, namespace);
CREATE INDEX idx_semantic_memory_accessed ON semantic_memory(last_accessed_at DESC);
CREATE INDEX idx_semantic_memory_confidence ON semantic_memory(confidence_score DESC);
CREATE INDEX idx_semantic_memory_user_id ON semantic_memory(user_id);

-- Comments
COMMENT ON TABLE semantic_memory IS 'Stores user-specific facts, preferences, and contextual information';
COMMENT ON COLUMN semantic_memory.namespace IS 'Category of memory: user_preferences, client_context, domain_knowledge';
COMMENT ON COLUMN semantic_memory.confidence_score IS 'Confidence level 0-1, decays over time if not accessed';
COMMENT ON COLUMN semantic_memory.memory_value IS 'JSON structure containing the actual memory data';

-- ============================================================================
-- 2. EPISODIC MEMORY (Past Interactions & Solutions)
-- ============================================================================

CREATE TABLE IF NOT EXISTS episodic_memory (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id VARCHAR(255) NOT NULL,
    episode_type VARCHAR(50) NOT NULL,  -- 'issue_resolution', 'query_pattern', 'tool_usage', 'conversation'
    episode_summary TEXT NOT NULL,
    full_context JSONB NOT NULL,  -- {query, response, nodes_executed, rag_docs, execution_time, etc.}
    success_score FLOAT DEFAULT 0.5 CHECK (success_score >= 0 AND success_score <= 1),
    embedding VECTOR(1536),  -- OpenAI text-embedding-3-small embeddings
    conversation_id UUID REFERENCES conversations(id) ON DELETE CASCADE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    access_count INTEGER DEFAULT 0,
    last_accessed_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),

    -- Metadata for filtering
    client_name VARCHAR(255),
    intent VARCHAR(100),
    tags TEXT[],
    execution_time_ms INTEGER,
    tokens_used INTEGER
);

-- Indexes for episodic memory
CREATE INDEX idx_episodic_memory_user ON episodic_memory(user_id);
CREATE INDEX idx_episodic_memory_type ON episodic_memory(episode_type);
CREATE INDEX idx_episodic_memory_success ON episodic_memory(success_score DESC);
CREATE INDEX idx_episodic_memory_created ON episodic_memory(created_at DESC);
CREATE INDEX idx_episodic_memory_client ON episodic_memory(client_name) WHERE client_name IS NOT NULL;
CREATE INDEX idx_episodic_memory_tags ON episodic_memory USING GIN(tags);

-- Vector similarity search index (IVFFlat for performance)
CREATE INDEX idx_episodic_memory_embedding ON episodic_memory
USING ivfflat (embedding vector_cosine_ops)
WITH (lists = 100);  -- Adjust based on data size

-- Comments
COMMENT ON TABLE episodic_memory IS 'Stores past interactions, successful solutions, and query patterns';
COMMENT ON COLUMN episodic_memory.episode_type IS 'Type of episode: issue_resolution, query_pattern, tool_usage, conversation';
COMMENT ON COLUMN episodic_memory.success_score IS 'Success rating 0-1 based on user feedback and completion';
COMMENT ON COLUMN episodic_memory.embedding IS 'Vector embedding of query+response for similarity search';
COMMENT ON COLUMN episodic_memory.full_context IS 'Complete interaction context including query, response, nodes, and results';

-- ============================================================================
-- 3. PROCEDURAL MEMORY (System Instructions & Rules)
-- ============================================================================

CREATE TABLE IF NOT EXISTS procedural_memory (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id VARCHAR(255),  -- NULL for system-wide instructions
    scope VARCHAR(50) NOT NULL CHECK (scope IN ('system', 'user', 'role', 'client')),
    scope_identifier VARCHAR(255),  -- user_id, role name, client_name
    instruction_type VARCHAR(50) NOT NULL,  -- 'system_prompt', 'response_style', 'routing_rule', 'tool_preference'
    instruction_key VARCHAR(255) NOT NULL,
    instruction_value TEXT NOT NULL,
    priority INTEGER DEFAULT 0,  -- Higher priority overrides lower
    active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    created_by VARCHAR(255),  -- admin_user_id who created/modified

    UNIQUE(scope, scope_identifier, instruction_type, instruction_key)
);

-- Indexes for procedural memory
CREATE INDEX idx_procedural_memory_scope ON procedural_memory(scope, scope_identifier);
CREATE INDEX idx_procedural_memory_active ON procedural_memory(active, priority DESC) WHERE active = TRUE;
CREATE INDEX idx_procedural_memory_type ON procedural_memory(instruction_type);
CREATE INDEX idx_procedural_memory_user ON procedural_memory(user_id) WHERE user_id IS NOT NULL;

-- Comments
COMMENT ON TABLE procedural_memory IS 'Stores system instructions, user preferences, and routing rules';
COMMENT ON COLUMN procedural_memory.scope IS 'Scope level: system (global), role, client, or user';
COMMENT ON COLUMN procedural_memory.priority IS 'Priority for rule application, higher values override lower';
COMMENT ON COLUMN procedural_memory.instruction_type IS 'Type: system_prompt, response_style, routing_rule, tool_preference';

-- ============================================================================
-- 4. MEMORY CACHE TRACKING
-- ============================================================================

CREATE TABLE IF NOT EXISTS memory_cache_tracking (
    cache_key VARCHAR(255) PRIMARY KEY,
    memory_type VARCHAR(50) NOT NULL CHECK (memory_type IN ('semantic', 'episodic', 'procedural', 'mixed')),
    memory_ids UUID[],
    user_id VARCHAR(255),
    query_hash VARCHAR(64),  -- MD5 hash of query for cache key
    cached_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    last_accessed_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    access_count INTEGER DEFAULT 0,
    ttl_seconds INTEGER DEFAULT 3600,  -- Cache TTL (1 hour default)
    invalidated BOOLEAN DEFAULT FALSE,
    _metadata JSONB  -- Additional cache metadata (underscore prefix to avoid reserved keyword)
);

-- Indexes for memory cache
CREATE INDEX idx_memory_cache_user ON memory_cache_tracking(user_id);
CREATE INDEX idx_memory_cache_accessed ON memory_cache_tracking(last_accessed_at DESC);
CREATE INDEX idx_memory_cache_invalidated ON memory_cache_tracking(invalidated) WHERE invalidated = FALSE;
CREATE INDEX idx_memory_cache_type ON memory_cache_tracking(memory_type);

-- Comments
COMMENT ON TABLE memory_cache_tracking IS 'Tracks memory cache entries and their usage';
COMMENT ON COLUMN memory_cache_tracking.cache_key IS 'Unique cache key (user_id + query_hash)';
COMMENT ON COLUMN memory_cache_tracking.ttl_seconds IS 'Time-to-live for cache entry in seconds';

-- ============================================================================
-- 5. EXTEND EXISTING TABLES
-- ============================================================================

-- Add memory-related columns to conversations table
ALTER TABLE conversations
ADD COLUMN IF NOT EXISTS memory_snapshot JSONB,
ADD COLUMN IF NOT EXISTS context_tokens_used INTEGER DEFAULT 0,
ADD COLUMN IF NOT EXISTS memory_ids_used UUID[];

COMMENT ON COLUMN conversations.memory_snapshot IS 'Snapshot of memories used in this conversation';
COMMENT ON COLUMN conversations.context_tokens_used IS 'Total tokens used for context (memory + history + rag)';
COMMENT ON COLUMN conversations.memory_ids_used IS 'Array of memory IDs accessed during conversation';

-- Add memory-related columns to messages table
ALTER TABLE messages
ADD COLUMN IF NOT EXISTS memories_retrieved JSONB,
ADD COLUMN IF NOT EXISTS memories_created JSONB,
ADD COLUMN IF NOT EXISTS context_window_tokens INTEGER;

COMMENT ON COLUMN messages.memories_retrieved IS 'Memories retrieved for this message (semantic, episodic, procedural)';
COMMENT ON COLUMN messages.memories_created IS 'New memories created from this interaction';
COMMENT ON COLUMN messages.context_window_tokens IS 'Tokens used in context window for this message';

-- ============================================================================
-- 6. DEFAULT PROCEDURAL MEMORIES (System-wide)
-- ============================================================================

-- Insert default system prompt
INSERT INTO procedural_memory (
    scope,
    instruction_type,
    instruction_key,
    instruction_value,
    priority,
    created_by
) VALUES (
    'system',
    'system_prompt',
    'base_prompt',
    'You are a helpful AI assistant for FC consultants and developers working with PeopleNaveeX and SAP systems. Provide accurate, concise responses based on documentation and past interactions. Always cite sources when available.',
    0,
    'system'
) ON CONFLICT (scope, scope_identifier, instruction_type, instruction_key) DO NOTHING;

-- Insert default response style for FC role
INSERT INTO procedural_memory (
    scope,
    scope_identifier,
    instruction_type,
    instruction_key,
    instruction_value,
    priority,
    created_by
) VALUES (
    'role',
    'fc',
    'response_style',
    'default_format',
    'Use clear, step-by-step explanations. Include configuration steps and validation checks. Avoid deep technical details unless asked.',
    10,
    'system'
) ON CONFLICT (scope, scope_identifier, instruction_type, instruction_key) DO NOTHING;

-- Insert default response style for developer role
INSERT INTO procedural_memory (
    scope,
    scope_identifier,
    instruction_type,
    instruction_key,
    instruction_value,
    priority,
    created_by
) VALUES (
    'role',
    'developer',
    'response_style',
    'default_format',
    'Provide technical details, code examples, and references to relevant repositories. Include implementation considerations and best practices.',
    10,
    'system'
) ON CONFLICT (scope, scope_identifier, instruction_type, instruction_key) DO NOTHING;

-- ============================================================================
-- 7. UTILITY FUNCTIONS
-- ============================================================================

-- Function to update last_accessed_at and increment access_count
CREATE OR REPLACE FUNCTION update_memory_access(
    p_table_name TEXT,
    p_memory_id UUID
) RETURNS VOID AS $$
BEGIN
    EXECUTE format(
        'UPDATE %I SET last_accessed_at = NOW(), access_count = access_count + 1 WHERE id = $1',
        p_table_name
    ) USING p_memory_id;
END;
$$ LANGUAGE plpgsql;

-- Function to decay semantic memory confidence
CREATE OR REPLACE FUNCTION decay_semantic_confidence(
    p_decay_days INTEGER DEFAULT 30,
    p_decay_amount FLOAT DEFAULT 0.1
) RETURNS INTEGER AS $$
DECLARE
    affected_count INTEGER;
BEGIN
    UPDATE semantic_memory
    SET
        confidence_score = GREATEST(0.1, confidence_score - p_decay_amount),
        updated_at = NOW()
    WHERE
        last_accessed_at < NOW() - INTERVAL '1 day' * p_decay_days
        AND confidence_score > 0.1;

    GET DIAGNOSTICS affected_count = ROW_COUNT;
    RETURN affected_count;
END;
$$ LANGUAGE plpgsql;

-- Function to clean old episodic memories (keep top N per user)
CREATE OR REPLACE FUNCTION cleanup_episodic_memory(
    p_user_id VARCHAR(255),
    p_keep_count INTEGER DEFAULT 50
) RETURNS INTEGER AS $$
DECLARE
    deleted_count INTEGER;
BEGIN
    WITH ranked_episodes AS (
        SELECT id,
               ROW_NUMBER() OVER (
                   PARTITION BY user_id
                   ORDER BY success_score DESC, created_at DESC
               ) AS rank
        FROM episodic_memory
        WHERE user_id = p_user_id
    )
    DELETE FROM episodic_memory
    WHERE id IN (
        SELECT id FROM ranked_episodes WHERE rank > p_keep_count
    );

    GET DIAGNOSTICS deleted_count = ROW_COUNT;
    RETURN deleted_count;
END;
$$ LANGUAGE plpgsql;

-- Function to invalidate memory cache for user
CREATE OR REPLACE FUNCTION invalidate_user_memory_cache(
    p_user_id VARCHAR(255)
) RETURNS INTEGER AS $$
DECLARE
    affected_count INTEGER;
BEGIN
    UPDATE memory_cache_tracking
    SET invalidated = TRUE
    WHERE user_id = p_user_id AND invalidated = FALSE;

    GET DIAGNOSTICS affected_count = ROW_COUNT;
    RETURN affected_count;
END;
$$ LANGUAGE plpgsql;

-- ============================================================================
-- 8. TRIGGERS
-- ============================================================================

-- Trigger to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER update_semantic_memory_updated_at
    BEFORE UPDATE ON semantic_memory
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_procedural_memory_updated_at
    BEFORE UPDATE ON procedural_memory
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Trigger to invalidate cache when memories are updated
CREATE OR REPLACE FUNCTION invalidate_cache_on_memory_update()
RETURNS TRIGGER AS $$
BEGIN
    PERFORM invalidate_user_memory_cache(NEW.user_id);
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER invalidate_cache_on_semantic_update
    AFTER INSERT OR UPDATE ON semantic_memory
    FOR EACH ROW
    EXECUTE FUNCTION invalidate_cache_on_memory_update();

CREATE TRIGGER invalidate_cache_on_episodic_update
    AFTER INSERT OR UPDATE ON episodic_memory
    FOR EACH ROW
    EXECUTE FUNCTION invalidate_cache_on_memory_update();

-- ============================================================================
-- 9. GRANTS (Adjust based on your database users)
-- ============================================================================

-- Grant permissions to application user
GRANT SELECT, INSERT, UPDATE, DELETE ON semantic_memory TO clover;
GRANT SELECT, INSERT, UPDATE, DELETE ON episodic_memory TO clover;
GRANT SELECT, INSERT, UPDATE, DELETE ON procedural_memory TO clover;
GRANT SELECT, INSERT, UPDATE, DELETE ON memory_cache_tracking TO clover;

-- ============================================================================
-- MIGRATION COMPLETE
-- ============================================================================

-- Verify tables exist
DO $$
DECLARE
    table_count INTEGER;
BEGIN
    SELECT COUNT(*) INTO table_count
    FROM information_schema.tables
    WHERE table_name IN ('semantic_memory', 'episodic_memory', 'procedural_memory', 'memory_cache_tracking');

    IF table_count = 4 THEN
        RAISE NOTICE 'Memory tables migration completed successfully!';
        RAISE NOTICE 'Created tables: semantic_memory, episodic_memory, procedural_memory, memory_cache_tracking';
        RAISE NOTICE 'Extended tables: conversations, messages';
    ELSE
        RAISE EXCEPTION 'Migration failed: Expected 4 tables, found %', table_count;
    END IF;
END $$;
