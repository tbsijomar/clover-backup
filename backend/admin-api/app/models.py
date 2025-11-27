"""
SQLAlchemy models matching existing database schema from clover_schema.sql
"""
from sqlalchemy import (
    Column, String, Integer, BigInteger, Text, DateTime, Boolean,
    ForeignKey, JSON, DECIMAL, Index, CheckConstraint, Enum as SQLEnum, ARRAY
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


class SolutionType(str, enum.Enum):
    """Solution type enum"""
    SAP_B1 = "SAP B1"
    PN_LOTUS = "PN Lotus"
    PN_V12 = "PN V12"
    PN_V10 = "PN V10"


class InvitationStatus(str, enum.Enum):
    """Invitation status enum"""
    PENDING = "pending"
    ACCEPTED = "accepted"
    EXPIRED = "expired"
    CANCELLED = "cancelled"


class DocumentStatus(str, enum.Enum):
    """Document status enum"""
    UPLOADING = "uploading"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    DELETED = "deleted"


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
    
    # Password reset and invitation
    reset_token = Column(String(255), nullable=True)
    reset_token_expires = Column(DateTime, nullable=True)
    requires_password_change = Column(Boolean, default=False, nullable=False)

    # User invitation tracking
    invited_by = Column(String, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    solution_type = Column(
        SQLEnum(SolutionType, values_callable=lambda x: [e.value for e in x]),
        nullable=True
    )

    # Relationships
    conversations = relationship("Conversation", back_populates="user")
    test_runs = relationship("TestRun", back_populates="user")
    audit_logs = relationship("AuditLog", back_populates="user")
    documents = relationship("Document", back_populates="admin_user", foreign_keys="Document.admin_uid")
    sent_invitations = relationship("UserInvitation", back_populates="inviter", foreign_keys="UserInvitation.inviter_id")
    inviter = relationship("User", remote_side="User.id", foreign_keys=[invited_by])


class Conversation(Base):
    """Conversations table - stores chat conversations"""
    __tablename__ = "conversations"

    id = Column(String, primary_key=True, default=lambda: str(uuid4()))
    user_session_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    lark_chat_id = Column(String(100), nullable=True, index=True)
    title = Column(String(500), nullable=True)
    summary = Column(Text, nullable=True)
    context_metadata = Column(JSON, nullable=True)
    client_name = Column(String(200), nullable=True)
    message_count = Column(Integer, default=0)
    created_at = Column(DateTime, server_default=func.now(), nullable=False, index=True)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False)
    memory_snapshot = Column(JSON, nullable=True)
    context_tokens_used = Column(Integer, default=0)
    memory_ids_used = Column(JSON, nullable=True)  # Stored as array in DB
    message_pairs_count = Column(Integer, default=0)
    last_summarized_at = Column(DateTime, nullable=True)

    # Relationships
    user = relationship("User", back_populates="conversations", foreign_keys=[user_session_id])
    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan")
    test_runs = relationship("TestRun", back_populates="conversation")

    # Full-text search index
    __table_args__ = (
        Index('idx_conversations_summary_fts', 'summary', postgresql_using='gin', postgresql_ops={'summary': 'gin_trgm_ops'}),
    )


class Message(Base):
    """Messages table - individual messages within conversations"""
    __tablename__ = "messages"

    id = Column(String, primary_key=True, default=lambda: str(uuid4()))
    conversation_id = Column(String, ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False, index=True)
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
    conversation_id = Column(String, ForeignKey("conversations.id", ondelete="SET NULL"), nullable=True, index=True)
    user_id = Column(String, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    test_name = Column(String(255), nullable=True)
    test_script = Column(Text, nullable=True)
    execution_params = Column(JSON, nullable=True)
    status = Column(String(20), nullable=False, default="pending", index=True)  # pending, running, passed, failed, flaky
    duration_ms = Column(Integer, nullable=True)
    result_json = Column(JSON, nullable=True)  # Detailed results, steps, errors
    artifacts_uris = Column(JSON, nullable=True)  # Array of URIs for logs, screenshots, videos
    created_at = Column(DateTime, server_default=func.now(), nullable=False, index=True)
    started_at = Column(DateTime, nullable=True)
    finished_at = Column(DateTime, nullable=True)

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
    created_by = Column(String, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    __table_args__ = (
        Index('idx_api_keys_service_env', 'service', 'environment'),
    )


class AuditLog(Base):
    """Audit logs table - tracks all admin actions"""
    __tablename__ = "audit_logs"

    id = Column(String, primary_key=True, default=lambda: str(uuid4()))
    user_id = Column(String, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    action = Column(String(100), nullable=False, index=True)  # login, logout, create_user, update_key, etc.
    resource_type = Column(String(50), nullable=True, index=True)  # user, api_key, document, etc.
    resource_id = Column(String(255), nullable=True)
    details = Column(JSON, nullable=True)
    ip_address = Column(String(45), nullable=True)  # IPv6 support
    user_agent = Column(Text, nullable=True)
    created_at = Column(DateTime, server_default=func.now(), nullable=False, index=True)

    # Relationships
    user = relationship("User", back_populates="audit_logs")


class UserInvitation(Base):
    """User invitations table - manages user invitations with solution types"""
    __tablename__ = "user_invitations"

    id = Column(String, primary_key=True, default=lambda: str(uuid4()))
    inviter_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    invitee_email = Column(String(255), nullable=False, index=True)
    invitee_name = Column(String(255), nullable=True)
    solution_type = Column(
        SQLEnum(SolutionType, values_callable=lambda x: [e.value for e in x]),
        nullable=False
    )
    role = Column(
        SQLEnum(UserRole, values_callable=lambda x: [e.value for e in x]),
        nullable=False,
        default=UserRole.FC
    )
    status = Column(
        SQLEnum(InvitationStatus, values_callable=lambda x: [e.value for e in x]),
        nullable=False,
        default=InvitationStatus.PENDING,
        index=True
    )
    invitation_token = Column(String(255), nullable=False, unique=True, index=True)
    temp_password_hash = Column(String(255), nullable=True)  # For admin users only
    expires_at = Column(DateTime, nullable=False, index=True)
    accepted_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False)

    # Relationships
    inviter = relationship("User", back_populates="sent_invitations", foreign_keys=[inviter_id])

    __table_args__ = (
        Index('idx_user_invitations_email_status', 'invitee_email', 'status'),
    )


class Document(Base):
    """Documents table - tracks document ownership and file paths"""
    __tablename__ = "documents"

    id = Column(String, primary_key=True, default=lambda: str(uuid4()))
    admin_uid = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    filename = Column(String(500), nullable=False, index=True)
    original_filename = Column(String(500), nullable=False)
    file_path = Column(Text, nullable=False)
    file_size_bytes = Column(BigInteger, nullable=True)
    file_format = Column(String(50), nullable=False)
    mime_type = Column(String(100), nullable=True)

    # Image extraction tracking
    images_extracted = Column(Integer, default=0)
    image_paths = Column(ARRAY(Text), nullable=True)

    # ChromaDB tracking
    chromadb_collection = Column(String(255), nullable=True, index=True)
    chromadb_doc_count = Column(Integer, default=0)

    # Metadata and tags
    tags = Column(ARRAY(Text), nullable=False, server_default='{}')
    _metadata = Column(JSON, nullable=True, server_default='{}')

    # Processing info
    status = Column(
        SQLEnum(DocumentStatus, values_callable=lambda x: [e.value for e in x]),
        nullable=False,
        default=DocumentStatus.UPLOADING,
        index=True
    )
    error_message = Column(Text, nullable=True)

    # Link to ingestion job
    ingest_job_id = Column(String, ForeignKey("doc_ingest_jobs.id", ondelete="SET NULL"), nullable=True, index=True)

    # Timestamps
    created_at = Column(DateTime, server_default=func.now(), nullable=False, index=True)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False)
    completed_at = Column(DateTime, nullable=True)
    deleted_at = Column(DateTime, nullable=True)

    # Relationships
    admin_user = relationship("User", back_populates="documents", foreign_keys=[admin_uid])
    ingest_job = relationship("DocumentIngestJob", foreign_keys=[ingest_job_id])

    __table_args__ = (
        CheckConstraint('file_size_bytes >= 0', name='check_file_size'),
        CheckConstraint('images_extracted >= 0', name='check_images_count'),
    )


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
