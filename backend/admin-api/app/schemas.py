"""
Pydantic schemas for request/response validation
"""
from pydantic import BaseModel, EmailStr, Field, validator
from typing import Optional, List
from datetime import datetime
from enum import Enum


# ==================== Enums ====================

class UserRoleEnum(str, Enum):
    ADMIN = "admin"
    FC = "fc"
    DEVELOPER = "developer"


class UserStatusEnum(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    PENDING = "pending"


class SolutionTypeEnum(str, Enum):
    SAP_B1 = "SAP B1"
    PN_LOTUS = "PN Lotus"
    PN_V12 = "PN V12"
    PN_V10 = "PN V10"


class InvitationStatusEnum(str, Enum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    EXPIRED = "expired"
    CANCELLED = "cancelled"


class DocumentStatusEnum(str, Enum):
    UPLOADING = "uploading"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    DELETED = "deleted"


class TestStatusEnum(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    PASSED = "passed"
    FAILED = "failed"
    ERROR = "error"


class ServiceStatusEnum(str, Enum):
    UP = "UP"
    DEGRADED = "DEGRADED"
    DOWN = "DOWN"


# ==================== Authentication Schemas ====================

class LoginRequest(BaseModel):
    """Login request schema"""
    email: EmailStr
    password: str = Field(..., min_length=6)
    remember_me: bool = False


class LoginResponse(BaseModel):
    """Login response schema"""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds
    user: "UserResponse"


class RefreshTokenRequest(BaseModel):
    """Refresh token request schema"""
    refresh_token: str


class RefreshTokenResponse(BaseModel):
    """Refresh token response schema"""
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class ForgotPasswordRequest(BaseModel):
    """Forgot password request schema"""
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    """Reset password request schema"""
    token: str
    new_password: str = Field(..., min_length=8)
    
    @validator('new_password')
    def validate_password_strength(cls, v):
        """Ensure password has minimum strength"""
        if not any(c.isupper() for c in v):
            raise ValueError('Password must contain at least one uppercase letter')
        if not any(c.islower() for c in v):
            raise ValueError('Password must contain at least one lowercase letter')
        if not any(c.isdigit() for c in v):
            raise ValueError('Password must contain at least one digit')
        return v


class ChangePasswordRequest(BaseModel):
    """Change password request schema"""
    current_password: str
    new_password: str = Field(..., min_length=8)
    
    @validator('new_password')
    def validate_password_strength(cls, v):
        if not any(c.isupper() for c in v):
            raise ValueError('Password must contain at least one uppercase letter')
        if not any(c.islower() for c in v):
            raise ValueError('Password must contain at least one lowercase letter')
        if not any(c.isdigit() for c in v):
            raise ValueError('Password must contain at least one digit')
        return v


# ==================== User Schemas ====================

class UserBase(BaseModel):
    """Base user schema"""
    email: EmailStr
    full_name: Optional[str] = None
    role: UserRoleEnum = UserRoleEnum.FC


class UserCreate(UserBase):
    """Create user schema"""
    password: str = Field(..., min_length=8)


class UserInvite(BaseModel):
    """Invite user schema"""
    email: EmailStr
    full_name: Optional[str] = None
    role: UserRoleEnum = UserRoleEnum.FC


class UserUpdate(BaseModel):
    """Update user schema"""
    full_name: Optional[str] = None
    role: Optional[UserRoleEnum] = None
    status: Optional[UserStatusEnum] = None


class UserResponse(BaseModel):
    """User response schema"""
    id: str
    email: str
    full_name: Optional[str]
    role: UserRoleEnum
    status: UserStatusEnum
    lark_user_id: Optional[str]
    lark_department: Optional[str]
    lark_job_title: Optional[str]
    created_at: datetime
    last_login: Optional[datetime]
    requires_password_change: bool = False

    @validator('id', pre=True)
    def convert_uuid_to_str(cls, v):
        """Convert UUID to string if needed"""
        if v is None:
            return v
        return str(v)

    class Config:
        from_attributes = True


class UserListResponse(BaseModel):
    """User list response schema"""
    users: List[UserResponse]
    total: int
    page: int
    page_size: int


# ==================== Audit Log Schemas ====================

class AuditLogResponse(BaseModel):
    """Audit log response schema"""
    id: str
    user_id: Optional[str]
    action: str
    resource_type: Optional[str]
    resource_id: Optional[str]
    details: Optional[dict]
    ip_address: Optional[str]
    created_at: datetime

    @validator('id', 'user_id', pre=True)
    def convert_uuid_to_str(cls, v):
        """Convert UUID to string if needed"""
        if v is None:
            return v
        return str(v)

    class Config:
        from_attributes = True


class AuditLogListResponse(BaseModel):
    """Audit log list response schema"""
    logs: List[AuditLogResponse]
    total: int
    page: int
    page_size: int


# ==================== Service Health Schemas ====================

class ServiceHealth(BaseModel):
    """Individual service health schema"""
    name: str
    status: ServiceStatusEnum
    last_heartbeat: Optional[datetime] = None
    latency_p50_ms: Optional[float] = None
    latency_p95_ms: Optional[float] = None
    latency_p99_ms: Optional[float] = None
    error_rate: Optional[float] = None
    message: Optional[str] = None


class SystemOverview(BaseModel):
    """System overview dashboard schema"""
    active_users_24h: int
    total_queries_24h: int
    avg_response_time_ms: float
    total_conversations: int
    total_test_runs: int
    total_documents: int


class DashboardResponse(BaseModel):
    """Dashboard response schema"""
    system_overview: SystemOverview
    services: List[ServiceHealth]
    timestamp: datetime


# ==================== Test Run Schemas ====================

class TestRunResponse(BaseModel):
    """Test run response schema"""
    id: int
    user_id: Optional[int]
    conversation_id: Optional[int]
    test_name: str
    status: TestStatusEnum
    execution_time_ms: Optional[int]
    created_at: datetime
    completed_at: Optional[datetime]
    
    class Config:
        from_attributes = True


class TestRunListResponse(BaseModel):
    """Test run list response schema"""
    test_runs: List[TestRunResponse]
    total: int
    page: int
    page_size: int


# ==================== Document Ingestion Schemas ====================

class DocumentIngestJobResponse(BaseModel):
    """Document ingestion job response schema"""
    id: int
    filename: str
    file_size_bytes: Optional[int]
    file_format: str
    status: str
    chunks_created: Optional[int]
    embeddings_created: Optional[int]
    chromadb_collection: Optional[str]
    ocr_enabled: bool
    ocr_confidence: Optional[float]
    system: Optional[str]
    module: Optional[str]
    version: Optional[str]
    tags: Optional[dict]
    created_at: datetime
    completed_at: Optional[datetime]
    error_message: Optional[str]
    
    class Config:
        from_attributes = True


class DocumentIngestJobListResponse(BaseModel):
    """Document ingestion job list response schema"""
    jobs: List[DocumentIngestJobResponse]
    total: int
    page: int
    page_size: int


# ==================== API Key Schemas ====================

class APIKeyCreate(BaseModel):
    """Create API key schema"""
    service: str
    environment: str
    key_name: str
    key_value: str
    expires_at: Optional[datetime] = None


class APIKeyUpdate(BaseModel):
    """Update API key schema"""
    key_value: Optional[str] = None
    status: Optional[str] = None
    expires_at: Optional[datetime] = None


class APIKeyResponse(BaseModel):
    """API key response schema (masked)"""
    id: int
    service: str
    environment: str
    key_name: str
    key_value_masked: str  # Show only last 4 characters
    status: str
    created_at: datetime
    rotated_at: Optional[datetime]
    expires_at: Optional[datetime]
    
    class Config:
        from_attributes = True


class APIKeyListResponse(BaseModel):
    """API key list response schema"""
    keys: List[APIKeyResponse]
    total: int


# ==================== Database Schema Schemas ====================

class TableColumn(BaseModel):
    """Database table column schema"""
    name: str
    type: str
    nullable: bool
    primary_key: bool = False
    foreign_key: Optional[dict] = None  # {"table": "...", "column": "..."}


class DatabaseTable(BaseModel):
    """Database table schema"""
    name: str
    columns: List[TableColumn]


class DatabaseRelationship(BaseModel):
    """Database table relationship"""
    from_table: str
    from_column: str
    to_table: str
    to_column: str
    relationship_type: str  # "one-to-many", "many-to-one", "one-to-one"


class DatabaseSchemaResponse(BaseModel):
    """PostgreSQL database schema response"""
    tables: List[DatabaseTable]
    relationships: List[DatabaseRelationship]


# ==================== ChromaDB Schemas ====================

class ChromaDBDocument(BaseModel):
    """ChromaDB document schema"""
    id: str
    content: str
    metadata: dict
    distance: Optional[float] = None


class ChromaDBCollection(BaseModel):
    """ChromaDB collection schema"""
    name: str
    document_count: int
    metadata: Optional[dict] = None


class ChromaDBCollectionsResponse(BaseModel):
    """ChromaDB collections response"""
    collections: List[ChromaDBCollection]


class ChromaDBCollectionDocumentsResponse(BaseModel):
    """ChromaDB collection documents response"""
    collection_name: str
    documents: List[ChromaDBDocument]
    total_count: int
    page: int
    page_size: int


# ==================== Generic Response Schemas ====================

class MessageResponse(BaseModel):
    """Generic message response"""
    message: str
    success: bool = True


class ErrorResponse(BaseModel):
    """Error response schema"""
    detail: str
    error_code: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)


# ==================== User Invitation Schemas ====================

class UserInvitationCreate(BaseModel):
    """Create user invitation schema"""
    invitee_email: EmailStr
    invitee_name: Optional[str] = None
    solution_type: SolutionTypeEnum
    role: UserRoleEnum = UserRoleEnum.FC


class UserInvitationResponse(BaseModel):
    """User invitation response schema"""
    id: str
    inviter_id: str
    invitee_email: str
    invitee_name: Optional[str]
    solution_type: SolutionTypeEnum
    role: UserRoleEnum
    status: InvitationStatusEnum
    expires_at: datetime
    accepted_at: Optional[datetime]
    created_at: datetime

    @validator('id', 'inviter_id', pre=True)
    def convert_uuid_to_str(cls, v):
        if v is None:
            return v
        return str(v)

    class Config:
        from_attributes = True


class UserInvitationListResponse(BaseModel):
    """User invitation list response schema"""
    invitations: List[UserInvitationResponse]
    total: int
    page: int
    page_size: int


class AcceptInvitationRequest(BaseModel):
    """Accept invitation request schema"""
    invitation_token: str
    password: str = Field(..., min_length=8)
    full_name: Optional[str] = None

    @validator('password')
    def validate_password_strength(cls, v):
        if not any(c.isupper() for c in v):
            raise ValueError('Password must contain at least one uppercase letter')
        if not any(c.islower() for c in v):
            raise ValueError('Password must contain at least one lowercase letter')
        if not any(c.isdigit() for c in v):
            raise ValueError('Password must contain at least one digit')
        return v


# ==================== Document Schemas ====================

class DocumentResponse(BaseModel):
    """Document response schema"""
    id: str
    admin_uid: str
    filename: str
    original_filename: str
    file_size_bytes: Optional[int]
    file_format: str
    mime_type: Optional[str]
    images_extracted: int
    chromadb_collection: Optional[str]
    chromadb_doc_count: int
    tags: List[str]
    metadata: Optional[dict]
    status: DocumentStatusEnum
    error_message: Optional[str]
    created_at: datetime
    updated_at: datetime
    completed_at: Optional[datetime]

    @validator('id', 'admin_uid', pre=True)
    def convert_uuid_to_str(cls, v):
        if v is None:
            return v
        return str(v)

    class Config:
        from_attributes = True


class DocumentListResponse(BaseModel):
    """Document list response schema"""
    documents: List[DocumentResponse]
    total: int
    page: int
    page_size: int


class DocumentUploadResponse(BaseModel):
    """Document upload response schema"""
    document_id: str
    filename: str
    file_path: str
    status: DocumentStatusEnum
    message: str


class DocumentDeleteResponse(BaseModel):
    """Document delete response schema"""
    document_id: str
    filename: str
    deleted_from_postgres: bool
    deleted_from_chromadb: bool
    deleted_from_filesystem: bool
    message: str
