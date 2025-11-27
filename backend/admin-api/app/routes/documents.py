"""
Document management routes for admin-api
Handles listing, viewing, and deleting documents with admin ownership
"""
from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from sqlalchemy import and_
from typing import List
import os
import shutil
import httpx
import asyncio
from pathlib import Path

from app.database import get_db
from app.models import User, Document, DocumentStatus, UserRole
from app.schemas import (
    DocumentResponse,
    DocumentListResponse,
    DocumentDeleteResponse,
    MessageResponse
)
from app.dependencies import get_current_user
from app.config import settings

router = APIRouter(prefix="/documents", tags=["documents"])


def create_audit_log(db: Session, user_id: str, action: str, resource_type: str, resource_id: str, details: dict, request: Request):
    """Helper to create audit log entries"""
    from app.models import AuditLog
    audit_log = AuditLog(
        user_id=user_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        details=details,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent")
    )
    db.add(audit_log)
    db.commit()


@router.get("", response_model=DocumentListResponse)
async def list_documents(
    page: int = 1,
    page_size: int = 20,
    status_filter: str = None,
    collection_filter: str = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    List documents uploaded by the current admin user

    Supports filtering by status, collection, and pagination.
    Only shows documents uploaded by the logged-in admin.
    """
    # Check if current user is admin
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admin users can view documents"
        )

    # Build query - filter by admin_uid
    query = db.query(Document).filter(
        and_(
            Document.admin_uid == current_user.id,
            Document.status != DocumentStatus.DELETED
        )
    )

    # Apply status filter
    if status_filter:
        try:
            status_enum = DocumentStatus(status_filter)
            query = query.filter(Document.status == status_enum)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid status: {status_filter}"
            )

    # Apply collection filter
    if collection_filter:
        query = query.filter(Document.chromadb_collection == collection_filter)

    # Get total count
    total = query.count()

    # Apply pagination
    documents = query.order_by(Document.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()

    return DocumentListResponse(
        documents=documents,
        total=total,
        page=page,
        page_size=page_size
    )


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get document details

    Only the admin who uploaded the document can view it.
    """
    # Check if current user is admin
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admin users can view document details"
        )

    # Find document
    document = db.query(Document).filter(
        and_(
            Document.id == document_id,
            Document.admin_uid == current_user.id,
            Document.status != DocumentStatus.DELETED
        )
    ).first()

    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )

    return document


