# Memory Tables Migration Guide

This guide walks you through setting up the memory system for the Agent Orchestrator.

## Prerequisites

1. **PostgreSQL 14+** installed and running
2. **pgvector extension** installed (see below)
3. **Database admin credentials** (`cloverdb_admin` by default)
4. **psql** command-line tool available

## Quick Start

### Step 1: Install pgvector Extension

**The memory system requires pgvector for semantic similarity search.**

If you see this error:
```
ERROR: could not open extension control file "/usr/share/postgresql/14/extension/vector.control"
```

Follow the **[PGVECTOR_INSTALLATION_GUIDE.md](./PGVECTOR_INSTALLATION_GUIDE.md)** to install pgvector on your PostgreSQL server.

**Quick options:**
- **Docker**: Use `pgvector/pgvector:pg14` image
- **Ubuntu/Debian**: `sudo apt-get install postgresql-14-pgvector`
- **macOS**: `brew install pgvector`

### Step 2: Run Pre-Migration Setup

This creates the required database role and enables extensions:

```bash
# From agent-orchestrator directory
cd backend/agent-orchestrator

# Run pre-migration setup
psql -h 192.168.2.70 -U cloverdb_admin -d project_clover -f migrations/00_pre_migration_setup.sql
```

**Expected output:**
```
CREATE EXTENSION
NOTICE:  Created role: clover
GRANT
GRANT
NOTICE:  ✓ Pre-migration setup completed successfully!
NOTICE:  ✓ pgvector extension is installed
NOTICE:  ✓ clover role exists
```

### Step 3: Run Main Memory Tables Migration

```bash
psql -h 192.168.2.70 -U cloverdb_admin -d project_clover -f migrations/add_memory_tables_v2.sql
```

**Expected output:**
```
CREATE EXTENSION
NOTICE:  ✓ pgvector extension enabled successfully
CREATE TABLE
CREATE INDEX
... (many CREATE statements)
NOTICE:  Memory tables migration completed successfully!
NOTICE:  Created tables: semantic_memory, episodic_memory, memory_cache_tracking
```

## What Gets Created

### Tables

1. **`semantic_memory`** - User profiles, facts, preferences
   - Stores structured information about users
   - Includes confidence scoring and decay
   - Indexed by user_id, namespace

2. **`episodic_memory`** - Past interactions and solutions
   - Stores conversation history summaries
   - Uses vector embeddings for similarity search
   - Tracks success scores for learning

3. **`memory_cache_tracking`** - Redis cache metadata
   - Tracks cached memory entries
   - Manages TTL and invalidation
   - Optimizes repeated queries

### Extended Tables

- **`conversations`** - Added memory tracking columns
  - `message_pairs_count` - Tracks when to auto-summarize
  - `memory_snapshot` - Memories used in conversation
  - `memory_ids_used` - Array of accessed memory IDs

- **`messages`** - Added memory context columns
  - `memories_retrieved` - Memories used for this message
  - `memories_created` - New memories from this message

### Functions

- `update_memory_access()` - Updates access timestamps
- `decay_semantic_confidence()` - Decays old memory confidence
- `cleanup_episodic_memory()` - Removes old episodes
- `invalidate_user_memory_cache()` - Clears cache for user
- `check_conversation_summarization()` - Checks if summarization needed

### Triggers

- Auto-updates `updated_at` timestamps
- Auto-invalidates cache on memory changes
- Auto-counts message pairs for summarization

## Verification

After migration, verify the setup:

```sql
-- Connect to database
psql -h 192.168.2.70 -U cloverdb_admin -d project_clover

-- Check tables exist
SELECT tablename FROM pg_tables 
WHERE tablename LIKE '%memory%' 
ORDER BY tablename;

-- Should return:
--   episodic_memory
--   memory_cache_tracking
--   semantic_memory

-- Check vector extension
SELECT extname, extversion FROM pg_extension WHERE extname = 'vector';

-- Should return:
--   vector | 0.5.1 (or similar)

-- Check sample data can be inserted
INSERT INTO semantic_memory (user_id, namespace, memory_key, memory_value)
VALUES ('test_user', 'user_profile', 'name', '{"value": "Test User"}');

-- Query it back
SELECT * FROM semantic_memory WHERE user_id = 'test_user';

-- Cleanup test data
DELETE FROM semantic_memory WHERE user_id = 'test_user';
```

## Rollback

If you need to rollback the migration:

```bash
psql -h 192.168.2.70 -U cloverdb_admin -d project_clover -f migrations/rollback_memory_tables.sql
```

## Troubleshooting

### Error: "could not open extension control file"
**Solution**: Install pgvector - see [PGVECTOR_INSTALLATION_GUIDE.md](./PGVECTOR_INSTALLATION_GUIDE.md)

### Error: "role 'clover' does not exist"
**Solution**: Run `00_pre_migration_setup.sql` first

### Error: "relation already exists"
**Solution**: Tables already created. Either:
- Skip if already migrated
- Run rollback first, then re-migrate
- Manually drop conflicting tables

### Error: "permission denied"
**Solution**: Ensure you're running as `cloverdb_admin` or a superuser

### Warning: "Migration failed: Expected 3 tables, found 2"
**Solution**: Check the errors above it - likely pgvector or role issues

## Migration Files

- `00_pre_migration_setup.sql` - Prerequisites (run first)
- `add_memory_tables_v2.sql` - Main migration (run second)
- `rollback_memory_tables.sql` - Removes memory tables
- `PGVECTOR_INSTALLATION_GUIDE.md` - How to install pgvector

## Next Steps

After successful migration:

1. **Update your `.env`** file with database credentials
2. **Install Python requirements**: `pip install pgvector psycopg2-binary`
3. **Test the agent**: `python start.py`
4. **Check logs** for memory service initialization

## Support

If you encounter issues:

1. Check PostgreSQL logs: `sudo tail -f /var/log/postgresql/postgresql-14-main.log`
2. Verify PostgreSQL version: `psql --version` (need 14+)
3. Check pgvector installation: `SELECT * FROM pg_available_extensions WHERE name = 'vector';`
4. Review migration errors carefully - they often point to the exact issue

## Architecture Notes

**No Procedural Memory**: This version (v2) removes procedural memory tables. Agent workflows are defined in `prompts.yaml` instead.

**Auto-Summarization**: Conversations are automatically summarized every 6 message pairs to semantic memory, preventing context window overflow.

**Vector Similarity**: Uses OpenAI `text-embedding-3-small` (1536 dimensions) for semantic search of past interactions.
