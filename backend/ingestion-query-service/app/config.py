"""
Configuration settings for Ingestion Service
"""
from pydantic_settings import BaseSettings, SettingsConfigDict
from urllib.parse import quote_plus
from typing import Optional
import os


class Settings(BaseSettings):
    """Ingestion Service settings"""
    
    # Application
    APP_NAME: str = "Project Clover - Ingestion Service"
    APP_VERSION: str = "3.0.0"
    ENV: str = "development"
    DEBUG: bool = True
    API_PREFIX: str = "/api/v1"
    
    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 7040  # Internal port (nginx proxies 8040 -> 7040)
    
    # OpenAI Configuration
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    OPENAI_MODEL_METADATA: str = "gpt-4o-mini"  # For metadata extraction
    OPENAI_MODEL_EMBEDDING: str = "text-embedding-3-large"  # For embeddings
    OPENAI_TEMPERATURE: float = 0.0  # Deterministic for metadata
    
    # Redis Configuration
    REDIS_HOST: str = os.getenv("REDIS_HOST", "192.168.2.70")
    REDIS_PORT: int = int(os.getenv("REDIS_PORT", 7030))
    REDIS_PASSWORD: Optional[str] = os.getenv("REDIS_PASSWORD", None)
    
    # ChromaDB Configuration
    CHROMADB_HOST: str = "192.168.2.70"
    CHROMADB_PORT: int = 7000
    CHROMADB_SSL: bool = False
    CHROMADB_API_KEY: Optional[str] = None
    
    @property
    def CHROMADB_URL(self) -> str:
        protocol = "https" if self.CHROMADB_SSL else "http"
        return f"{protocol}://{self.CHROMADB_HOST}:{self.CHROMADB_PORT}"
    
    # ChromaDB Collections
    CHROMADB_COLLECTION_MAIN: str = "clover_docs"
    CHROMADB_COLLECTION_PNX: str = "direc_docs_pnx_v1"
    CHROMADB_COLLECTION_SAP: str = "direc_docs_sap_v1"
    
    # Jina AI Reranker Configuration
    JINA_API_KEY: str = os.getenv("JINA_API_KEY", None)
    
    # Chunking Configuration
    CHUNK_SIZE: int = 500  # tokens
    CHUNK_OVERLAP: int = 50  # tokens
    CHUNK_SEPARATORS: list[str] = ["\n\n", "\n", ". ", " ", ""]
    
    # Parsing Configuration
    USE_DOCLING: bool = True  # Use Docling as primary parser
    DOCLING_CHUNKING: bool = False  # Use Docling's built-in chunking
    CODE_AWARE_CHUNKING: bool = True  # Enable code-aware chunking
    
    # Huggingface Token
    HF_TOKEN: Optional[str] = os.getenv("HF_TOKEN")
    HF_HUB_DISABLE_SYMLINKS: Optional[str] = os.getenv("HF_HUB_DISABLE_SYMLINKS", "1")
    
    # File Upload Configuration
    MAX_FILE_SIZE: int = 50 * 1024 * 1024  # 50MB
    ALLOWED_EXTENSIONS: set[str] = {".pdf", ".docx", ".pptx", ".md"}
    UPLOAD_DIR: str = os.getenv("UPLOAD_DIR", "/tmp/clover_uploads")
    
    # Celery Configuration
    CELERY_BROKER_URL: str = os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0")
    CELERY_RESULT_BACKEND: str = os.getenv("CELERY_RESULT_BACKEND", "redis://localhost:6379/0")
    CELERY_TASK_SERIALIZER: str = "json"
    CELERY_RESULT_SERIALIZER: str = "json"
    CELERY_ACCEPT_CONTENT: list[str] = ["json"]
    CELERY_TIMEZONE: str = "UTC"
    CELERY_ENABLE_UTC: bool = True
    
    # Admin API Configuration (for authentication)
    ADMIN_API_URL: str = os.getenv("ADMIN_API_URL", "http://localhost:8010")
    ADMIN_API_TIMEOUT: int = 5
    
    # Database Configuration (PostgreSQL)
    DATABASE_HOST: str = os.getenv("DATABASE_HOST", "localhost")
    DATABASE_PORT: int = int(os.getenv("DATABASE_PORT", 5432))
    DATABASE_NAME: str = os.getenv("DATABASE_NAME", "project_clover")
    DATABASE_USER: str = os.getenv("DATABASE_USER", "cloverdb_admin")
    DATABASE_PASSWORD: str = os.getenv("DATABASE_PASSWORD", "")
    
    @property
    def DATABASE_URL(self) -> str:
        """Construct PostgreSQL connection URL"""
        # URL-encode password to handle special characters
        encoded_password = quote_plus(self.DATABASE_PASSWORD)
        
        return f"postgresql://{self.DATABASE_USER}:{encoded_password}@{self.DATABASE_HOST}:{self.DATABASE_PORT}/{self.DATABASE_NAME}"
    
    # Database Pool Configuration
    DB_POOL_SIZE: int = 5
    DB_MAX_OVERFLOW: int = 10
    DB_POOL_TIMEOUT: int = 30
    DB_POOL_RECYCLE: int = 3600
    
    # JWT Authentication (shared with admin-api)
    JWT_SECRET_KEY: str = os.getenv("JWT_SECRET_KEY")
    JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
    
    # Bot API Authentication (for agent-orchestrator)
    BOT_API_SECRET: str = os.getenv("BOT_API_SECRET", "")  # Shared secret for bot queries
    
    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"
    
    # Processing Configuration
    BATCH_SIZE: int = 100  # Documents per batch for ChromaDB
    MAX_RETRIES: int = 3
    RETRY_DELAY: int = 2  # seconds
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True
    )


# Create global settings instance
settings = Settings()
