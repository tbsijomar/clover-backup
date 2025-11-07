-- Migration: Add Memory Tables WITHOUT pgvector (Fallback Version)
-- Version: v2.3.0-no-vector
-- Description: Creates memory tables WITHOUT vector embeddings
--              Use this ONLY if pgvector cannot be installed
--              NOTE: Semantic similarity search will be limited!
-- Author: Generated for Project Clover
-- Date: 2025-11-05

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ============================================================================
-- 1. SEMANTIC MEMORY (User Facts, Profiles & Preferences)
-- ============================================================================

CREATE TABLE IF NOT EXISTS semantic_memory (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id VARCHAR(255) NOT NULL,
    namespace VARCHAR(100) NOT NULL,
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

-- ============================================================================
-- 2. EPISODIC MEMORY (Past Interactions & Solutions) - NO VECTOR
-- ============================================================================

CREATE TABLE IF NOT EXISTS episodic_memory (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id VARCHAR(255) NOT NULL,
    episode_type VARCHAR(50) NOT NULL,
    episode_summary TEXT NOT NULL,
    full_context JSONB NOT NULL,
    success_score FLOAT DEFAULT 0.5 CHECK (success_score >= 0 AND success_score <= 1),
    -- NOTE: No embedding column - similarity search will use text search instead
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

-- Full-text search index as alternative to vector similarity
CREATE INDEX idx_episodic_memory_summary_fts ON episodic_memory 
USING gin(to_tsvector('english', episode_summary));

-- Comments
COMMENT ON TABLE episodic_memory IS 'Stores past interactions (NO VECTOR - using text search instead)';
COMMENT ON COLUMN episodic_memory.episode_type IS 'Type: issue_resolution, query_pattern, tool_usage, conversation_summary';
COMMENT ON COLUMN episodic_memory.success_score IS 'Success rating 0-1 based on user feedback';

-- ============================================================================
-- 3. MEMORY CACHE TRACKING
-- ============================================================================

CREATE TABLE IF NOT EXISTS memory_cache_tracking (
    cache_key VARCHAR(255) PRIMARY KEY,
    memory_type VARCHAR(50) NOT NULL CHECK (memory_type IN ('semantic', 'episodic', 'mixed')),
    memory_ids UUID[],
    user_id VARCHAR(255),
    query_hash VARCHAR(64),
    cached_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    last_accessed_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    access_count INTEGER DEFAULT 0,
    ttl_seconds INTEGER DEFAULT 3600,
    invalidated BOOLEAN DEFAULT FALSE,
    _metadata JSONB
);

-- Indexes for memory cache
CREATE INDEX idx_memory_cache_user ON memory_cache_tracking(user_id);
CREATE INDEX idx_memory_cache_accessed ON memory_cache_tracking(last_accessed_at DESC);
CREATE INDEX idx_memory_cache_invalidated ON memory_cache_tracking(invalidated) WHERE invalidated = FALSE;
CREATE INDEX idx_memory_cache_type ON memory_cache_tracking(memory_type);

-- Comments
COMMENT ON TABLE memory_cache_tracking IS 'Tracks memory cache entries in Redis';

-- ============================================================================
-- 4. EXTEND EXISTING TABLES
-- ============================================================================

ALTER TABLE conversations
ADD COLUMN IF NOT EXISTS memory_snapshot JSONB,
ADD COLUMN IF NOT EXISTS context_tokens_used INTEGER DEFAULT 0,
ADD COLUMN IF NOT EXISTS memory_ids_used UUID[],
ADD COLUMN IF NOT EXISTS message_pairs_count INTEGER DEFAULT 0,
ADD COLUMN IF NOT EXISTS last_summarized_at TIMESTAMP WITH TIME ZONE;

COMMENT ON COLUMN conversations.message_pairs_count IS 'Count of message pairs for auto-summarization';

ALTER TABLE messages
ADD COLUMN IF NOT EXISTS memories_retrieved JSONB,
ADD COLUMN IF NOT EXISTS memories_created JSONB,
ADD COLUMN IF NOT EXISTS context_window_tokens INTEGER;

-- ============================================================================
-- 5. UTILITY FUNCTIONS
-- ============================================================================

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

    RETURN pair_count >= 6 AND (
        last_summary IS NULL OR
        last_summary < NOW() - INTERVAL '1 hour'
    );
END;
$$ LANGUAGE plpgsql;

-- ============================================================================
-- 6. TRIGGERS
-- ============================================================================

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
-- 7. GRANTS
-- ============================================================================

DO $$
BEGIN
    IF EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'clover') THEN
        GRANT SELECT, INSERT, UPDATE, DELETE ON semantic_memory TO clover;
        GRANT SELECT, INSERT, UPDATE, DELETE ON episodic_memory TO clover;
        GRANT SELECT, INSERT, UPDATE, DELETE ON memory_cache_tracking TO clover;
        RAISE NOTICE '✓ Granted permissions to clover role';
    ELSE
        RAISE WARNING 'Role "clover" does not exist. Run 00_pre_migration_setup.sql first';
    END IF;
END $$;

-- ============================================================================
-- MIGRATION COMPLETE
-- ============================================================================

DO $$
DECLARE
    table_count INTEGER;
BEGIN
    SELECT COUNT(*) INTO table_count
    FROM information_schema.tables
    WHERE table_name IN ('semantic_memory', 'episodic_memory', 'memory_cache_tracking');

    IF table_count = 3 THEN
        RAISE NOTICE '✅ Memory tables migration completed (NO VECTOR MODE)';
        RAISE NOTICE 'Created tables: semantic_memory, episodic_memory, memory_cache_tracking';
        RAISE NOTICE '⚠️  WARNING: pgvector NOT installed - semantic similarity disabled';
        RAISE NOTICE '⚠️  Using text search instead of vector embeddings';
        RAISE NOTICE '💡 Install pgvector for better semantic search capabilities';
    ELSE
        RAISE EXCEPTION 'Migration failed: Expected 3 tables, found %', table_count;
    END IF;
END $$;
