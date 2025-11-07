-- Migration: Add Memory Tables for LangGraph Agent (v2 - Simplified)
-- Version: v2.3.0
-- Description: Adds SEMANTIC and EPISODIC memory tables only (NO procedural)
--              with conversation auto-summarization support
-- Author: Generated for Project Clover
-- Date: 2025-11-05

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Try to enable pgvector (required for episodic memory embeddings)
-- If this fails, run migrations/00_pre_migration_setup.sql first
DO $$
BEGIN
    CREATE EXTENSION IF NOT EXISTS vector;
    RAISE NOTICE '✓ pgvector extension enabled successfully';
EXCEPTION
    WHEN OTHERS THEN
        RAISE EXCEPTION 'Failed to enable pgvector extension. Error: %. SOLUTION: Install pgvector on your PostgreSQL server. See: migrations/PGVECTOR_INSTALLATION_GUIDE.md for instructions.', SQLERRM;
END $$;

-- ============================================================================
-- 1. SEMANTIC MEMORY (User Facts, Profiles & Preferences)
-- ============================================================================

CREATE TABLE IF NOT EXISTS semantic_memory (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id VARCHAR(255) NOT NULL,
    namespace VARCHAR(100) NOT NULL,  -- 'user_profile', 'preferences', 'client_context', 'domain_expertise'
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
COMMENT ON TABLE semantic_memory IS 'Stores user profiles, facts, preferences, and contextual information';
COMMENT ON COLUMN semantic_memory.namespace IS 'Category: user_profile (Lark), preferences, client_context, domain_expertise';
COMMENT ON COLUMN semantic_memory.confidence_score IS 'Confidence level 0-1, decays over time if not accessed';
COMMENT ON COLUMN semantic_memory.memory_value IS 'JSON structure - user profile from Lark or extracted facts';

-- ============================================================================
-- 2. EPISODIC MEMORY (Past Interactions & Solutions)
-- ============================================================================

CREATE TABLE IF NOT EXISTS episodic_memory (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id VARCHAR(255) NOT NULL,
    episode_type VARCHAR(50) NOT NULL,  -- 'issue_resolution', 'query_pattern', 'tool_usage', 'conversation_summary'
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
COMMENT ON TABLE episodic_memory IS 'Stores past interactions, successful solutions, query patterns, and conversation summaries';
COMMENT ON COLUMN episodic_memory.episode_type IS 'Type: issue_resolution, query_pattern, tool_usage, conversation_summary';
COMMENT ON COLUMN episodic_memory.success_score IS 'Success rating 0-1 based on user feedback and completion';
COMMENT ON COLUMN episodic_memory.embedding IS 'Vector embedding of query+response for similarity search';
COMMENT ON COLUMN episodic_memory.full_context IS 'Complete interaction context or conversation summary';

-- ============================================================================
-- 3. MEMORY CACHE TRACKING
-- ============================================================================

CREATE TABLE IF NOT EXISTS memory_cache_tracking (
    cache_key VARCHAR(255) PRIMARY KEY,
    memory_type VARCHAR(50) NOT NULL CHECK (memory_type IN ('semantic', 'episodic', 'mixed')),
    memory_ids UUID[],
    user_id VARCHAR(255),
    query_hash VARCHAR(64),  -- MD5 hash of query for cache key
    cached_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    last_accessed_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    access_count INTEGER DEFAULT 0,
    ttl_seconds INTEGER DEFAULT 3600,  -- Cache TTL (1 hour default)
    invalidated BOOLEAN DEFAULT FALSE,
    _metadata JSONB  -- Additional cache metadata (underscore to avoid reserved keyword)
);

-- Indexes for memory cache
CREATE INDEX idx_memory_cache_user ON memory_cache_tracking(user_id);
CREATE INDEX idx_memory_cache_accessed ON memory_cache_tracking(last_accessed_at DESC);
CREATE INDEX idx_memory_cache_invalidated ON memory_cache_tracking(invalidated) WHERE invalidated = FALSE;
CREATE INDEX idx_memory_cache_type ON memory_cache_tracking(memory_type);

-- Comments
COMMENT ON TABLE memory_cache_tracking IS 'Tracks memory cache entries and their usage in Redis';
COMMENT ON COLUMN memory_cache_tracking.cache_key IS 'Unique cache key (user_id + query_hash)';
COMMENT ON COLUMN memory_cache_tracking.ttl_seconds IS 'Time-to-live for cache entry in seconds';

-- ============================================================================
-- 4. EXTEND EXISTING TABLES
-- ============================================================================

-- Add memory-related columns to conversations table
ALTER TABLE conversations
ADD COLUMN IF NOT EXISTS memory_snapshot JSONB,
ADD COLUMN IF NOT EXISTS context_tokens_used INTEGER DEFAULT 0,
ADD COLUMN IF NOT EXISTS memory_ids_used UUID[],
ADD COLUMN IF NOT EXISTS message_pairs_count INTEGER DEFAULT 0,  -- Track for auto-summarization
ADD COLUMN IF NOT EXISTS last_summarized_at TIMESTAMP WITH TIME ZONE;

COMMENT ON COLUMN conversations.memory_snapshot IS 'Snapshot of memories used in this conversation';
COMMENT ON COLUMN conversations.context_tokens_used IS 'Total tokens used for context (memory + history + rag)';
COMMENT ON COLUMN conversations.memory_ids_used IS 'Array of memory IDs accessed during conversation';
COMMENT ON COLUMN conversations.message_pairs_count IS 'Count of user-assistant message pairs for summarization trigger';
COMMENT ON COLUMN conversations.last_summarized_at IS 'Last time conversation was summarized to semantic memory';

-- Add memory-related columns to messages table
ALTER TABLE messages
ADD COLUMN IF NOT EXISTS memories_retrieved JSONB,
ADD COLUMN IF NOT EXISTS memories_created JSONB,
ADD COLUMN IF NOT EXISTS context_window_tokens INTEGER;

COMMENT ON COLUMN messages.memories_retrieved IS 'Memories retrieved for this message (semantic, episodic) - internal only';
COMMENT ON COLUMN messages.memories_created IS 'New memories created from this interaction';
COMMENT ON COLUMN messages.context_window_tokens IS 'Tokens used in context window for this message';

-- ============================================================================
-- 5. UTILITY FUNCTIONS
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

-- Function to check if conversation needs summarization
CREATE OR REPLACE FUNCTION check_conversation_summarization(
    p_conversation_id UUID
) RETURNS BOOLEAN AS $$
DECLARE
    pair_count INTEGER;
    last_summary TIMESTAMP WITH TIME ZONE;
BEGIN
    SELECT message_pairs_count, last_summarized_at
    INTO pair_count, last_summary
    FROM conversations
    WHERE id = p_conversation_id;

    -- Summarize if >= 6 pairs and not summarized recently
    RETURN pair_count >= 6 AND (
        last_summary IS NULL OR
        last_summary < NOW() - INTERVAL '1 hour'
    );
END;
$$ LANGUAGE plpgsql;

-- ============================================================================
-- 6. TRIGGERS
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

-- Trigger to update message_pairs_count in conversations
CREATE OR REPLACE FUNCTION update_message_pairs_count()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.role = 'user' THEN
        UPDATE conversations
        SET message_pairs_count = message_pairs_count + 1
        WHERE id = NEW.conversation_id;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER count_message_pairs
    AFTER INSERT ON messages
    FOR EACH ROW
    EXECUTE FUNCTION update_message_pairs_count();

-- ============================================================================
-- 7. INITIAL SEMANTIC MEMORY DATA
-- ============================================================================

-- NOTE: User profiles will be initialized from Lark when users first interact
-- No default procedural memory (removed from v2)

-- ============================================================================
-- 8. GRANTS (Adjust based on your database users)
-- ============================================================================

-- Grant permissions to application user (cloverdb_admin)
GRANT SELECT, INSERT, UPDATE, DELETE ON semantic_memory TO cloverdb_admin;
GRANT SELECT, INSERT, UPDATE, DELETE ON episodic_memory TO cloverdb_admin;
GRANT SELECT, INSERT, UPDATE, DELETE ON memory_cache_tracking TO cloverdb_admin;

DO $$
BEGIN
    RAISE NOTICE '✓ Granted permissions to cloverdb_admin role';
END $$;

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
    WHERE table_name IN ('semantic_memory', 'episodic_memory', 'memory_cache_tracking');

    IF table_count = 3 THEN
        RAISE NOTICE 'Memory tables migration completed successfully!';
        RAISE NOTICE 'Created tables: semantic_memory, episodic_memory, memory_cache_tracking';
        RAISE NOTICE 'Extended tables: conversations (added message_pairs_count), messages';
        RAISE NOTICE 'NOTE: Procedural memory removed - using prompts.yaml instead';
    ELSE
        RAISE EXCEPTION 'Migration failed: Expected 3 tables, found %', table_count;
    END IF;
END $$;
