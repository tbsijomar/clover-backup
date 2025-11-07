"""
Pydantic schemas for ingestion service
"""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


class FileStatus(str, Enum):
    """File processing status"""
    PENDING = "pending"
    PARSING = "parsing"
    CHUNKING = "chunking"
    EXTRACTING_METADATA = "extracting_metadata"
    EMBEDDING = "embedding"
    STORING = "storing"
    COMPLETED = "completed"
    FAILED = "failed"


class ChunkType(str, Enum):
    """Type of document chunk"""
    TEXT = "text"
    TABLE = "table"
    CODE = "code"
    FORMULA = "formula"


class SystemType(str, Enum):
    """System type for documents"""
    PEOPLENAVEX = "PeopleNaveeX"
    SAP_B1 = "SAP B1"
    CUSTOM = "Custom"


class ModuleType(str, Enum):
    """Module type for documents"""
    PAYROLL = "Payroll"
    GL = "GL"
    AR = "AR"
    AP = "AP"
    HR = "HR"
    CUSTOM = "Custom"


class UploadFileResponse(BaseModel):
    """Response for file upload"""
    job_id: str = Field(..., description="Unique job ID for tracking")
    filename: str = Field(..., description="Original filename")
    file_path: str = Field(..., description="Stored file path")
    status: FileStatus = Field(default=FileStatus.PENDING)
    message: str = Field(..., description="Status message")


class IngestionJobRequest(BaseModel):
    """Request to start ingestion job"""
    job_id: str = Field(..., description="Job ID from upload")
    collection_name: str = Field(..., description="Target ChromaDB collection")
    user_role: Optional[str] = Field(None, description="User role for access control")
    additional_metadata: Optional[Dict[str, Any]] = Field(
        default=None, 
        description="Additional metadata to attach"
    )


class IngestionJobResponse(BaseModel):
    """Response for ingestion job"""
    job_id: str
    status: FileStatus
    message: str
    files_processed: int = 0
    chunks_created: int = 0
    documents_stored: int = 0
    errors: List[str] = []


class IngestionJobStatus(BaseModel):
    """Status of an ingestion job"""
    job_id: str
    status: FileStatus
    files: List[Dict[str, Any]] = []
    progress: Dict[str, Any] = {}
    created_at: datetime
    completed_at: Optional[datetime] = None
    error: Optional[str] = None


class ChunkMetadata(BaseModel):
    """Metadata for a document chunk"""
    source_filename: str
    source_uri: str
    system: SystemType
    module: ModuleType
    version: str
    topics: List[str]
    chunk_type: ChunkType
    chunk_index: int
    token_count: int
    ingest_job_id: str
    ingested_at: str
    user_role: Optional[str] = None


class DocumentChunk(BaseModel):
    """A document chunk with text and metadata"""
    text: str
    metadata: ChunkMetadata
    embedding: Optional[List[float]] = None


class CollectionStats(BaseModel):
    """Statistics for a ChromaDB collection"""
    collection_name: str
    document_count: int
    metadata: Dict[str, Any]


class HealthCheck(BaseModel):
    """Health check response"""
    service: str
    status: str
    version: str
    chromadb_connected: bool
    openai_configured: bool


# Query Service Schemas

class QueryRequest(BaseModel):
    """Request for document query"""
    query: str = Field(..., description="Search query")
    collection_name: str = Field(default="clover_docs", description="ChromaDB collection to search")
    top_k: int = Field(default=10, description="Number of results to return")
    filters: Optional[Dict[str, Any]] = Field(None, description="Metadata filters")
    user_role: Optional[str] = Field(None, description="User role for access control")


class SearchResult(BaseModel):
    """Individual search result"""
    id: str = Field(..., description="Document ID")
    text: str = Field(..., description="Document text")
    metadata: Dict[str, Any] = Field(..., description="Document metadata")
    score: float = Field(..., description="Relevance score")
    source: str = Field(..., description="Search source (dense, sparse, reranked)")


class QueryResponse(BaseModel):
    """Response for document query"""
    query: str = Field(..., description="Original query")
    expanded_queries: List[str] = Field(..., description="Expanded queries")
    results: List[SearchResult] = Field(..., description="Search results")
    total_results: int = Field(..., description="Total number of results")
    processing_time_ms: float = Field(..., description="Query processing time in milliseconds")
    cache_hit: bool = Field(default=False, description="Whether results came from cache")
    search_strategy: str = Field(..., description="Search strategy used")


class QueryStats(BaseModel):
    """Statistics for query service"""
    total_queries: int
    cache_hit_rate: float
    average_processing_time_ms: float
    dense_search_count: int
    sparse_search_count: int
    rerank_count: int


# GitHub Repository Ingestion Schemas

class GitHubIngestionRequest(BaseModel):
    """Request for GitHub repository ingestion"""
    repo_url: str = Field(..., description="GitHub repository URL")
    collection_name: str = Field(..., description="Target ChromaDB collection")
    exclude_patterns: Optional[List[str]] = Field(
        None,
        description="Patterns to exclude (e.g., ['*.log', 'node_modules/*', 'venv/'])"
    )
    include_patterns: Optional[List[str]] = Field(
        None,
        description="Patterns to include (e.g., ['*.py', '*.js', '*.md'])"
    )
    branch: Optional[str] = Field(
        None,
        description="Specific branch to analyze (defaults to repo's default branch)"
    )
    max_file_size: Optional[int] = Field(
        None,
        description="Maximum file size in bytes to process"
    )
    metadata_tags: Optional[List[str]] = Field(None, description="Additional metadata tags")
    user_role: Optional[str] = Field(None, description="User role for access control")


class GitHubIngestionResponse(BaseModel):
    """Response for GitHub repository ingestion"""
    job_id: str = Field(..., description="Unique job ID for tracking")
    repo_url: str = Field(..., description="Repository URL")
    status: FileStatus = Field(..., description="Processing status")
    message: str = Field(..., description="Status message")
    repository_name: Optional[str] = Field(None, description="Repository name")
    files_analyzed: Optional[int] = Field(None, description="Number of files analyzed")
    chunks_created: Optional[int] = Field(None, description="Number of chunks created")
    documents_stored: Optional[int] = Field(None, description="Number of documents stored in ChromaDB")
