"""
Database models for Agent Orchestrator
"""
from datetime import datetime
from typing import Optional
from sqlalchemy import Column, String, DateTime, Integer, Text, JSON, ForeignKey, Index, Float, Boolean, ARRAY
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship, declarative_base
from pgvector.sqlalchemy import Vector
import uuid

Base = declarative_base()


class UserSession(Base):
    """User session management"""
    __tablename__ = "user_sessions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(String(100), nullable=False, index=True)
    user_role = Column(String(50), nullable=False)  # "fc" or "developer"
    lark_access_token = Column(Text, nullable=True)
    lark_refresh_token = Column(Text, nullable=True)
    token_expires_at = Column(DateTime, nullable=True)
    user_metadata = Column(JSON, default={})
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    last_active_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    conversations = relationship("Conversation", back_populates="user_session", cascade="all, delete-orphan")
    user_profile = relationship("UserProfile", back_populates="user_session", uselist=False, cascade="all, delete-orphan")
    
    __table_args__ = (
        Index("idx_user_id_active", "user_id", "last_active_at"),
    )


class UserProfile(Base):
    """User profile information"""
    __tablename__ = "user_profiles"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_session_id = Column(UUID(as_uuid=True), ForeignKey("user_sessions.id"), nullable=False, unique=True)
    user_id = Column(String(100), nullable=False, index=True)  # Lark user ID
    user_name = Column(String(255), nullable=True)  # Lark display name
    
    # Profile fields
    company = Column(String(255), nullable=True)
    role = Column(String(255), nullable=True)
    department = Column(String(255), nullable=True)
    handled_clients = Column(ARRAY(String), default=[], nullable=True)
    additional_info = Column(Text, nullable=True)
    
    # Status
    profile_completed = Column(Boolean, default=False, nullable=False)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    user_session = relationship("UserSession", back_populates="user_profile")
    
    __table_args__ = (
        Index("idx_user_profile_user_id", "user_id"),
        Index("idx_user_profile_completed", "profile_completed"),
    )


class Conversation(Base):
    """Conversation thread"""
    __tablename__ = "conversations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_session_id = Column(UUID(as_uuid=True), ForeignKey("user_sessions.id"), nullable=False)
    lark_chat_id = Column(String(100), nullable=False, index=True)
    title = Column(String(500), nullable=True)
    summary = Column(Text, nullable=True)
    context_metadata = Column(JSON, default={})  # Store issue context, etc.
    client_name = Column(String(200), nullable=True, index=True)  # Client association
    message_count = Column(Integer, default=0, nullable=False)

    # Memory tracking (v2.3.0+)
    memory_snapshot = Column(JSON, nullable=True)  # Snapshot of memories used
    context_tokens_used = Column(Integer, default=0)  # Total tokens for context
    memory_ids_used = Column(ARRAY(UUID(as_uuid=True)), nullable=True)  # Memory IDs accessed
    message_pairs_count = Column(Integer, default=0)  # Track for auto-summarization at 12 pairs
    last_summarized_at = Column(DateTime, nullable=True)  # Last summarization timestamp

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    user_session = relationship("UserSession", back_populates="conversations")
    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan", order_by="Message.created_at")

    __table_args__ = (
        Index("idx_chat_id_updated", "lark_chat_id", "updated_at"),
        Index("idx_user_session_updated", "user_session_id", "updated_at"),
    )


class Message(Base):
    """Individual message in a conversation"""
    __tablename__ = "messages"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    conversation_id = Column(UUID(as_uuid=True), ForeignKey("conversations.id"), nullable=False)
    role = Column(String(20), nullable=False)  # "user", "assistant", "system"
    content = Column(Text, nullable=False)
    lark_message_id = Column(String(100), nullable=True, index=True)

    # RAG and context data
    retrieved_docs = Column(JSON, default=[])  # Citations and sources
    _metadata = Column(JSON, default={})  # Additional context (intent, entities, etc.)

    # Memory tracking (v2.3.0+)
    memories_retrieved = Column(JSON, nullable=True)  # Memories used for this message
    memories_created = Column(JSON, nullable=True)  # New memories created
    context_window_tokens = Column(Integer, nullable=True)  # Tokens in context window

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    conversation = relationship("Conversation", back_populates="messages")

    __table_args__ = (
        Index("idx_conversation_created", "conversation_id", "created_at"),
    )


