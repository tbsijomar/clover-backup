-- Pre-Migration Setup Script
-- Run this BEFORE add_memory_tables_v2.sql
-- Purpose: Install pgvector extension and create required database roles

-- ============================================================================
-- 1. INSTALL PGVECTOR EXTENSION
-- ============================================================================
-- NOTE: If this fails, you need to install pgvector on your PostgreSQL server first.
-- 
-- For Docker/Linux:
--   apt-get install postgresql-14-pgvector (or your PG version)
-- 
-- For macOS with Homebrew:
--   brew install pgvector
-- 
-- For Windows:
--   Download from: https://github.com/pgvector/pgvector/releases
--   Or use Docker with TimescaleDB image which includes pgvector

-- Try to create the extension (will fail if not installed on system)
CREATE EXTENSION IF NOT EXISTS vector;

-- ============================================================================
-- 2. GRANT PRIVILEGES TO EXISTING ADMIN USER
-- ============================================================================

-- Note: Using existing cloverdb_admin role instead of creating a new one
-- Grant privileges on existing tables to admin user
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO cloverdb_admin;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO cloverdb_admin;

-- ============================================================================
-- 3. VERIFY SETUP
-- ============================================================================

DO $$
DECLARE
    vector_exists BOOLEAN;
BEGIN
    -- Check if vector extension exists
    SELECT EXISTS (
        SELECT 1 FROM pg_extension WHERE extname = 'vector'
    ) INTO vector_exists;
    
    IF vector_exists THEN
        RAISE NOTICE '✓ Pre-migration setup completed successfully!';
        RAISE NOTICE '✓ pgvector extension is installed';
        RAISE NOTICE '✓ Using cloverdb_admin role for migrations';
        RAISE NOTICE 'You can now run: add_memory_tables_v2.sql';
    ELSE
        RAISE WARNING '✗ pgvector extension is NOT installed!';
        RAISE NOTICE 'Install pgvector on your PostgreSQL server first.';
    END IF;
END
$$;
