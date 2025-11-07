-- Migration: Increase format column length to support 'github_repository'
-- Date: 2025-11-04
-- Description: Changes format column from VARCHAR(10) to VARCHAR(50) to accommodate 
--              the new 'github_repository' format type (18 characters)
-- Note: Must drop dependent view doc_ingestion_status first, then recreate it

-- Step 1: Drop the dependent view
DROP VIEW IF EXISTS doc_ingestion_status;

-- Step 2: Increase the format column length
ALTER TABLE doc_ingest_jobs 
ALTER COLUMN format TYPE VARCHAR(50);

-- Step 3: Recreate the view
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

-- Step 4: Verify the change
SELECT column_name, data_type, character_maximum_length
FROM information_schema.columns
WHERE table_name = 'doc_ingest_jobs' AND column_name = 'format';
