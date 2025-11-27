"""
Configuration settings for Admin API
"""
from pydantic_settings import BaseSettings, SettingsConfigDict
from urllib.parse import quote_plus
from typing import Optional
import os
import json


class Settings(BaseSettings):
    """Application settings with environment variable support"""
    
    # Application
    APP_NAME: str = "Project Clover - Admin API"
    APP_AUTHOR: str = "Jomar Talambayan | R&D Department"
    APP_VERSION: str = "3.0.0"
    ENV: str = "development"
    DEBUG: bool = True
    API_PREFIX: str = "/api/v1"
    
    # Database Configuration (Pre-configured PostgreSQL instance)
    DATABASE_HOST: str = "192.168.2.70"
    DATABASE_PORT: int = 5432
    DATABASE_NAME: str = "project_clover"
    DATABASE_USER: str = "cloverdb_admin"
    DATABASE_PASSWORD: str = "cL0v3rDB@Adm!n"
    
    @property
    def DATABASE_URL(self) -> str:
        """Construct PostgreSQL connection URL"""
        # URL-encode password to handle special characters
        encoded_password = quote_plus(self.DATABASE_PASSWORD)
        
        return f"postgresql://{self.DATABASE_USER}:{encoded_password}@{self.DATABASE_HOST}:{self.DATABASE_PORT}/{self.DATABASE_NAME}"
    
    # Redis Configuration
    REDIS_HOST: str = os.getenv("REDIS_HOST", "192.168.2.70")
    REDIS_PORT: int = int(os.getenv("REDIS_PORT", 7030))
    REDIS_PASSWORD: Optional[str] = os.getenv("REDIS_PASSWORD", None)
    
    # Database Pool Settings
    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20
    DB_POOL_TIMEOUT: int = 30
    DB_POOL_RECYCLE: int = 3600
    
    # JWT Authentication
    JWT_SECRET_KEY: str = "your-secret-key-change-in-production"  # Change in production!
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 60  # 1 hour
    JWT_REFRESH_TOKEN_EXPIRE_DAYS: int = 7  # 7 days
    
    # Password Reset
    PASSWORD_RESET_TOKEN_EXPIRE_MINUTES: int = 30

    # Email Configuration (SMTP)
    MAIL_USERNAME: Optional[str] = os.getenv("MAIL_USERNAME", None)
    MAIL_PASSWORD: Optional[str] = os.getenv("MAIL_PASSWORD", None)
    MAIL_FROM: Optional[str] = os.getenv("MAIL_FROM", "noreply@clover.local")
    MAIL_FROM_NAME: str = "Project Clover Admin"
    MAIL_PORT: int = int(os.getenv("MAIL_PORT", "587"))
    MAIL_SERVER: Optional[str] = os.getenv("MAIL_SERVER", None)
    MAIL_STARTTLS: bool = os.getenv("MAIL_STARTTLS", "true").lower() == "true"
    MAIL_SSL_TLS: bool = os.getenv("MAIL_SSL_TLS", "false").lower() == "true"
    MAIL_USE_CREDENTIALS: bool = os.getenv("MAIL_USE_CREDENTIALS", "true").lower() == "true"
    MAIL_VALIDATE_CERTS: bool = os.getenv("MAIL_VALIDATE_CERTS", "true").lower() == "true"

    # Invitation Settings
    INVITATION_TOKEN_EXPIRE_HOURS: int = 12
    FRONTEND_URL: str = os.getenv("FRONTEND_URL", "http://localhost:5173")

    # CORS Settings
    CORS_ORIGINS: list[str] | str = [
        "http://192.168.2.70",
        "http://localhost:5173",  # Frontend dev server
        "http://localhost:3000",
        "http://127.0.0.1:5173",  # IPv4 explicit
        "http://127.0.0.1:3000",  # IPv4 explicit
        "http://[::1]:5173",      # IPv6 explicit
        "http://[::1]:3000",      # IPv6 explicit
    ]
    
    @property
    def cors_origins_list(self) -> list[str]:
        """Parse CORS_ORIGINS to list if it's a JSON string"""
        if isinstance(self.CORS_ORIGINS, str):
            try:
                return json.loads(self.CORS_ORIGINS)
            except json.JSONDecodeError:
                # Fall back to comma-separated
                return [origin.strip() for 
                        
                        origin in self.CORS_ORIGINS.split(',') if origin.strip()]
        return self.CORS_ORIGINS
    
    # External Services for Health Checks
    AGENT_ORCHESTRATOR_URL: str = "http://localhost:8020"
    INGESTION_SERVICE_URL: str = "http://localhost:8040"
    CHROMADB_URL: str = "http://192.168.2.70:7000"
    GITHUB_MCP_URL: Optional[str] = None  # MCP runs via agent orchestrator
    OCR_SERVICE_URL: Optional[str] = None  # Modal.com endpoint
    
    # Health Check Timeouts
    HEALTH_CHECK_TIMEOUT: int = 5  # seconds
    
    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"
    
    # Rate Limiting
    RATE_LIMIT_ENABLED: bool = True
    ADMIN_RATE_LIMIT: str = "300/minute"
    
    # Pagination
    DEFAULT_PAGE_SIZE: int = 20
    MAX_PAGE_SIZE: int = 100
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )


# Instantiate settings
settings = Settings()