@router.get("/{document_id}/view")
async def view_document(
    document_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Serve the document file for viewing/download

    Only the admin who uploaded the document can view it.
    Uses FileResponse to serve from /home/clover_docs/{admin_uid}/documents/
    """
    # Check if current user is admin
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admin users can view documents"
        )

    # Find document
    document = db.query(Document).filter(
        and_(
            Document.id == document_id,
            Document.admin_uid == current_user.id,
            Document.status != DocumentStatus.DELETED
        )
    ).first()

    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )

    # Check if file exists
    file_path = Path(document.file_path)
    if not file_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document file not found on filesystem"
        )

    # Return file for viewing/download
    return FileResponse(
        path=str(file_path),
        filename=document.original_filename,
        media_type=document.mime_type or "application/octet-stream"
    )


@router.delete("/{document_id}", response_model=DocumentDeleteResponse)
async def delete_document(
    document_id: str,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Delete a document with cascade deletion

    Deletes document from:
    1. PostgreSQL database
    2. ChromaDB (using filename tag)
    3. Filesystem (document file and associated images)

    Only the admin who uploaded the document can delete it.
    """
    # Check if current user is admin
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admin users can delete documents"
        )

    # Find document
    document = db.query(Document).filter(
        and_(
            Document.id == document_id,
            Document.admin_uid == current_user.id,
            Document.status != DocumentStatus.DELETED
        )
    ).first()

    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )

    deleted_from_postgres = False
    deleted_from_chromadb = False
    deleted_from_filesystem = False

    # 1. Delete from ChromaDB (using filename tag)
    if document.chromadb_collection and document.filename:
        try:
            # Call ingestion service to delete from ChromaDB
            ingestion_service_url = getattr(settings, 'INGESTION_SERVICE_URL', 'http://localhost:8001')
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.delete(
                    f"{ingestion_service_url}/api/v1/documents/chromadb",
                    params={
                        "collection_name": document.chromadb_collection,
                        "filename": document.filename
                    }
                )
                if response.status_code == 200:
                    deleted_from_chromadb = True
                else:
                    print(f"Failed to delete from ChromaDB: {response.text}")
        except Exception as e:
            print(f"Error deleting from ChromaDB: {e}")

    # 2. Delete from filesystem
    try:
        # Delete document file
        file_path = Path(document.file_path)
        if file_path.exists():
            file_path.unlink()

        # Delete associated images
        if document.image_paths:
            for image_path in document.image_paths:
                image_file = Path(image_path)
                if image_file.exists():
                    image_file.unlink()

        deleted_from_filesystem = True
    except Exception as e:
        print(f"Error deleting from filesystem: {e}")

    # 3. Mark as deleted in PostgreSQL (soft delete)
    try:
        from datetime import datetime
        document.status = DocumentStatus.DELETED
        document.deleted_at = datetime.utcnow()
        db.commit()
        deleted_from_postgres = True
    except Exception as e:
        db.rollback()
        print(f"Error marking as deleted in PostgreSQL: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete document from database"
        )

    # Create audit log
    create_audit_log(
        db=db,
        user_id=current_user.id,
        action="delete_document",
        resource_type="document",
        resource_id=str(document.id),
        details={
            "filename": document.filename,
            "deleted_from_postgres": deleted_from_postgres,
            "deleted_from_chromadb": deleted_from_chromadb,
            "deleted_from_filesystem": deleted_from_filesystem
        },
        request=request
    )

    return DocumentDeleteResponse(
        document_id=str(document.id),
        filename=document.filename,
        deleted_from_postgres=deleted_from_postgres,
        deleted_from_chromadb=deleted_from_chromadb,
        deleted_from_filesystem=deleted_from_filesystem,
        message="Document deleted successfully" if all([deleted_from_postgres, deleted_from_chromadb, deleted_from_filesystem])
        else "Document deleted with warnings (check individual flags)"
    )


@router.get("/{document_id}/images")
async def list_document_images(
    document_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    List all extracted images for a document

    Only the admin who uploaded the document can view images.
    """
    # Check if current user is admin
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admin users can view document images"
        )

    # Find document
    document = db.query(Document).filter(
        and_(
            Document.id == document_id,
            Document.admin_uid == current_user.id,
            Document.status != DocumentStatus.DELETED
        )
    ).first()

    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )

    # Return image paths
    return {
        "document_id": str(document.id),
        "filename": document.filename,
        "images_extracted": document.images_extracted,
        "image_paths": document.image_paths or []
    }


@router.get("/{document_id}/images/{image_index}")
async def view_document_image(
    document_id: str,
    image_index: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Serve a specific extracted image for viewing

    Only the admin who uploaded the document can view images.
    """
    # Check if current user is admin
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admin users can view document images"
        )

    # Find document
    document = db.query(Document).filter(
        and_(
            Document.id == document_id,
            Document.admin_uid == current_user.id,
            Document.status != DocumentStatus.DELETED
        )
    ).first()

    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )

    # Check if image exists
    if not document.image_paths or image_index >= len(document.image_paths):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Image not found"
        )

    image_path = Path(document.image_paths[image_index])
    if not image_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Image file not found on filesystem"
        )

    # Determine MIME type from extension
    mime_types = {
        '.png': 'image/png',
        '.jpg': 'image/jpeg',
        '.jpeg': 'image/jpeg',
        '.gif': 'image/gif',
        '.webp': 'image/webp'
    }
    mime_type = mime_types.get(image_path.suffix.lower(), 'image/png')

    # Return image file
    return FileResponse(
        path=str(image_path),
        media_type=mime_type
    )
