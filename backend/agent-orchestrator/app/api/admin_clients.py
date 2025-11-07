"""
Admin API endpoints for client management
No Lark authentication required - uses admin-api auth
"""
import logging
import uuid
from typing import List, Optional
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from pydantic import BaseModel

from app.database import get_db
from app.models import ClientMapping, Conversation, AgentExecution

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/admin/clients", tags=["admin-clients"])


# Pydantic schemas
class ClientMappingCreate(BaseModel):
    client_name: str
    client_alias: List[str] = []
    description: Optional[str] = None
    knowledge_base_tags: List[str] = []
    active: bool = True


class ClientMappingUpdate(BaseModel):
    client_alias: Optional[List[str]] = None
    description: Optional[str] = None
    knowledge_base_tags: Optional[List[str]] = None
    active: Optional[bool] = None


class ClientMappingResponse(BaseModel):
    id: str
    client_name: str
    client_alias: List[str]
    description: Optional[str]
    knowledge_base_tags: List[str]
    active: bool
    conversation_count: int
    last_interaction_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime
    created_by: Optional[str]

    class Config:
        from_attributes = True


class ClientStatsResponse(BaseModel):
    client_name: str
    total_conversations: int
    total_executions: int
    last_interaction: Optional[datetime]
    avg_response_time_ms: Optional[float]


# Endpoints

@router.get("/", response_model=List[ClientMappingResponse])
async def list_clients(
    active_only: bool = Query(True, description="Filter to active clients only"),
    db: Session = Depends(get_db)
):
    """
    List all client mappings
    """
    query = db.query(ClientMapping)
    
    if active_only:
        query = query.filter(ClientMapping.active == 1)
    
    clients = query.order_by(ClientMapping.client_name).all()
    return clients


@router.get("/{client_id}", response_model=ClientMappingResponse)
async def get_client(
    client_id: str,
    db: Session = Depends(get_db)
):
    """
    Get client by ID
    """
    client = db.query(ClientMapping).filter(ClientMapping.id == client_id).first()
    
    if not client:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Client {client_id} not found"
        )
    
    return client


@router.post("/", response_model=ClientMappingResponse, status_code=status.HTTP_201_CREATED)
async def create_client(
    client_data: ClientMappingCreate,
    db: Session = Depends(get_db)
):
    """
    Create new client mapping
    """
    # Check if client already exists
    existing = db.query(ClientMapping).filter(
        ClientMapping.client_name == client_data.client_name
    ).first()
    
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Client '{client_data.client_name}' already exists"
        )
    
    # Create new client
    client = ClientMapping(
        client_name=client_data.client_name,
        client_alias=client_data.client_alias,
        description=client_data.description,
        knowledge_base_tags=client_data.knowledge_base_tags,
        active=1 if client_data.active else 0,
        conversation_count=0,
        created_by="admin"  # TODO: Get from auth context
    )
    
    db.add(client)
    db.commit()
    db.refresh(client)
    
    logger.info(f"Created client mapping: {client.client_name} ({client.id})")
    return client


@router.put("/{client_id}", response_model=ClientMappingResponse)
async def update_client(
    client_id: str,
    client_data: ClientMappingUpdate,
    db: Session = Depends(get_db)
):
    """
    Update client mapping
    """
    client = db.query(ClientMapping).filter(ClientMapping.id == client_id).first()
    
    if not client:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Client {client_id} not found"
        )
    
    # Update fields
    if client_data.client_alias is not None:
        client.client_alias = client_data.client_alias
    if client_data.description is not None:
        client.description = client_data.description
    if client_data.knowledge_base_tags is not None:
        client.knowledge_base_tags = client_data.knowledge_base_tags
    if client_data.active is not None:
        client.active = 1 if client_data.active else 0
    
    db.commit()
    db.refresh(client)
    
    logger.info(f"Updated client mapping: {client.client_name} ({client.id})")
    return client


@router.delete("/{client_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_client(
    client_id: str,
    db: Session = Depends(get_db)
):
    """
    Delete client mapping (soft delete by marking inactive)
    """
    client = db.query(ClientMapping).filter(ClientMapping.id == client_id).first()
    
    if not client:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Client {client_id} not found"
        )
    
    # Soft delete
    client.active = 0
    db.commit()
    
    logger.info(f"Deleted (deactivated) client mapping: {client.client_name} ({client.id})")
    return None


@router.get("/{client_id}/stats", response_model=ClientStatsResponse)
async def get_client_stats(
    client_id: str,
    db: Session = Depends(get_db)
):
    """
    Get statistics for a specific client
    """
    client = db.query(ClientMapping).filter(ClientMapping.id == client_id).first()
    
    if not client:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Client {client_id} not found"
        )
    
    # Get conversation count
    conv_count = db.query(func.count(Conversation.id)).filter(
        Conversation.client_name == client.client_name
    ).scalar()
    
    # Get execution count
    exec_count = db.query(func.count(AgentExecution.id)).join(
        Conversation, AgentExecution.conversation_id == Conversation.id
    ).filter(
        Conversation.client_name == client.client_name
    ).scalar()
    
    # Get last interaction
    last_interaction = db.query(func.max(Conversation.updated_at)).filter(
        Conversation.client_name == client.client_name
    ).scalar()
    
    # Get average response time
    avg_response_time = db.query(func.avg(AgentExecution.execution_time_ms)).join(
        Conversation, AgentExecution.conversation_id == Conversation.id
    ).filter(
        Conversation.client_name == client.client_name,
        AgentExecution.status == "success"
    ).scalar()
    
    return ClientStatsResponse(
        client_name=client.client_name,
        total_conversations=conv_count or 0,
        total_executions=exec_count or 0,
        last_interaction=last_interaction,
        avg_response_time_ms=float(avg_response_time) if avg_response_time else None
    )


@router.get("/search/by-name")
async def search_clients_by_name(
    query: str = Query(..., min_length=1, description="Search query"),
    db: Session = Depends(get_db)
):
    """
    Search clients by name or alias
    """
    clients = db.query(ClientMapping).filter(
        (ClientMapping.client_name.ilike(f"%{query}%")) |
        (ClientMapping.description.ilike(f"%{query}%"))
    ).filter(
        ClientMapping.active == 1
    ).limit(20).all()
    
    return clients
