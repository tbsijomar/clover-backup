-- Migration: Add documents table
-- Description: Creates table to track document ownership and file paths
-- Created: 2025-11-22

-- Create document_status enum
CREATE TYPE document_status AS ENUM ('uploading', 'processing', 'completed', 'failed', 'deleted');

-- Create documents table
CREATE TABLE IF NOT EXISTS documents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    admin_uid UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    filename VARCHAR(500) NOT NULL,
    original_filename VARCHAR(500) NOT NULL,
    file_path TEXT NOT NULL,
    file_size_bytes BIGINT,
    file_format VARCHAR(50) NOT NULL,
    mime_type VARCHAR(100),

    -- Image extraction tracking
    images_extracted INTEGER DEFAULT 0,
    image_paths TEXT[], -- Array of image file paths

    -- ChromaDB tracking
    chromadb_collection VARCHAR(255),
    chromadb_doc_count INTEGER DEFAULT 0,

    -- Metadata and tags
    tags TEXT[] NOT NULL DEFAULT ARRAY[]::TEXT[], -- filename added by default
    metadata JSONB DEFAULT '{}'::JSONB,

    -- Processing info
    status document_status NOT NULL DEFAULT 'uploading',
    error_message TEXT,

    -- Link to ingestion job
    ingest_job_id UUID REFERENCES doc_ingest_jobs(id) ON DELETE SET NULL,

    -- Timestamps
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW(),
    completed_at TIMESTAMP,
    deleted_at TIMESTAMP,

    CONSTRAINT check_file_size CHECK (file_size_bytes >= 0),
    CONSTRAINT check_images_count CHECK (images_extracted >= 0)
);

-- Create indexes
CREATE INDEX idx_documents_admin_uid ON documents(admin_uid);
CREATE INDEX idx_documents_filename ON documents(filename);
CREATE INDEX idx_documents_status ON documents(status);
CREATE INDEX idx_documents_created_at ON documents(created_at DESC);
CREATE INDEX idx_documents_tags ON documents USING GIN(tags);
CREATE INDEX idx_documents_metadata ON documents USING GIN(metadata);
CREATE INDEX idx_documents_collection ON documents(chromadb_collection);
CREATE INDEX idx_documents_ingest_job ON documents(ingest_job_id);

-- Add trigger to update updated_at
CREATE OR REPLACE FUNCTION update_documents_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_documents_updated_at
    BEFORE UPDATE ON documents
    FOR EACH ROW
    EXECUTE FUNCTION update_documents_updated_at();

-- Add admin_uid to doc_ingest_jobs if not exists
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_name = 'doc_ingest_jobs'
        AND column_name = 'admin_uid'
    ) THEN
        ALTER TABLE doc_ingest_jobs ADD COLUMN admin_uid UUID REFERENCES users(id) ON DELETE CASCADE;
        CREATE INDEX idx_doc_ingest_jobs_admin_uid ON doc_ingest_jobs(admin_uid);
    END IF;
END $$;

-- Update existing columns in doc_ingest_jobs
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_name = 'doc_ingest_jobs'
        AND column_name = 'file_path'
    ) THEN
        ALTER TABLE doc_ingest_jobs ADD COLUMN file_path TEXT;
        ALTER TABLE doc_ingest_jobs ADD COLUMN image_paths TEXT[];
    END IF;
END $$;

COMMENT ON TABLE documents IS 'Tracks document ownership, file paths, and ChromaDB metadata per admin user';
COMMENT ON COLUMN documents.admin_uid IS 'Admin user who uploaded the document';
COMMENT ON COLUMN documents.file_path IS 'Full path to document file: /home/clover_docs/{admin_uid}/documents/{filename}';
COMMENT ON COLUMN documents.image_paths IS 'Array of paths to extracted images: /home/clover_docs/{admin_uid}/images/{image_name}';
COMMENT ON COLUMN documents.tags IS 'Tags for document categorization; filename is always included by default';
COMMENT ON COLUMN documents.chromadb_collection IS 'ChromaDB collection name where document chunks are stored';
COMMENT ON COLUMN documents.chromadb_doc_count IS 'Number of document chunks stored in ChromaDB';
