"""
SQLAlchemy models matching existing database schema from clover_schema.sql
"""
from sqlalchemy import (
    Column, String, Integer, BigInteger, Text, DateTime, Boolean, 
    ForeignKey, JSON, DECIMAL, Index, CheckConstraint, Enum as SQLEnum
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime
import enum
from uuid import uuid4

from app.database import Base

class UserRole(str, enum.Enum):
    """User role enum"""
    ADMIN = "admin"
    FC = "fc"
    DEVELOPER = "developer"


class UserStatus(str, enum.Enum):
    """User status enum"""
    ACTIVE = "active"
    INACTIVE = "inactive"
    PENDING = "pending"


class User(Base):
    """Users table - stores both admin and Lark-authenticated users"""
    __tablename__ = "users"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid4()))
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=True)  # Null for Lark-only users
    full_name = Column(String(255), nullable=True)
    role = Column(
        SQLEnum(UserRole, values_callable=lambda x: [e.value for e in x]), 
        nullable=False, 
        default=UserRole.FC, 
        index=True
    )
    status = Column(
        SQLEnum(UserStatus, values_callable=lambda x: [e.value for e in x]), 
        nullable=False, 
        default=UserStatus.ACTIVE
    )
    
    # Lark-specific fields
    lark_user_id = Column(String(255), unique=True, nullable=True, index=True)
    lark_department = Column(String(255), nullable=True)
    lark_job_title = Column(String(255), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False)
    last_login = Column(DateTime, nullable=True)
    
    # Password reset
    reset_token = Column(String(255), nullable=True)
    reset_token_expires = Column(DateTime, nullable=True)
    
    # Relationships
    conversations = relationship("Conversation", back_populates="user")
    test_runs = relationship("TestRun", back_populates="user")
    audit_logs = relationship("AuditLog", back_populates="user")


class Conversation(Base):
    """Conversations table - stores chat conversations"""
    __tablename__ = "conversations"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid4()))
    user_id = Column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    lark_chat_id = Column(String(255), nullable=True, index=True)
    summary = Column(Text, nullable=True)
    tags = Column(JSON, nullable=True)
    created_at = Column(DateTime, server_default=func.now(), nullable=False, index=True)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    user = relationship("User", back_populates="conversations")
    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan")
    test_runs = relationship("TestRun", back_populates="conversation")
    
    # Full-text search index
    __table_args__ = (
        Index('idx_conversations_summary_fts', 'summary', postgresql_using='gin', postgresql_ops={'summary': 'gin_trgm_ops'}),
        Index('idx_conversations_tags', 'tags', postgresql_using='gin'),
    )


class Message(Base):
    """Messages table - individual messages within conversations"""
    __tablename__ = "messages"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid4()))
    conversation_id = Column(BigInteger, ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False, index=True)
    role = Column(String(50), nullable=False, index=True)  # user, assistant, system
    content = Column(Text, nullable=False)
    meta_data = Column(JSON, nullable=True)
    tool_calls = Column(JSON, nullable=True) # Tool calls made by the AGENT
    sources = Column(JSON, nullable=True) 
    context_data = Column(JSON, nullable=False)
    created_at = Column(DateTime, server_default=func.now(), nullable=False, index=True)
    
    # Relationships
    conversation = relationship("Conversation", back_populates="messages")
    
    # Full-text search index
    __table_args__ = (
        Index('idx_messages_content_fts', 'content', postgresql_using='gin', postgresql_ops={'content': 'gin_trgm_ops'}),
    )


