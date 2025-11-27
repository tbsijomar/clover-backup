"""
Configuration settings for Agent Orchestrator
"""
from urllib.parse import quote_plus
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings"""
    
    # Application
    APP_NAME: str = "Project Clover - Agent Orchestrator"
    APP_VERSION: str = "3.0.0"
    DEBUG: bool = False
    API_PREFIX: str = "/api/v1"
    LOG_LEVEL: str = "INFO"
    
    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 7020
    
    # Lark Configuration
    LARK_APP_ID: str
    LARK_APP_SECRET: str
    LARK_DOMAIN: str = "https://open.larksuite.com"
    LARK_WEBHOOK_VERIFICATION_TOKEN: Optional[str] = None
    LARK_WEBHOOK_ENCRYPT_KEY: Optional[str] = None
    
    # Lark Base Configuration (for user profiles)
    LARK_BASE_APP_TOKEN: str  # App token for the Lark Base
    LARK_BASE_TABLE_ID: str  # Table ID for user profiles
    
    # MCP Configuration
    MCP_SERVER_NPX_COMMAND: str = "@larksuiteoapi/mcp-server-lark"
    MCP_CONNECTION_TIMEOUT: int = 30  # seconds
    
    # OAuth Configuration
    LARK_OAUTH_REDIRECT_URI: str = "http://localhost:8020/oauth/callback"
    LARK_OAUTH_SCOPES: str = "contact:user.id:readonly,im:message,im:message.group_at_msg:readonly,im:message.p2p_msg:readonly,im:message:send_as_bot,offline_access"
    
    # LLM Configuration (OpenAI-compatible)
    OPENAI_API_KEY: str
    OPENAI_BASE_URL: str = "https://api.openai.com/v1"
    OPENAI_MODEL: str = "gpt-4o"
    OPENAI_MODEL_MINI: str = "gpt-4o-mini"  # For intent parsing
    OPENAI_TEMPERATURE: float = 0.3
    OPENAI_MAX_TOKENS: int = 4000
    
    # Redis Configuration
    REDIS_HOST: str = "127.0.0.1"
    REDIS_PORT: int = 7030
    REDIS_DB: int = 0
    REDIS_PASSWORD: Optional[str] = None
    REDIS_SESSION_TTL: int = 86400  # 24 hours in seconds

    # Database Configuration
    DATABASE_HOST: str = "192.168.2.70"
    DATABASE_PORT: int = 5432
    DATABASE_NAME: str = "project_clover"
    DATABASE_USER: str = "cloverdb_admin"
    DATABASE_PASSWORD: str = "cL0v3rDB@Adm!n"
    DB_ECHO: bool = False
    DB_POOL_SIZE: int = 5
    DB_MAX_OVERFLOW: int = 10
    
    @property
    def DATABASE_URL(self) -> str:
        """Construct PostgreSQL connection URL"""
        # URL-encode password to handle special characters
        encoded_password = quote_plus(self.DATABASE_PASSWORD)
        
        return f"postgresql://{self.DATABASE_USER}:{encoded_password}@{self.DATABASE_HOST}:{self.DATABASE_PORT}/{self.DATABASE_NAME}"
    
    # External Services
    INGESTION_SERVICE_URL: str = "http://localhost:8040"
    INGESTION_SERVICE_API_KEY: Optional[str] = None  # Deprecated, use BOT_API_SECRET
    BOT_API_SECRET: str = ""  # Shared secret for bot-to-service auth
    
    # Agent Configuration
    AGENT_MAX_ITERATIONS: int = 10
    AGENT_TIMEOUT: int = 300  # seconds
    CONVERSATION_MEMORY_LIMIT: int = 20  # messages per conversation
    
    # RAG Configuration
    RAG_TOP_K: int = 5
    RAG_SCORE_THRESHOLD: float = 0.3  # Lowered to retrieve more documents (jina reranked scores are typically lower)
    
    # Security
    SECRET_KEY: str
    ALLOWED_ORIGINS: str = "*"  # Comma-separated list
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )
    
    @property
    def allowed_origins_list(self) -> list[str]:
        """Parse ALLOWED_ORIGINS into a list"""
        if self.ALLOWED_ORIGINS == "*":
            return ["*"]
        return [origin.strip() for origin in self.ALLOWED_ORIGINS.split(",")]


# Global settings instance
settings = Settings()

