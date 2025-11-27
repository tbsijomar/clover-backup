"""
FastAPI service for document ingestion
"""
import os
import uuid
import logging
from pathlib import Path
from typing import List, Optional
from datetime import datetime
from contextlib import asynccontextmanager

from fastapi import FastAPI, File, UploadFile, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from .config import settings
from .database import get_db, init_db, close_db
from .models import DocIngestJob
from .schemas import (
    UploadFileResponse,
    IngestionJobRequest,
    IngestionJobResponse,
    IngestionJobStatus,
    CollectionStats,
    HealthCheck,
    FileStatus,
    QueryRequest,
    QueryResponse,
    SearchResult,
    GitHubIngestionRequest,
    GitHubIngestionResponse
)
from .tasks import celery_app, process_document, process_batch, process_github_repository
from .services import chromadb_service, query_service
from .dependencies import get_current_admin_user, verify_bot_secret

# Configure logging
logging.basicConfig(level=settings.LOG_LEVEL)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup and shutdown events"""
    # Startup
    init_db()
    logger.info("Ingestion service started")
    yield
    # Shutdown
    close_db()
    logger.info("Ingestion service shutdown")


# Initialize FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None,
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure properly in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create upload directory
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)


@app.get("/")
async def root(
    _current_admin=Depends(get_current_admin_user)
):
    """Root endpoint"""
    return {
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running"
    }


@app.get(f"{settings.API_PREFIX}/health", response_model=HealthCheck)
async def health_check(
    _current_admin=Depends(get_current_admin_user)
):
    """Health check endpoint"""
    
    # Check ChromaDB connection
    chromadb_connected = False
    try:
        chromadb_service.client.heartbeat()
        chromadb_connected = True
    except Exception as e:
        logger.error(f"ChromaDB health check failed: {e}")
    
    # Check OpenAI configuration
    openai_configured = bool(settings.OPENAI_API_KEY)
    
    return HealthCheck(
        service=settings.APP_NAME,
        status="healthy" if chromadb_connected else "degraded",
        version=settings.APP_VERSION,
        chromadb_connected=chromadb_connected,
        openai_configured=openai_configured
    )


@app.post(
    f"{settings.API_PREFIX}/upload",
    response_model=List[UploadFileResponse]
)
async def upload_files(
    files: List[UploadFile] = File(...),
    collection_name: Optional[str] = None,
    db: Session = Depends(get_db),
    current_admin=Depends(get_current_admin_user)
):
    """
    Upload multiple files for ingestion
    
    Supported formats: .pdf, .docx, .pptx, .md
    """
    if not files:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"detail": "No files provided"}
        )
    
    responses = []
    
    for file in files:
        # Generate unique job ID for each file
        job_id = str(uuid.uuid4())
        
        # Validate file extension
        file_ext = Path(file.filename).suffix.lower()
        if file_ext not in settings.ALLOWED_EXTENSIONS:
            logger.warning(f"Unsupported file type: {file.filename} ({file_ext})")
            responses.append(
                UploadFileResponse(
                    job_id=job_id,
                    filename=file.filename,
                    file_path="",
                    status=FileStatus.FAILED,
                    message=f"Unsupported file type: {file_ext}"
                )
            )
            continue
        
        # Check file size
        file.file.seek(0, 2)  # Seek to end
        file_size = file.file.tell()
        file.file.seek(0)  # Reset
        
        if file_size > settings.MAX_FILE_SIZE:
            logger.warning(f"File too large: {file.filename} ({file_size / (1024*1024):.2f}MB)")
            responses.append(
                UploadFileResponse(
                    job_id=job_id,
                    filename=file.filename,
                    file_path="",
                    status=FileStatus.FAILED,
                    message=f"File too large: {file_size / (1024*1024):.2f}MB"
                )
            )
            continue
        
        # Save file
        try:
            file_path = os.path.join(
                settings.UPLOAD_DIR,
                f"{job_id}_{file.filename}"
            )
            
            with open(file_path, "wb") as f:
                content = await file.read()
                f.write(content)
            
            # Create database record
            db_job = DocIngestJob(
                id=uuid.UUID(job_id),
                filename=file.filename,
                file_size_bytes=file_size,
                format=file_ext.lstrip('.'),
                _metadata={"collection_name": collection_name} if collection_name else {},
                status="pending",
                chromadb_collection=collection_name or settings.CHROMADB_COLLECTION_MAIN,
                created_by=current_admin.get("name") if current_admin else None  # Will be set from JWT token if available
            )
            
            db.add(db_job)
            db.commit()
            db.refresh(db_job)
            
            responses.append(
                UploadFileResponse(
                    job_id=job_id,
                    filename=file.filename,
                    file_path=file_path,
                    status=FileStatus.PENDING,
                    message="File uploaded successfully"
                )
            )
            
            logger.info(f"Uploaded: {file.filename} -> {file_path}, Job ID: {job_id}")
            
        except Exception as e:
            logger.error(f"Error uploading {file.filename}: {e}", exc_info=True)
            db.rollback()
            responses.append(
                UploadFileResponse(
                    job_id=job_id,
                    filename=file.filename,
                    file_path="",
                    status=FileStatus.FAILED,
                    message=f"Upload failed: {str(e)}"
                )
            )
    
    return responses


@app.post(
    f"{settings.API_PREFIX}/ingest",
    response_model=IngestionJobResponse
)
async def start_ingestion(
    request: IngestionJobRequest,
    db: Session = Depends(get_db),
    _current_admin=Depends(get_current_admin_user)
):
    """
    Start the ingestion pipeline for uploaded files
    
    This will:
    1. Parse documents
    2. Chunk text
    3. Extract metadata with GPT-4o-mini
    4. Generate embeddings with text-embedding-3-large
    5. Store in ChromaDB
    """
    job_id = request.job_id
    
    # Check if job exists in database
    db_job = db.query(DocIngestJob).filter(DocIngestJob.id == uuid.UUID(job_id)).first()
    
    if not db_job:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={"detail": f"Job {job_id} not found"}
        )
    
    # Update job metadata and status
    db_job._metadata = request.additional_metadata or {}
    db_job.chromadb_collection = request.collection_name
    db_job.status = "parsing"
    db_job.started_at = datetime.utcnow()
    
    db.commit()
    
    try:
        # Get file path from job
        file_path = os.path.join(settings.UPLOAD_DIR, f"{job_id}_{db_job.filename}")
        
        # Submit Celery task
        task = process_batch.apply_async(
            kwargs={
                "file_paths": [file_path],
                "filenames": [db_job.filename],
                "job_id": job_id,
                "collection_name": request.collection_name,
                "user_role": request.user_role,
                "additional_metadata": request.additional_metadata
            }
        )
        
        logger.info(f"Started ingestion job {job_id} with task {task.id}")
        
        return IngestionJobResponse(
            job_id=job_id,
            status=FileStatus.PARSING,
            message="Ingestion started",
            files_processed=0,
            chunks_created=0,
            documents_stored=0
        )
        
    except Exception as e:
        logger.error(f"Error starting ingestion for {job_id}: {e}")
        db_job.status = "failed"
        db_job.error_message = str(e)
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to start ingestion: {str(e)}"
        )


@app.get(
    f"{settings.API_PREFIX}/jobs",
    response_model=List[IngestionJobStatus]
)
async def get_all_jobs(
    db: Session = Depends(get_db),
    _current_admin=Depends(get_current_admin_user)
):
    """Get status of all ingestion jobs"""
    
    # Fetch all jobs from database
    db_jobs = db.query(DocIngestJob).order_by(DocIngestJob.created_at.desc()).all()
    
    jobs_list = []
    
    for db_job in db_jobs:
        jobs_list.append(
            IngestionJobStatus(
                job_id=str(db_job.id),
                status=db_job.status,
                files=[{
                    "filename": db_job.filename,
                    "file_path": os.path.join(settings.UPLOAD_DIR, f"{db_job.id}_{db_job.filename}")
                }],
                progress={
                    "collection_name": db_job.chromadb_collection,
                    "chunks_created": db_job.chunks_total,
                    "chunks_processed": db_job.chunks_processed,
                    "additional_metadata": db_job._metadata
                },
                created_at=db_job.created_at.isoformat() if db_job.created_at else None,
                completed_at=db_job.finished_at.isoformat() if db_job.finished_at else None,
                error=db_job.error_message
            )
        )
    
    return jobs_list


@app.get(
    f"{settings.API_PREFIX}/jobs/{{job_id}}",
    response_model=IngestionJobStatus
)
async def get_job_status(
    job_id: str,
    db: Session = Depends(get_db),
    _current_admin=Depends(get_current_admin_user)
):
    """Get status of an ingestion job"""
    
    # Fetch job from database
    db_job = db.query(DocIngestJob).filter(DocIngestJob.id == uuid.UUID(job_id)).first()
    
    if not db_job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job {job_id} not found"
        )
    
    return IngestionJobStatus(
        job_id=str(db_job.id),
        status=db_job.status,
        files=[{
            "filename": db_job.filename,
            "file_path": os.path.join(settings.UPLOAD_DIR, f"{db_job.id}_{db_job.filename}")
        }],
        progress={
            "collection_name": db_job.chromadb_collection,
            "chunks_created": db_job.chunks_total,
            "chunks_processed": db_job.chunks_processed,
            "additional_metadata": db_job._metadata
        },
        created_at=db_job.created_at.isoformat() if db_job.created_at else None,
        completed_at=db_job.finished_at.isoformat() if db_job.finished_at else None,
        error=db_job.error_message
    )


@app.get(
    f"{settings.API_PREFIX}/collections/{{collection_name}}/stats",
    response_model=CollectionStats
)
async def get_collection_stats(
    collection_name: str,
    _current_admin=Depends(get_current_admin_user)
):
    """Get statistics for a ChromaDB collection"""
    
    result = chromadb_service.get_collection_stats(collection_name)
    
    if not result["success"]:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=result["error"]
        )
    
    stats = result["stats"]
    
    return CollectionStats(
        collection_name=stats["name"],
        document_count=stats["count"],
        metadata=stats["metadata"]
    )


@app.delete(f"{settings.API_PREFIX}/jobs/{{job_id}}")
async def rollback_job(
    job_id: str,
    db: Session = Depends(get_db),
    _current_admin=Depends(get_current_admin_user)
):
    """Rollback/delete all documents from a specific job"""
    
    # Fetch job from database
    db_job = db.query(DocIngestJob).filter(DocIngestJob.id == uuid.UUID(job_id)).first()
    
    if not db_job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job {job_id} not found"
        )
    
    collection_name = db_job.chromadb_collection
    
    if not collection_name:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Job has no associated collection"
        )
    
    # Delete from ChromaDB
    result = chromadb_service.delete_by_job_id(collection_name, job_id)
    
    if not result["success"]:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=result["error"]
        )
    
    # Delete from database
    db.delete(db_job)
    db.commit()
    
    return {
        "message": f"Successfully rolled back job {job_id}",
        "job_id": job_id,
        "collection": collection_name
    }


@app.post(f"{settings.API_PREFIX}/jobs/{{job_id}}/retry")
async def retry_job(
    job_id: str,
    db: Session = Depends(get_db),
    _current_admin=Depends(get_current_admin_user)
):
    """Retry a failed ingestion job"""
    
    # Fetch job from database
    db_job = db.query(DocIngestJob).filter(DocIngestJob.id == uuid.UUID(job_id)).first()
    
    if not db_job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job {job_id} not found"
        )
    
    if db_job.status != "failed":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Job is not in failed state (current status: {db_job.status})"
        )
    
    # Check if file still exists
    file_path = os.path.join(settings.UPLOAD_DIR, f"{job_id}_{db_job.filename}")
    if not os.path.exists(file_path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Source file no longer exists. Please re-upload the document."
        )
    
    # Reset job status
    db_job.status = "pending"
    db_job.error_message = None
    db_job.started_at = None
    db_job.finished_at = None
    db_job.chunks_processed = 0
    db.commit()
    
    try:
        # Submit Celery task
        task = process_batch.apply_async(
            kwargs={
                "file_paths": [file_path],
                "filenames": [db_job.filename],
                "job_id": job_id,
                "collection_name": db_job.chromadb_collection,
                "user_role": None,
                "additional_metadata": db_job._metadata or {}
            }
        )
        
        logger.info(f"Retrying ingestion job {job_id} with task {task.id}")
        
        return {
            "message": f"Job {job_id} retry initiated",
            "job_id": job_id,
            "status": "pending"
        }
        
    except Exception as e:
        logger.error(f"Error retrying ingestion for {job_id}: {e}")
        db_job.status = "failed"
        db_job.error_message = f"Retry failed: {str(e)}"
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retry ingestion: {str(e)}"
        )


@app.post(
    f"{settings.API_PREFIX}/ingest/github",
    response_model=GitHubIngestionResponse
)
async def ingest_github_repository(
    request: GitHubIngestionRequest,
    db: Session = Depends(get_db),
    _current_admin=Depends(get_current_admin_user)
):
    """
    Ingest a GitHub repository into ChromaDB (background processing)

    This endpoint will submit a background task that:
    1. Fetches repository content using GitIngest
    2. Parses and extracts files based on include/exclude patterns
    3. Chunks the repository content with markdown-aware splitting
    4. Extracts metadata with GPT-4o-mini
    5. Generates embeddings with text-embedding-3-large
    6. Stores in ChromaDB

    Args:
        request: GitHubIngestionRequest with repo URL, patterns, and metadata

    Returns:
        GitHubIngestionResponse with job status
    """
    job_id = str(uuid.uuid4())

    try:
        logger.info(f"Submitting GitHub repository ingestion job for {request.repo_url}")

        # Create job record in database
        db_job = DocIngestJob(
            id=uuid.UUID(job_id),
            filename=request.repo_url.split('/')[-1],  # Use repo name as filename
            file_size_bytes=0,  # Unknown for repos
            chromadb_collection=request.collection_name,
            format="github_repository",
            status="pending",
            created_by=_current_admin.get("name") if _current_admin else None,
            created_at=datetime.utcnow(),
            _metadata={
                "source_type": "github_repository",
                "repo_url": request.repo_url,
                "system": request.system,
                "metadata_tags": request.metadata_tags or [],
                "exclude_patterns": request.exclude_patterns or [],
                "include_patterns": request.include_patterns or [],
                "branch": request.branch
            }
        )
        db.add(db_job)
        db.commit()

        # Submit Celery task for background processing
        task = process_github_repository.apply_async(
            kwargs={
                "repo_url": request.repo_url,
                "job_id": job_id,
                "collection_name": request.collection_name,
                "exclude_patterns": request.exclude_patterns,
                "include_patterns": request.include_patterns,
                "branch": request.branch,
                "max_file_size": request.max_file_size,
                "metadata_tags": request.metadata_tags,
                "system": request.system,
                "user_role": request.user_role
            }
        )

        logger.info(f"Started GitHub ingestion job {job_id} with task {task.id}")

        return GitHubIngestionResponse(
            job_id=job_id,
            repo_url=request.repo_url,
            status=FileStatus.PENDING,
            message="GitHub repository ingestion started in background",
            repository_name=None,
            files_analyzed=None,
            chunks_created=None,
            documents_stored=None
        )

    except Exception as e:
        logger.error(f"Error submitting GitHub ingestion job for {request.repo_url}: {e}", exc_info=True)

        # Update job status to failed if job was created
        if 'db_job' in locals():
            db_job.status = "failed"
            db_job.error_message = str(e)
            db_job.finished_at = datetime.utcnow()
            db.commit()

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to start GitHub repository ingestion: {str(e)}"
        )


@app.post(
    f"{settings.API_PREFIX}/query",
    response_model=QueryResponse
)
async def query_documents(
    request: QueryRequest,
    _current_admin=Depends(get_current_admin_user)
):
    """
    Query documents using hybrid search pipeline

    Pipeline:
    1. Query Expansion (GPT-4o-mini generates 2 variations)
    2. Dense Search (ChromaDB vector search, n=15)
    3. Sparse Search (BM25 keyword search, n=15)
    4. Reciprocal Rank Fusion (RRF to combine results)
    5. Reranking (JINA AI reranker, top 10)

    With Redis caching at multiple stages.
    """
    try:
        result = query_service.query(
            query=request.query,
            collection_name=request.collection_name,
            top_k=request.top_k,
            filters=request.filters,
            use_cache=True,
            expand_queries=True,
            use_hybrid_search=True,
            use_reranking=True
        )

        # Convert to response model
        search_results = [
            SearchResult(
                id=r['id'],
                text=r['text'],
                metadata=r['metadata'],
                score=r['score'],
                source=r['source']
            )
            for r in result['results']
        ]

        return QueryResponse(
            query=result['query'],
            expanded_queries=result['expanded_queries'],
            results=search_results,
            total_results=result['total_results'],
            processing_time_ms=result['processing_time_ms'],
            cache_hit=result['cache_hit'],
            search_strategy=result['search_strategy']
        )

    except Exception as e:
        logger.error(f"Error in query endpoint: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Query failed: {str(e)}"
        )


@app.post(
    f"{settings.API_PREFIX}/query/simple",
    response_model=QueryResponse
)
async def simple_query(
    request: QueryRequest,
    _current_admin=Depends(get_current_admin_user)
):
    """
    Simple query using only dense search (no expansion, no BM25, no reranking)

    Useful for testing or when faster response times are needed.
    """
    try:
        result = query_service.query(
            query=request.query,
            collection_name=request.collection_name,
            top_k=request.top_k,
            filters=request.filters,
            use_cache=True,
            expand_queries=False,
            use_hybrid_search=False,
            use_reranking=False
        )

        search_results = [
            SearchResult(
                id=r['id'],
                text=r['text'],
                metadata=r['metadata'],
                score=r['score'],
                source=r['source']
            )
            for r in result['results']
        ]

        return QueryResponse(
            query=result['query'],
            expanded_queries=result['expanded_queries'],
            results=search_results,
            total_results=result['total_results'],
            processing_time_ms=result['processing_time_ms'],
            cache_hit=result['cache_hit'],
            search_strategy=result['search_strategy']
        )

    except Exception as e:
        logger.error(f"Error in simple query endpoint: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Query failed: {str(e)}"
        )


@app.post(
    f"{settings.API_PREFIX}/query/bot",
    response_model=QueryResponse
)
async def bot_query(
    request: QueryRequest,
    _bot_authenticated: bool = Depends(verify_bot_secret)
):
    """
    Bot query endpoint for agent-orchestrator (no admin auth required)
    
    Uses hybrid search pipeline (same as /query endpoint):
    1. Query Expansion (GPT-4o-mini generates 2 variations)
    2. Dense Search (ChromaDB vector search, n=15)
    3. Sparse Search (BM25 keyword search, n=15)
    4. Reciprocal Rank Fusion (RRF to combine results)
    5. Reranking (JINA AI reranker, top 10)
    
    Authentication: Requires BOT_API_SECRET in Authorization header
    """
    try:
        result = query_service.query(
            query=request.query,
            collection_name=request.collection_name,
            top_k=request.top_k,
            filters=request.filters,
            use_cache=True,
            expand_queries=True,
            use_hybrid_search=True,
            use_reranking=True
        )

        # Convert to response model
        search_results = [
            SearchResult(
                id=r['id'],
                text=r['text'],
                metadata=r['metadata'],
                score=r['score'],
                source=r['source']
            )
            for r in result['results']
        ]

        return QueryResponse(
            query=result['query'],
            expanded_queries=result['expanded_queries'],
            results=search_results,
            total_results=result['total_results'],
            processing_time_ms=result['processing_time_ms'],
            cache_hit=result['cache_hit'],
            search_strategy=result['search_strategy']
        )

    except Exception as e:
        logger.error(f"Error in bot query endpoint: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Query failed: {str(e)}"
        )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG
    )