class TestRun(Base):
    """Test runs table - Playwright test execution records"""
    __tablename__ = "test_runs"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid4()))
    user_id = Column(BigInteger, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    conversation_id = Column(BigInteger, ForeignKey("conversations.id", ondelete="SET NULL"), nullable=True, index=True)
    test_name = Column(String(255), nullable=False)
    test_script = Column(Text, nullable=False)
    status = Column(String(50), nullable=False, index=True)  # pending, running, passed, failed, error
    result = Column(JSON, nullable=True)
    logs = Column(Text, nullable=True)
    artifacts = Column(JSON, nullable=True)  # URLs to screenshots, videos
    execution_time_ms = Column(Integer, nullable=True)
    created_at = Column(DateTime, server_default=func.now(), nullable=False, index=True)
    completed_at = Column(DateTime, nullable=True)
    
    # Relationships
    user = relationship("User", back_populates="test_runs")
    conversation = relationship("Conversation", back_populates="test_runs")


class DocumentIngestJob(Base):
    """Document ingestion jobs table"""
    __tablename__ = "doc_ingest_jobs"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid4()))
    filename = Column(String(255), nullable=False)
    file_size_bytes = Column(BigInteger, nullable=True)
    file_format = Column(String(50), nullable=False)  # pdf, docx, pptx
    status = Column(String(50), nullable=False, index=True)  # pending, processing, completed, failed
    
    # Processing metadata
    chunks_created = Column(Integer, nullable=True)
    embeddings_created = Column(Integer, nullable=True)
    chromadb_collection = Column(String(255), nullable=True)
    
    # OCR metadata
    ocr_enabled = Column(Boolean, default=False)
    ocr_confidence = Column(DECIMAL(5, 2), nullable=True)
    
    # Metadata tagging
    system = Column(String(100), nullable=True)  # PeopleNaveeX, SAP, Custom
    module = Column(String(100), nullable=True)  # GL, AP, AR, Payroll, etc.
    version = Column(String(50), nullable=True)
    tags = Column(JSON, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, server_default=func.now(), nullable=False, index=True)
    completed_at = Column(DateTime, nullable=True)
    
    # Error tracking
    error_message = Column(Text, nullable=True)


class APIKey(Base):
    """API keys table - for external service authentication"""
    __tablename__ = "api_keys"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid4()))
    service = Column(String(100), nullable=False)  # openai, lark, github, modal
    environment = Column(String(50), nullable=False, index=True)  # dev, staging, prod
    key_name = Column(String(255), nullable=False)
    key_value = Column(Text, nullable=False)  # Encrypted in practice
    status = Column(String(50), nullable=False, default="active", index=True)  # active, deprecated, revoked
    
    # Timestamps
    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    rotated_at = Column(DateTime, nullable=True)
    expires_at = Column(DateTime, nullable=True)
    
    # Audit
    created_by = Column(BigInteger, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    
    __table_args__ = (
        Index('idx_api_keys_service_env', 'service', 'environment'),
    )


class AuditLog(Base):
    """Audit logs table - tracks all admin actions"""
    __tablename__ = "audit_logs"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid4()))
    user_id = Column(BigInteger, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    action = Column(String(100), nullable=False, index=True)  # login, logout, create_user, update_key, etc.
    resource_type = Column(String(100), nullable=True, index=True)  # user, api_key, document, etc.
    resource_id = Column(String(255), nullable=True)
    details = Column(JSON, nullable=True)
    ip_address = Column(String(45), nullable=True)  # IPv6 support
    user_agent = Column(Text, nullable=True)
    created_at = Column(DateTime, server_default=func.now(), nullable=False, index=True)
    
    # Relationships
    user = relationship("User", back_populates="audit_logs")


# Views for optimized queries (read-only)
class ActiveConversation(Base):
    """View: active_conversations - recent conversations with message counts"""
    __tablename__ = "active_conversations"
    __table_args__ = {'info': {'is_view': True}}
    
    conversation_id = Column(BigInteger, primary_key=True)
    user_id = Column(BigInteger)
    summary = Column(Text)
    message_count = Column(BigInteger)
    last_message_at = Column(DateTime)
    created_at = Column(DateTime)


class RecentTestRun(Base):
    """View: recent_test_runs - latest test runs with user info"""
    __tablename__ = "recent_test_runs"
    __table_args__ = {'info': {'is_view': True}}
    
    test_run_id = Column(BigInteger, primary_key=True)
    user_email = Column(String(255))
    test_name = Column(String(255))
    status = Column(String(50))
    execution_time_ms = Column(Integer)
    created_at = Column(DateTime)


class DocumentIngestionStatus(Base):
    """View: doc_ingestion_status - ingestion job summaries"""
    __tablename__ = "doc_ingestion_status"
    __table_args__ = {'info': {'is_view': True}}
    
    job_id = Column(BigInteger, primary_key=True)
    filename = Column(String(255))
    status = Column(String(50))
    chunks_created = Column(Integer)
    duration_seconds = Column(Integer)
    created_at = Column(DateTime)
