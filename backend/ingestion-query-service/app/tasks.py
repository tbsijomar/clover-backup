"""
Celery tasks for document ingestion pipeline
"""
import os
import json
import logging
from pathlib import Path
from celery import Celery
from typing import List, Dict, Any
import uuid
from datetime import datetime

from .config import settings
from .parsers import parser_factory
from .services import (
    chunking_service,
    metadata_extractor,
    embedding_service,
    chromadb_service
)
from .database import SessionLocal
from .models import DocIngestJob

# Configure logging
logging.basicConfig(level=settings.LOG_LEVEL)
logger = logging.getLogger(__name__)

# Initialize Celery
celery_app = Celery(
    "ingestion_tasks",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND
)

celery_app.conf.update(
    task_serializer=settings.CELERY_TASK_SERIALIZER,
    result_serializer=settings.CELERY_RESULT_SERIALIZER,
    accept_content=settings.CELERY_ACCEPT_CONTENT,
    timezone=settings.CELERY_TIMEZONE,
    enable_utc=settings.CELERY_ENABLE_UTC,
)


@celery_app.task(name="process_document")
def process_document(
    file_path: str,
    filename: str,
    job_id: str,
    collection_name: str,
    user_role: str = None,
    additional_metadata: Dict[str, Any] = None
) -> Dict[str, Any]:
    """
    Process a single document through the ingestion pipeline
    
    Pipeline:
    1. Parse document (extract text)
    2. Chunk text (500 tokens, 50 overlap)
    3. Extract metadata with GPT-4o-mini
    4. Generate embeddings with text-embedding-3-large
    5. Upsert to ChromaDB
    
    Args:
        file_path: Path to uploaded file
        filename: Original filename
        job_id: Unique job ID
        collection_name: Target ChromaDB collection
        user_role: Optional user role for access control
        additional_metadata: Optional additional metadata
        
    Returns:
        Result dictionary with status and metrics
    """
    try:
        logger.info(f"Starting ingestion for {filename} (job: {job_id})")
        
        # Create database session
        db = SessionLocal()
        
        try:
            # Get job from database
            db_job = db.query(DocIngestJob).filter(DocIngestJob.id == uuid.UUID(job_id)).first()
            
            if not db_job:
                logger.error(f"[{job_id}] Job not found in database")
                return {
                    "success": False,
                    "job_id": job_id,
                    "filename": filename,
                    "error": "Job not found in database"
                }
            
            # Step 1: Parse document
            logger.info(f"[{job_id}] Step 1/5: Parsing document...")
            db_job.status = "parsing"
            db_job.chunks_processed = 0  # Reset progress
            db.commit()
            
            parse_result = parser_factory.parse_document(file_path)
            
            if not parse_result["success"]:
                db_job.status = "failed"
                db_job.error_message = f"Parsing failed: {parse_result['error']}"
                db_job.finished_at = datetime.utcnow()
                db.commit()
                return {
                    "success": False,
                    "job_id": job_id,
                    "filename": filename,
                    "error": f"Parsing failed: {parse_result['error']}"
                }
            
            text = parse_result["text"]
            
            if not text.strip():
                db_job.status = "failed"
                db_job.error_message = "No text extracted from document"
                db_job.finished_at = datetime.utcnow()
                db.commit()
                return {
                    "success": False,
                    "job_id": job_id,
                    "filename": filename,
                    "error": "No text extracted from document"
                }
            
            # Step 2: Chunk text
            logger.info(f"[{job_id}] Step 2/5: Chunking text...")
            db_job.status = "chunking"
            db_job.chunks_processed = 1  # Step 1 complete
            db.commit()
            
            # Use chunk_with_metadata() to get chunks with technical metadata
            # (token count, code detection, chunk index, etc.)
            chunked_data = chunking_service.chunk_with_metadata(text)
            logger.info(f"[{job_id}] Created {len(chunked_data)} chunks with metadata")
            
            # Extract text and chunking metadata separately
            chunks = [chunk_data["text"] for chunk_data in chunked_data]
            chunking_metadata = [chunk_data["metadata"] for chunk_data in chunked_data]
            
            db_job.chunks_total = len(chunks)
            db_job.chunks_processed = 2  # Step 2 complete
            db.commit()
            
            # Step 3: Extract metadata for each chunk
            logger.info(f"[{job_id}] Step 3/5: Extracting metadata...")
            db_job.status = "extracting_metadata"
            db_job.chunks_processed = 3  # Step 3 in progress
            db.commit()
            
            # Extract semantic metadata and merge with chunking metadata
            extracted_metadatas = metadata_extractor.extract_batch(chunks)
            
            # Merge chunking metadata with extracted metadata
            chunk_metadatas = []
            for chunk_meta, extracted_meta in zip(chunking_metadata, extracted_metadatas):
                # Combine both metadata sources (chunking technical + semantic extraction)
                merged_metadata = {
                    **chunk_meta,  # Technical: token_count, has_code, code_language, chunk_index
                    **extracted_meta  # Semantic: system, module, version, topics, chunk_type
                }
                chunk_metadatas.append(merged_metadata)
            
            logger.info(f"[{job_id}] Merged chunking and semantic metadata for {len(chunk_metadatas)} chunks")
            
            # Step 4: Generate embeddings
            logger.info(f"[{job_id}] Step 4/5: Generating embeddings...")
            db_job.status = "embedding"
            db_job.chunks_processed = 4  # Step 4 in progress
            db.commit()
            
            embeddings = embedding_service.embed_batch(chunks)
            logger.info(f"[{job_id}] Generated {len(embeddings)} embeddings")
            
            # Prepare metadata with additional info
            final_metadatas = []
            for chunk_meta in chunk_metadatas:
                # Convert lists to comma-separated strings for ChromaDB compatibility
                # ChromaDB only accepts: str, int, float, bool, or None
                sanitized_meta = {}
                for key, value in chunk_meta.items():
                    if isinstance(value, list):
                        # Convert list to comma-separated string
                        sanitized_meta[key] = ", ".join(str(v) for v in value) if value else ""
                    elif isinstance(value, dict):
                        # Convert dict to JSON string
                        sanitized_meta[key] = json.dumps(value)
                    elif value is None:
                        sanitized_meta[key] = None
                    else:
                        # Keep scalar values as-is (str, int, float, bool)
                        sanitized_meta[key] = value

                # Start with base document metadata
                metadata = {
                    "source_filename": filename,
                    "source_uri": file_path,
                    **sanitized_meta,
                }

                if user_role:
                    metadata["user_role"] = user_role

                # User-provided metadata from frontend (system, tags, etc.)
                # This MUST override AI-extracted values to ensure user intent is preserved
                if additional_metadata:
                    logger.debug(f"[{job_id}] Adding user-provided metadata: {additional_metadata}")
                    # Sanitize and add additional_metadata - these override any AI-extracted values
                    for key, value in additional_metadata.items():
                        if isinstance(value, list):
                            metadata[key] = ", ".join(str(v) for v in value) if value else ""
                        elif isinstance(value, dict):
                            metadata[key] = json.dumps(value)
                        elif value is not None:
                            # Explicitly set user-provided values (system, tags, etc.)
                            metadata[key] = value

                # Log final metadata for debugging
                logger.debug(f"[{job_id}] Final metadata keys: {list(metadata.keys())}")
                if "system" in metadata:
                    logger.info(f"[{job_id}] Document system: {metadata['system']}")
                if "tags" in metadata:
                    logger.info(f"[{job_id}] Document tags: {metadata['tags']}")

                final_metadatas.append(metadata)
            
            # Step 5: Upsert to ChromaDB
            logger.info(f"[{job_id}] Step 5/5: Storing in ChromaDB...")
            db_job.status = "storing"
            db_job.chunks_processed = 5  # Step 5 in progress
            db.commit()
            
            upsert_result = chromadb_service.upsert_documents(
                collection_name=collection_name,
                texts=chunks,
                embeddings=embeddings,
                metadatas=final_metadatas,
                job_id=job_id
            )
            
            if not upsert_result["success"]:
                db_job.status = "failed"
                db_job.error_message = f"ChromaDB upsert failed: {upsert_result['error']}"
                db_job.finished_at = datetime.utcnow()
                db.commit()
                return {
                    "success": False,
                    "job_id": job_id,
                    "filename": filename,
                    "error": f"ChromaDB upsert failed: {upsert_result['error']}"
                }
            
            # Update job to completed
            db_job.status = "completed"
            db_job.chunks_processed = len(chunks)  # Final: actual chunk count
            db_job.finished_at = datetime.utcnow()
            db.commit()
            
            # Cleanup: Delete uploaded file
            try:
                os.remove(file_path)
                logger.info(f"[{job_id}] Cleaned up file: {file_path}")
            except Exception as e:
                logger.warning(f"[{job_id}] Could not delete file {file_path}: {e}")
            
            logger.info(f"[{job_id}] ✅ Completed ingestion for {filename}")
            
            return {
                "success": True,
                "job_id": job_id,
                "filename": filename,
                "chunks_created": len(chunks),
                "documents_stored": upsert_result["documents_added"],
                "collection": collection_name,
                "error": None
            }
            
        finally:
            db.close()
        
    except Exception as e:
        logger.error(f"[{job_id}] Error processing {filename}: {e}", exc_info=True)
        
        # Update database with error
        try:
            db = SessionLocal()
            try:
                db_job = db.query(DocIngestJob).filter(DocIngestJob.id == uuid.UUID(job_id)).first()
                if db_job:
                    db_job.status = "failed"
                    db_job.error_message = str(e)
                    db_job.finished_at = datetime.utcnow()
                    db.commit()
                    logger.info(f"[{job_id}] Updated job status to failed in database")
            finally:
                db.close()
        except Exception as db_error:
            logger.error(f"[{job_id}] Failed to update database with error: {db_error}")
        
        return {
            "success": False,
            "job_id": job_id,
            "filename": filename,
            "error": str(e)
        }


