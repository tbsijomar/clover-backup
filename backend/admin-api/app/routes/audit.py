"""
Audit logs API routes
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query, Response
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_
from typing import Optional
from datetime import datetime, timedelta
import csv
import io
import logging

from app.database import get_db
from app.models import User, AuditLog
from app.schemas import AuditLogResponse, AuditLogListResponse
from app.dependencies import get_current_admin_user

# Get logger instance
logger = logging.getLogger(__name__)

router = APIRouter(prefix="/audit-logs", tags=["Audit Logs"])

@router.get("", response_model=AuditLogListResponse)
async def get_audit_logs(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    action: Optional[str] = None,
    resource_type: Optional[str] = None,
    user_id: Optional[int] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    current_admin: User = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
):
    """
    Get audit logs with filtering and pagination.
    
    Requires admin role.
    """
    query = db.query(AuditLog)
    
    # Apply filters
    if action:
        query = query.filter(AuditLog.action == action)
    
    if resource_type:
        query = query.filter(AuditLog.resource_type == resource_type)
    
    if user_id:
        query = query.filter(AuditLog.user_id == user_id)
    
    if start_date:
        query = query.filter(AuditLog.created_at >= start_date)
    
    if end_date:
        query = query.filter(AuditLog.created_at <= end_date)
    
    # Get total count
    total = query.count()
    
    # Apply pagination
    offset = (page - 1) * page_size
    logs = query.order_by(AuditLog.created_at.desc()).offset(offset).limit(page_size).all()
    
    return AuditLogListResponse(
        logs=[AuditLogResponse.from_orm(log) for log in logs],
        total=total,
        page=page,
        page_size=page_size
    )


@router.get("/export")
async def export_audit_logs(
    action: Optional[str] = None,
    resource_type: Optional[str] = None,
    user_id: Optional[int] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    current_admin: User = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
):
    """
    Export audit logs as CSV file.
    
    Requires admin role.
    """
    query = db.query(AuditLog)
    
    # Apply filters (same as get_audit_logs)
    if action:
        query = query.filter(AuditLog.action == action)
    
    if resource_type:
        query = query.filter(AuditLog.resource_type == resource_type)
    
    if user_id:
        query = query.filter(AuditLog.user_id == user_id)
    
    if start_date:
        query = query.filter(AuditLog.created_at >= start_date)
    
    if end_date:
        query = query.filter(AuditLog.created_at <= end_date)
    
    # Get all logs (no pagination)
    logs = query.order_by(AuditLog.created_at.desc()).all()
    
    # Create CSV in memory
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Write header
    writer.writerow([
        "ID", "User ID", "Action", "Resource Type", "Resource ID",
        "IP Address", "Created At", "Details"
    ])
    
    # Write data
    for log in logs:
        writer.writerow([
            log.id,
            log.user_id,
            log.action,
            log.resource_type,
            log.resource_id,
            log.ip_address,
            log.created_at.isoformat(),
            str(log.details) if log.details else ""
        ])
    
    # Prepare response
    output.seek(0)
    filename = f"audit_logs_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.csv"
    
    return Response(
        content=output.getvalue(),
        media_type="text/csv",
        headers={
            "Content-Disposition": f"attachment; filename={filename}"
        }
    )


@router.get("/actions")
async def get_available_actions(
    current_admin: User = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
):
    """
    Get list of all unique actions in audit logs.
    
    Useful for filtering dropdown.
    Requires admin role.
    """
    actions = db.query(AuditLog.action).distinct().all()
    return {
        "actions": [action[0] for action in actions if action[0]]
    }


@router.get("/resource-types")
async def get_resource_types(
    current_admin: User = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
):
    """
    Get list of all unique resource types in audit logs.
    
    Useful for filtering dropdown.
    Requires admin role.
    """
    resource_types = db.query(AuditLog.resource_type).distinct().all()
    return {
        "resource_types": [rt[0] for rt in resource_types if rt[0]]
    }