class AgentExecution(Base):
    """Track agent execution details for debugging and metrics"""
    __tablename__ = "agent_executions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    conversation_id = Column(UUID(as_uuid=True), ForeignKey("conversations.id"), nullable=False)
    message_id = Column(UUID(as_uuid=True), ForeignKey("messages.id"), nullable=True)
    
    # Execution details
    intent = Column(String(100), nullable=True)
    nodes_executed = Column(JSON, default=[])  # List of node names
    execution_time_ms = Column(Integer, nullable=True)
    tokens_used = Column(Integer, nullable=True)
    
    # Status and error tracking
    status = Column(String(50), nullable=False)  # "success", "error", "timeout"
    error_message = Column(Text, nullable=True)
    
    # Timestamps
    started_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    completed_at = Column(DateTime, nullable=True)
    
    __table_args__ = (
        Index("idx_conversation_exec", "conversation_id", "started_at"),
        Index("idx_status_started", "status", "started_at"),
    )


class ClientMapping(Base):
    """Client configuration and knowledge base mapping"""
    __tablename__ = "client_mappings"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    client_name = Column(String(200), nullable=False, unique=True, index=True)
    client_alias = Column(JSON, default=[])  # Alternative names
    description = Column(Text, nullable=True)

    # Metadata tags in knowledge base
    knowledge_base_tags = Column(JSON, default=[])  # Tags used in ChromaDB

    # Configuration
    active = Column(Integer, default=1, nullable=False)  # Boolean as integer

    # Statistics
    conversation_count = Column(Integer, default=0, nullable=False)
    last_interaction_at = Column(DateTime, nullable=True)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    created_by = Column(String(100), nullable=True)  # Admin user who created

    __table_args__ = (
        Index("idx_client_active", "client_name", "active"),
    )


# ============================================================================
# MEMORY MODELS (v2.3.0+)
# ============================================================================

class SemanticMemory(Base):
    """User facts and preferences storage"""
    __tablename__ = "semantic_memory"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(String(255), nullable=False, index=True)
    namespace = Column(String(100), nullable=False, index=True)
    memory_key = Column(String(255), nullable=False)
    memory_value = Column(JSON, nullable=False)
    confidence_score = Column(Float, default=1.0, nullable=False)
    source_conversation_id = Column(UUID(as_uuid=True), ForeignKey("conversations.id"), nullable=True)

    # Access tracking
    access_count = Column(Integer, default=0, nullable=False)
    last_accessed_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    __table_args__ = (
        Index("idx_semantic_user_namespace", "user_id", "namespace"),
        Index("idx_semantic_accessed", "last_accessed_at"),
        Index("idx_semantic_confidence", "confidence_score"),
        {"sqlite_autoincrement": True}  # For compatibility
    )


class EpisodicMemory(Base):
    """Past interactions and solutions storage"""
    __tablename__ = "episodic_memory"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(String(255), nullable=False, index=True)
    episode_type = Column(String(50), nullable=False, index=True)
    episode_summary = Column(Text, nullable=False)
    full_context = Column(JSON, nullable=False)
    success_score = Column(Float, default=0.5, nullable=False)
    embedding = Column(Vector(1536), nullable=True)  # OpenAI embeddings
    conversation_id = Column(UUID(as_uuid=True), ForeignKey("conversations.id"), nullable=True)

    # Metadata for filtering
    client_name = Column(String(255), nullable=True, index=True)
    intent = Column(String(100), nullable=True)
    tags = Column(ARRAY(String), nullable=True)
    execution_time_ms = Column(Integer, nullable=True)
    tokens_used = Column(Integer, nullable=True)

    # Access tracking
    access_count = Column(Integer, default=0, nullable=False)
    last_accessed_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (
        Index("idx_episodic_user", "user_id"),
        Index("idx_episodic_type", "episode_type"),
        Index("idx_episodic_success", "success_score"),
        Index("idx_episodic_created", "created_at"),
        {"sqlite_autoincrement": True}
    )


class MemoryCacheTracking(Base):
    """Track memory cache entries and usage"""
    __tablename__ = "memory_cache_tracking"

    cache_key = Column(String(255), primary_key=True)
    memory_type = Column(String(50), nullable=False)
    memory_ids = Column(ARRAY(UUID(as_uuid=True)), nullable=True)
    user_id = Column(String(255), nullable=True, index=True)
    query_hash = Column(String(64), nullable=True)
    ttl_seconds = Column(Integer, default=3600, nullable=False)
    invalidated = Column(Boolean, default=False, nullable=False)
    _metadata = Column(JSON, nullable=True)  # Underscore prefix to avoid SQLAlchemy reserved keyword

    # Access tracking
    access_count = Column(Integer, default=0, nullable=False)
    last_accessed_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Timestamps
    cached_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (
        Index("idx_cache_user", "user_id"),
        Index("idx_cache_accessed", "last_accessed_at"),
        Index("idx_cache_invalidated", "invalidated"),
        Index("idx_cache_type", "memory_type"),
        {"sqlite_autoincrement": True}
    )
