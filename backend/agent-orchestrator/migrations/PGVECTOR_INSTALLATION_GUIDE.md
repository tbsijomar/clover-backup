# Installing pgvector for PostgreSQL

## The Issue
The error `could not open extension control file "/usr/share/postgresql/14/extension/vector.control"` means that the **pgvector extension is not installed** on your PostgreSQL server.

## Solution Options

### Option 1: Install pgvector on Existing PostgreSQL (Recommended for Production)

#### For Ubuntu/Debian Linux:
```bash
# Install build dependencies
sudo apt-get update
sudo apt-get install -y postgresql-server-dev-14 build-essential git

# Clone and install pgvector
cd /tmp
git clone --branch v0.5.1 https://github.com/pgvector/pgvector.git
cd pgvector
make
sudo make install

# Restart PostgreSQL
sudo systemctl restart postgresql
```

#### For macOS with Homebrew:
```bash
brew install pgvector
```

#### For Windows:
1. Download precompiled binaries from: https://github.com/pgvector/pgvector/releases
2. Extract to your PostgreSQL installation directory
3. Restart PostgreSQL service

### Option 2: Use Docker with pgvector Pre-installed

Update your `docker-compose.yml` to use a PostgreSQL image with pgvector:

```yaml
services:
  postgres:
    image: pgvector/pgvector:pg14  # or pg15, pg16
    environment:
      POSTGRES_DB: project_clover
      POSTGRES_USER: cloverdb_admin
      POSTGRES_PASSWORD: your_password
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data
```

### Option 3: Use TimescaleDB (includes pgvector)

```yaml
services:
  postgres:
    image: timescale/timescaledb-ha:pg14-latest
    environment:
      POSTGRES_DB: project_clover
      POSTGRES_USER: cloverdb_admin
      POSTGRES_PASSWORD: your_password
    ports:
      - "5432:5432"
```

## Running the Migration After Installing pgvector

Once pgvector is installed, run the migrations in order:

```bash
# 1. Run pre-migration setup (creates roles, enables extensions)
psql -U cloverdb_admin -d project_clover -f migrations/00_pre_migration_setup.sql

# 2. Run main memory tables migration
psql -U cloverdb_admin -d project_clover -f migrations/add_memory_tables_v2.sql
```

## Verify Installation

After installation, verify pgvector is available:

```sql
-- Connect to your database
psql -U cloverdb_admin -d project_clover

-- Check if vector extension is installed
SELECT * FROM pg_available_extensions WHERE name = 'vector';

-- If installed, you should see output like:
--   name   | default_version | installed_version | comment
-- ---------+-----------------+-------------------+----------
--  vector  | 0.5.1          |                   | vector data type and ivfflat access method
```

## Quick Test

After running the pre-migration setup:

```sql
-- This should work without errors
CREATE EXTENSION IF NOT EXISTS vector;

-- Test creating a vector column
CREATE TABLE test_vector (id int, embedding vector(3));
INSERT INTO test_vector VALUES (1, '[1,2,3]');
SELECT * FROM test_vector;

-- Cleanup
DROP TABLE test_vector;
```

## Common Issues

### Issue: "permission denied to create extension"
**Solution**: Run as superuser or grant CREATE privileges:
```sql
-- As superuser
ALTER USER cloverdb_admin WITH SUPERUSER;
-- OR grant specific permission
GRANT CREATE ON DATABASE project_clover TO cloverdb_admin;
```

### Issue: "could not access file" on Windows
**Solution**: Ensure PostgreSQL service has permissions to read the extension files in the installation directory.

## For Your Current Setup

Based on your configuration (`DATABASE_HOST=192.168.2.70`), you're connecting to a remote PostgreSQL server. You need to:

1. **SSH into the PostgreSQL server** at `192.168.2.70`
2. **Install pgvector** using one of the methods above
3. **Restart PostgreSQL** service
4. **Run the migrations** from your local machine

```bash
# Example for remote server (Ubuntu/Debian)
ssh user@192.168.2.70
sudo apt-get install postgresql-14-pgvector
sudo systemctl restart postgresql
exit

# Then run migrations locally
psql -h 192.168.2.70 -U cloverdb_admin -d project_clover -f migrations/00_pre_migration_setup.sql
psql -h 192.168.2.70 -U cloverdb_admin -d project_clover -f migrations/add_memory_tables_v2.sql
```