@celery_app.task(name="process_batch")
def process_batch(
    file_paths: List[str],
    filenames: List[str],
    job_id: str,
    collection_name: str,
    user_role: str = None,
    additional_metadata: Dict[str, Any] = None
) -> Dict[str, Any]:
    """
    Process multiple documents in a batch

    Args:
        file_paths: List of file paths
        filenames: List of original filenames
        job_id: Unique job ID
        collection_name: Target ChromaDB collection
        user_role: Optional user role
        additional_metadata: Optional additional metadata

    Returns:
        Batch result dictionary
    """
    results = []

    for file_path, filename in zip(file_paths, filenames):
        result = process_document(
            file_path=file_path,
            filename=filename,
            job_id=job_id,
            collection_name=collection_name,
            user_role=user_role,
            additional_metadata=additional_metadata
        )
        results.append(result)

    # Aggregate results
    total = len(results)
    successful = sum(1 for r in results if r["success"])
    failed = total - successful
    total_chunks = sum(r.get("chunks_created", 0) for r in results if r["success"])
    total_docs = sum(r.get("documents_stored", 0) for r in results if r["success"])

    return {
        "success": failed == 0,
        "job_id": job_id,
        "total_files": total,
        "successful_files": successful,
        "failed_files": failed,
        "total_chunks": total_chunks,
        "total_documents": total_docs,
        "results": results
    }


