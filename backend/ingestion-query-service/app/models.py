"""
SQLAlchemy models for Ingestion Service
"""
from sqlalchemy import Column, String, Integer, Text, TIMESTAMP, ForeignKey, UUID
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.sql import func
import uuid

from .database import Base


class DocIngestJob(Base):
    """
    Document Ingestion Job Model
    Maps to doc_ingest_jobs table in PostgreSQL
    """
    __tablename__ = "doc_ingest_jobs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    filename = Column(String(255), nullable=False)
    file_size_bytes = Column(Integer, nullable=True)
    format = Column(String(50), nullable=True)  # 'pdf', 'docx', 'pptx', 'md', 'github_repository'
    _metadata = Column(JSONB, nullable=True)  # {system, module, version, tags}
    status = Column(String(20), default="pending", nullable=False)
    chunks_total = Column(Integer, nullable=True)
    chunks_processed = Column(Integer, nullable=True)
    chromadb_collection = Column(String(100), nullable=True)
    lark_base_record_id = Column(String(100), nullable=True)
    error_message = Column(Text, nullable=True)
    created_by = Column(UUID(as_uuid=True), nullable=True)  # No FK constraint - users table managed by admin-api
    admin_uid = Column(UUID(as_uuid=True), nullable=True)  # Admin user who uploaded the document
    file_path = Column(Text, nullable=True)  # Full path to document file
    image_paths = Column(JSONB, nullable=True)  # Array of paths to extracted images
    created_at = Column(TIMESTAMP, server_default=func.now(), nullable=False)
    started_at = Column(TIMESTAMP, nullable=True)
    finished_at = Column(TIMESTAMP, nullable=True)

    def to_dict(self):
        """Convert model to dictionary"""
        return {
            "id": str(self.id),
            "filename": self.filename,
            "file_size_bytes": self.file_size_bytes,
            "format": self.format,
            "metadata": self._metadata,
            "status": self.status,
            "chunks_total": self.chunks_total,
            "chunks_processed": self.chunks_processed,
            "chromadb_collection": self.chromadb_collection,
            "lark_base_record_id": self.lark_base_record_id,
            "error_message": self.error_message,
            "created_by": str(self.created_by) if self.created_by else None,
            "admin_uid": str(self.admin_uid) if self.admin_uid else None,
            "file_path": self.file_path,
            "image_paths": self.image_paths,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "finished_at": self.finished_at.isoformat() if self.finished_at else None,
        }
