-- Migration: Add missing columns to doc_ingest_jobs table
-- Date: 2025-11-24
-- Description: Add admin_uid, file_path, and image_paths columns

-- Add admin_uid column (UUID for admin user who uploaded the document)
ALTER TABLE doc_ingest_jobs ADD COLUMN IF NOT EXISTS admin_uid UUID NULL;

-- Add file_path column (full path to document file)
ALTER TABLE doc_ingest_jobs ADD COLUMN IF NOT EXISTS file_path TEXT NULL;

-- Add image_paths column (JSONB array of paths to extracted images)
ALTER TABLE doc_ingest_jobs ADD COLUMN IF NOT EXISTS image_paths JSONB NULL;

-- Verify the columns exist
SELECT
    column_name,
    data_type,
    is_nullable
FROM information_schema.columns
WHERE table_name = 'doc_ingest_jobs'
    AND column_name IN ('admin_uid', 'file_path', 'image_paths')
ORDER BY column_name;