@celery_app.task(name="process_github_repository")
def process_github_repository(
    repo_url: str,
    job_id: str,
    collection_name: str,
    exclude_patterns: List[str] = None,
    include_patterns: List[str] = None,
    branch: str = None,
    max_file_size: int = None,
    metadata_tags: List[str] = None,
    system: str = None,
    user_role: str = None
) -> Dict[str, Any]:
    """
    Process a GitHub repository through the ingestion pipeline (async)

    Pipeline:
    1. Fetch repository content using GitIngest
    2. Parse and extract files based on include/exclude patterns
    3. Chunk the repository content with markdown-aware splitting
    4. Extract metadata with GPT-4o-mini
    5. Generate embeddings with text-embedding-3-large
    6. Store in ChromaDB

    Args:
        repo_url: GitHub repository URL
        job_id: Unique job ID
        collection_name: Target ChromaDB collection
        exclude_patterns: Patterns to exclude
        include_patterns: Patterns to include
        branch: Branch to analyze
        max_file_size: Maximum file size in bytes
        metadata_tags: Additional metadata tags
        user_role: Optional user role for access control

    Returns:
        Result dictionary with status and metrics
    """
    try:
        logger.info(f"Starting GitHub repository ingestion for {repo_url} (job: {job_id})")

        # Import required services
        from app.parsers.github_parser import GitHubParser
        from langchain_text_splitters import Language
        import asyncio

        # Create database session
        db = SessionLocal()

        try:
            # Get job from database
            db_job = db.query(DocIngestJob).filter(DocIngestJob.id == uuid.UUID(job_id)).first()

            if not db_job:
                logger.error(f"[{job_id}] Job not found in database")
                return {
                    "success": False,
                    "job_id": job_id,
                    "repo_url": repo_url,
                    "error": "Job not found in database"
                }

            # Step 1: Parse repository using GitHubParser
            logger.info(f"[{job_id}] Step 1/5: Fetching repository content...")
            db_job.status = "parsing"
            db_job.chunks_processed = 0
            db.commit()

            parser = GitHubParser()

            # Run async parser in sync context
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                parse_result = loop.run_until_complete(
                    parser.parse_async(
                        repo_url=repo_url,
                        exclude_patterns=exclude_patterns,
                        include_patterns=include_patterns,
                        max_file_size=max_file_size,
                        branch=branch
                    )
                )
            finally:
                loop.close()

            if not parse_result['success']:
                db_job.status = "failed"
                db_job.error_message = parse_result['error']
                db_job.finished_at = datetime.utcnow()
                db.commit()
                return {
                    "success": False,
                    "job_id": job_id,
                    "repo_url": repo_url,
                    "error": f"Failed to fetch repository: {parse_result['error']}"
                }

            text = parse_result['content']

            if not text.strip():
                db_job.status = "failed"
                db_job.error_message = "No content extracted from repository"
                db_job.finished_at = datetime.utcnow()
                db.commit()
                return {
                    "success": False,
                    "job_id": job_id,
                    "repo_url": repo_url,
                    "error": "No content extracted from repository"
                }

            # Step 2: Chunk the repository content
            logger.info(f"[{job_id}] Step 2/5: Chunking repository content...")
            db_job.status = "chunking"
            db_job.chunks_processed = 1
            db.commit()

            chunked_data = chunking_service.chunk_with_metadata(
                text=text,
                language=Language.MARKDOWN
            )

            logger.info(f"[{job_id}] Created {len(chunked_data)} chunks with markdown-aware splitting")

            chunks = [chunk_data["text"] for chunk_data in chunked_data]
            chunking_metadata = [chunk_data["metadata"] for chunk_data in chunked_data]

            db_job.chunks_total = len(chunks)
            db_job.chunks_processed = 2
            db.commit()

            # Step 3: Extract semantic metadata
            logger.info(f"[{job_id}] Step 3/5: Extracting metadata...")
            db_job.status = "extracting_metadata"
            db_job.chunks_processed = 3
            db.commit()

            extracted_metadatas = metadata_extractor.extract_batch(chunks)

            # Merge chunking metadata with extracted metadata
            chunk_metadatas = []
            for chunk_meta, extracted_meta in zip(chunking_metadata, extracted_metadatas):
                merged_metadata = {
                    **chunk_meta,
                    **extracted_meta
                }
                chunk_metadatas.append(merged_metadata)

            logger.info(f"[{job_id}] Merged chunking and semantic metadata for {len(chunk_metadatas)} chunks")

            # Step 4: Generate embeddings
            logger.info(f"[{job_id}] Step 4/5: Generating embeddings...")
            db_job.status = "embedding"
            db_job.chunks_processed = 4
            db.commit()

            embeddings = embedding_service.embed_batch(chunks)
            logger.info(f"[{job_id}] Generated {len(embeddings)} embeddings")

            # Step 5: Prepare metadata and store in ChromaDB
            logger.info(f"[{job_id}] Step 5/5: Storing in ChromaDB...")
            db_job.status = "storing"
            db_job.chunks_processed = 5
            db.commit()

            # Prepare final metadata for ChromaDB
            final_metadatas = []
            for chunk_meta in chunk_metadatas:
                # Sanitize metadata for ChromaDB
                sanitized_meta = {}
                for key, value in chunk_meta.items():
                    if isinstance(value, list):
                        sanitized_meta[key] = ", ".join(str(v) for v in value) if value else ""
                    elif isinstance(value, dict):
                        sanitized_meta[key] = json.dumps(value)
                    elif value is None:
                        sanitized_meta[key] = None
                    else:
                        sanitized_meta[key] = value

                metadata = {
                    "source_filename": parse_result['metadata'].get('repository_name', repo_url),
                    "source_uri": repo_url,
                    **sanitized_meta,
                    "ingest_job_id": job_id,
                    "ingested_at": datetime.utcnow().isoformat(),
                    "source_type": "github_repository",
                }

                # Add user-provided metadata
                if user_role:
                    metadata["user_role"] = user_role

                # Add system field if provided (user-selected from frontend)
                # This MUST override any AI-extracted system value
                if system:
                    metadata["system"] = system
                    logger.info(f"[{job_id}] Setting user-provided system: {system}")

                # Add metadata tags if provided (converted to comma-separated string)
                if metadata_tags:
                    metadata["tags"] = ", ".join(metadata_tags)
                    logger.info(f"[{job_id}] Setting user-provided tags: {', '.join(metadata_tags)}")

                # Add repository-specific metadata
                if parse_result['metadata'].get('files_analyzed'):
                    metadata["repo_files_analyzed"] = parse_result['metadata']['files_analyzed']
                if parse_result['metadata'].get('estimated_tokens'):
                    metadata["repo_estimated_tokens"] = parse_result['metadata']['estimated_tokens']
                if branch:
                    metadata["repo_branch"] = branch

                final_metadatas.append(metadata)

            # Upsert to ChromaDB
            upsert_result = chromadb_service.upsert_documents(
                collection_name=collection_name,
                texts=chunks,
                embeddings=embeddings,
                metadatas=final_metadatas,
                job_id=job_id
            )

            if not upsert_result["success"]:
                db_job.status = "failed"
                db_job.error_message = f"ChromaDB upsert failed: {upsert_result['error']}"
                db_job.finished_at = datetime.utcnow()
                db.commit()
                return {
                    "success": False,
                    "job_id": job_id,
                    "repo_url": repo_url,
                    "error": f"ChromaDB upsert failed: {upsert_result['error']}"
                }

            # Update job status to completed
            db_job.status = "completed"
            db_job.chunks_processed = len(chunks)
            db_job.finished_at = datetime.utcnow()
            db.commit()

            logger.info(f"[{job_id}] ✅ Successfully ingested GitHub repository {repo_url}: {upsert_result['documents_added']} documents stored")

            return {
                "success": True,
                "job_id": job_id,
                "repo_url": repo_url,
                "repository_name": parse_result['metadata'].get('repository_name'),
                "files_analyzed": parse_result['metadata'].get('files_analyzed'),
                "chunks_created": len(chunks),
                "documents_stored": upsert_result["documents_added"],
                "collection": collection_name,
                "error": None
            }

        finally:
            db.close()

    except Exception as e:
        logger.error(f"[{job_id}] Error processing GitHub repository {repo_url}: {e}", exc_info=True)

        # Update database with error
        try:
            db = SessionLocal()
            try:
                db_job = db.query(DocIngestJob).filter(DocIngestJob.id == uuid.UUID(job_id)).first()
                if db_job:
                    db_job.status = "failed"
                    db_job.error_message = str(e)
                    db_job.finished_at = datetime.utcnow()
                    db.commit()
                    logger.info(f"[{job_id}] Updated job status to failed in database")
            finally:
                db.close()
        except Exception as db_error:
            logger.error(f"[{job_id}] Failed to update database with error: {db_error}")

        return {
            "success": False,
            "job_id": job_id,
            "repo_url": repo_url,
            "error": str(e)
        }

