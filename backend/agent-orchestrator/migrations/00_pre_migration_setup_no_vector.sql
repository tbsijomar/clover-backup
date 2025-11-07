-- Pre-Migration Setup Script (Fallback - NO VECTOR)
-- Run this if pgvector cannot be installed
-- Purpose: Create required database roles WITHOUT pgvector

-- ============================================================================
-- 1. SKIP PGVECTOR (Not available)
-- ============================================================================

DO $$
BEGIN
    -- Try to create vector extension
    BEGIN
        CREATE EXTENSION IF NOT EXISTS vector;
        RAISE NOTICE '✅ pgvector extension enabled';
    EXCEPTION
        WHEN OTHERS THEN
            RAISE WARNING '⚠️  pgvector extension NOT available';
            RAISE NOTICE '💡 Memory system will work with limited semantic search';
            RAISE NOTICE '💡 Install pgvector later for better performance';
    END;
END $$;

-- ============================================================================
-- 2. CREATE DATABASE ROLES
-- ============================================================================

DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'clover') THEN
        CREATE ROLE clover WITH LOGIN PASSWORD 'clover_app_password';
        GRANT CONNECT ON DATABASE project_clover TO clover;
        GRANT USAGE ON SCHEMA public TO clover;
        ALTER DEFAULT PRIVILEGES IN SCHEMA public
        GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO clover;
        RAISE NOTICE '✅ Created role: clover';
    ELSE
        RAISE NOTICE '✅ Role "clover" already exists';
    END IF;
END $$;

-- Grant privileges on existing tables
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO clover;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO clover;

-- ============================================================================
-- 3. VERIFY SETUP
-- ============================================================================

DO $$
DECLARE
    vector_exists BOOLEAN;
    role_exists BOOLEAN;
BEGIN
    SELECT EXISTS (
        SELECT 1 FROM pg_extension WHERE extname = 'vector'
    ) INTO vector_exists;
    
    SELECT EXISTS (
        SELECT 1 FROM pg_catalog.pg_roles WHERE rolname = 'clover'
    ) INTO role_exists;
    
    IF role_exists THEN
        RAISE NOTICE '✓ Pre-migration setup completed!';
        RAISE NOTICE '✓ clover role exists';
        
        IF vector_exists THEN
            RAISE NOTICE '✓ pgvector available - use add_memory_tables_v2.sql';
        ELSE
            RAISE NOTICE '⚠️  pgvector NOT available - use add_memory_tables_v2_no_vector.sql';
        END IF;
    ELSE
        RAISE WARNING '✗ Setup incomplete';
    END IF;
END $$;
