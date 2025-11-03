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
    id: int
    user_id: Optional[int]
    action: str
    resource_type: Optional[str]
    resource_id: Optional[str]
    details: Optional[dict]
    ip_address: Optional[str]
    created_at: datetime
    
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
