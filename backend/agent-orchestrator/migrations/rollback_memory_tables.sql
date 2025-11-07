-- Rollback Migration: Remove Memory Tables
-- Version: v2.3.0
-- Description: Removes memory tables and reverts schema changes
-- Author: Generated for Project Clover
-- Date: 2025-11-05

-- ============================================================================
-- 1. DROP TRIGGERS
-- ============================================================================

DROP TRIGGER IF EXISTS count_message_pairs ON messages;
DROP TRIGGER IF EXISTS invalidate_cache_on_episodic_update ON episodic_memory;
DROP TRIGGER IF EXISTS invalidate_cache_on_semantic_update ON semantic_memory;
DROP TRIGGER IF EXISTS update_semantic_memory_updated_at ON semantic_memory;

-- ============================================================================
-- 2. DROP FUNCTIONS
-- ============================================================================

-- Note: NOT dropping update_updated_at_column() as it's used by other tables (users, etc.)
DROP FUNCTION IF EXISTS update_message_pairs_count();
DROP FUNCTION IF EXISTS invalidate_cache_on_memory_update();
DROP FUNCTION IF EXISTS check_conversation_summarization(UUID);
DROP FUNCTION IF EXISTS invalidate_user_memory_cache(VARCHAR);
DROP FUNCTION IF EXISTS cleanup_episodic_memory(VARCHAR, INTEGER);
DROP FUNCTION IF EXISTS decay_semantic_confidence(INTEGER, FLOAT);
DROP FUNCTION IF EXISTS update_memory_access(TEXT, UUID);

-- ============================================================================
-- 3. DROP MEMORY TABLES
-- ============================================================================

DROP TABLE IF EXISTS memory_cache_tracking CASCADE;
DROP TABLE IF EXISTS episodic_memory CASCADE;
DROP TABLE IF EXISTS semantic_memory CASCADE;

-- ============================================================================
-- 4. REMOVE COLUMNS FROM EXISTING TABLES
-- ============================================================================

-- Remove memory-related columns from messages table
ALTER TABLE messages 
DROP COLUMN IF EXISTS context_window_tokens,
DROP COLUMN IF EXISTS memories_created,
DROP COLUMN IF EXISTS memories_retrieved;

-- Remove memory-related columns from conversations table
ALTER TABLE conversations 
DROP COLUMN IF EXISTS last_summarized_at,
DROP COLUMN IF EXISTS message_pairs_count,
DROP COLUMN IF EXISTS memory_ids_used,
DROP COLUMN IF EXISTS context_tokens_used,
DROP COLUMN IF EXISTS memory_snapshot;

-- ============================================================================
-- ROLLBACK COMPLETE
-- ============================================================================

DO $$
BEGIN
    RAISE NOTICE '✓ Memory tables rollback completed successfully!';
    RAISE NOTICE '✓ Dropped tables: semantic_memory, episodic_memory, memory_cache_tracking';
    RAISE NOTICE '✓ Removed memory columns from conversations and messages tables';
    RAISE NOTICE '✓ Dropped all memory-related functions and triggers';
    RAISE NOTICE '';
    RAISE NOTICE 'You can now re-run the migration:';
    RAISE NOTICE '  python run_migrations.py';
END $$;
