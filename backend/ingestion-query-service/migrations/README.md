# Database Migrations

This directory contains SQL migration scripts for the ingestion-query-service database.

## Available Migrations

### 001_increase_format_column_length.sql
- **Date:** 2025-11-04
- **Purpose:** Increase the `format` column length from `VARCHAR(10)` to `VARCHAR(50)`
- **Reason:** To support the new `'github_repository'` format type (18 characters)

## How to Run Migrations

### Option 1: Using Python Script (Recommended)

1. Activate your virtual environment:
   ```powershell
   cd C:\Users\talambayan_j\Documents\admin\project_clover\backend\ingestion-query-service
   venv\Scripts\activate
   ```

2. Run the migration script:
   ```powershell
   python migrations\run_migration.py
   ```

### Option 2: Manual SQL Execution

1. Connect to your PostgreSQL database using psql or pgAdmin

2. Execute the SQL file:
   ```sql
   -- Copy and paste the contents of 001_increase_format_column_length.sql
   -- Or use psql:
   \i migrations/001_increase_format_column_length.sql
   ```

## Verification

After running the migration, verify the change:

```sql
SELECT column_name, data_type, character_maximum_length
FROM information_schema.columns
WHERE table_name = 'doc_ingest_jobs' AND column_name = 'format';
```

Expected result:
```
 column_name | data_type         | character_maximum_length
-------------+-------------------+--------------------------
 format      | character varying | 50
```

## Troubleshooting

If you encounter errors:

1. **Permission denied**: Make sure your database user has ALTER TABLE privileges
2. **Table not found**: Ensure the `doc_ingest_jobs` table exists
3. **Connection refused**: Check your DATABASE_URL in `.env` file

## Rollback

To rollback this migration (revert to VARCHAR(10)):

```sql
ALTER TABLE doc_ingest_jobs 
ALTER COLUMN format TYPE VARCHAR(10);
```

**Warning:** Only rollback if you don't have any records with format longer than 10 characters.
