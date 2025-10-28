# FastAPI Patterns for Project Clover

## Core Architecture

Project Clover uses FastAPI for three main services:
1. **Agent Orchestrator** - Webhook receiver and agent orchestration
2. **Ingestion Service** - Document processing and ChromaDB ingestion
3. **Admin API** - Management console backend

### Basic Application Setup

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

# Lifespan events for startup/shutdown
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handle startup and shutdown events"""
    # Startup
    print("🚀 Starting Project Clover services...")
    
    # Initialize connections
    await init_database()
    await init_chromadb()
    await init_lark_client()
    
    yield
    
    # Shutdown
    print("🔄 Shutting down gracefully...")
    await close_database()
    await close_chromadb()

# Create FastAPI app
app = FastAPI(
    title="Project Clover - Agent Orchestrator",
    description="AI-powered assistant for Functional Consultants and Developers",
    version="2.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://admin.projectclover.internal",
        "https://open.larksuite.com"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "agent-orchestrator",
        "version": "2.0.0"
    }
```

## Request/Response Models with Pydantic

### Type Safety with Pydantic

```python
from pydantic import BaseModel, Field, field_validator
from typing import Literal
from datetime import datetime
from uuid import UUID

class UserRole(str):
    """User role enum"""
    FC = "fc"
    DEVELOPER = "developer"
    ADMIN = "admin"

class AgentRequest(BaseModel):
    """Request model for agent invocation"""
    user_id: UUID
    user_role: Literal["fc", "developer", "admin"]
    lark_chat_id: str
    message: str = Field(..., min_length=1, max_length=5000)
    context: dict | None = None
    
    @field_validator("message")
    @classmethod
    def message_not_empty(cls, v: str) -> str:
        """Validate message is not just whitespace"""
        if not v.strip():
            raise ValueError("Message cannot be empty")
        return v.strip()

class AgentAction(BaseModel):
    """Action to be performed by agent"""
    type: Literal["fetch_issue", "rag_query", "code_search", "test_generate", "test_run"]
    parameters: dict = Field(default_factory=dict)

class AgentResponse(BaseModel):
    """Response model for agent invocation"""
    agent_response: str
    actions: list[AgentAction]
    conversation_id: UUID
    timestamp: datetime = Field(default_factory=datetime.utcnow)

# Usage
@app.post("/agent/invoke", response_model=AgentResponse)
async def invoke_agent(request: AgentRequest):
    """Invoke agent with type-safe request/response"""
    # Process request
    result = await agent_orchestrator.process(request)
    return result
```

### Nested Models

```python
class IssueContext(BaseModel):
    """Issue context from Lark Base"""
    issue_id: str
    title: str
    description: str
    system: str
    module: str
    version: str | None = None
    status: str
    priority: str

class RetrievedDocument(BaseModel):
    """Document retrieved from ChromaDB"""
    id: str
    document: str
    metadata: dict
    distance: float
    score: float = Field(ge=0, le=1)  # 0-1 similarity score

class ConversationState(BaseModel):
    """Complete conversation state"""
    conversation_id: UUID
    user_id: UUID
    issue_context: IssueContext | None = None
    retrieved_docs: list[RetrievedDocument] = Field(default_factory=list)
    code_snippets: list[dict] = Field(default_factory=list)
    test_runs: list[dict] = Field(default_factory=list)
```

### Response Models with Examples

```python
from fastapi import status

class ErrorResponse(BaseModel):
    """Standard error response"""
    error: str
    detail: str | None = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)

@app.post(
    "/agent/invoke",
    response_model=AgentResponse,
    status_code=status.HTTP_200_OK,
    responses={
        200: {
            "description": "Successful agent invocation",
            "content": {
                "application/json": {
                    "example": {
                        "agent_response": "Based on the documentation...",
                        "actions": [
                            {"type": "rag_query", "parameters": {"query": "payroll GL mapping"}}
                        ],
                        "conversation_id": "550e8400-e29b-41d4-a716-446655440000",
                        "timestamp": "2025-10-21T10:30:00Z"
                    }
                }
            }
        },
        401: {
            "description": "Unauthorized",
            "model": ErrorResponse
        },
        500: {
            "description": "Internal server error",
            "model": ErrorResponse
        }
    }
)
async def invoke_agent(request: AgentRequest):
    """Invoke agent with detailed response documentation"""
    pass
```

## Path Parameters & Query Parameters

### Path Parameters

```python
from fastapi import Path

@app.get("/conversations/{conversation_id}")
async def get_conversation(
    conversation_id: UUID = Path(
        ...,
        description="Unique conversation identifier"
    )
):
    """Get conversation by ID"""
    conversation = await db.get_conversation(conversation_id)
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conversation

@app.get("/documents/{system}/{module}")
async def get_documents_by_system_module(
    system: str = Path(..., description="System name (PeopleNaveeX, SAP, etc.)"),
    module: str = Path(..., description="Module name (Payroll, GL, etc.)")
):
    """Get documents filtered by system and module"""
    docs = await chromadb_client.query_by_system_module(system, module)
    return {"documents": docs}
```

### Query Parameters

```python
from fastapi import Query
from typing import Annotated

@app.get("/conversations/search")
async def search_conversations(
    query: Annotated[str, Query(min_length=1, max_length=200)] = None,
    user_id: Annotated[UUID | None, Query(description="Filter by user")] = None,
    date_from: Annotated[datetime | None, Query(description="Start date")] = None,
    date_to: Annotated[datetime | None, Query(description="End date")] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 10,
    offset: Annotated[int, Query(ge=0)] = 0
):
    """Search conversations with pagination and filters"""
    results = await db.search_conversations(
        query=query,
        user_id=user_id,
        date_from=date_from,
        date_to=date_to,
        limit=limit,
        offset=offset
    )
    return results
```

### Enums for Query Parameters

```python
from enum import Enum

class DocumentFormat(str, Enum):
    PDF = "pdf"
    DOCX = "docx"
    PPTX = "pptx"

class SortOrder(str, Enum):
    ASC = "asc"
    DESC = "desc"

@app.get("/admin/documents")
async def list_documents(
    format: DocumentFormat | None = None,
    sort_by: Literal["created_at", "filename", "size"] = "created_at",
    sort_order: SortOrder = SortOrder.DESC,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20
):
    """List documents with filtering and sorting"""
    docs = await db.list_documents(
        format=format,
        sort_by=sort_by,
        sort_order=sort_order,
        page=page,
        page_size=page_size
    )
    return docs
```

## Request Body Handling

### JSON Body

```python
from fastapi import Body

class DocumentUploadMetadata(BaseModel):
    """Metadata for document upload"""
    system: str = Field(..., min_length=1)
    module: str = Field(..., min_length=1)
    version: str | None = None
    tags: list[str] = Field(default_factory=list)

@app.post("/admin/documents/upload")
async def upload_document(
    file: UploadFile,
    metadata: Annotated[DocumentUploadMetadata, Body(...)]
):
    """Upload document with metadata"""
    # Validate file
    if not file.filename.endswith((".pdf", ".docx", ".pptx")):
        raise HTTPException(status_code=400, detail="Invalid file format")
    
    # Process upload
    job_id = await ingestion_service.create_job(file, metadata)
    return {"job_id": job_id, "status": "pending"}
```

### Multiple Body Parameters

```python
@app.post("/agent/invoke-with-context")
async def invoke_with_context(
    request: AgentRequest,
    issue_context: Annotated[IssueContext | None, Body()] = None,
    force_refresh: Annotated[bool, Body()] = False
):
    """Invoke agent with optional issue context"""
    result = await agent_orchestrator.process(
        request,
        issue_context=issue_context,
        force_refresh=force_refresh
    )
    return result
```

### File Upload

```python
from fastapi import File, UploadFile
import aiofiles

@app.post("/admin/documents/upload")
async def upload_document(
    file: UploadFile = File(..., description="Document file (PDF, DOCX, PPTX)"),
    system: str = Form(...),
    module: str = Form(...),
    version: str | None = Form(None),
    tags: list[str] = Form(default_factory=list)
):
    """Upload document with form data"""
    # Validate file size (50MB limit)
    MAX_SIZE = 50 * 1024 * 1024
    contents = await file.read()
    if len(contents) > MAX_SIZE:
        raise HTTPException(status_code=413, detail="File too large")
    
    # Save file
    file_path = f"/tmp/uploads/{file.filename}"
    async with aiofiles.open(file_path, "wb") as f:
        await f.write(contents)
    
    # Create ingestion job
    metadata = DocumentUploadMetadata(
        system=system,
        module=module,
        version=version,
        tags=tags
    )
    job_id = await ingestion_service.create_job(file_path, metadata)
    
    return {"job_id": job_id, "filename": file.filename}
```

## Authentication & Authorization

### Lark OAuth (Bot Users)

```python
from fastapi import Depends, Header, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

security = HTTPBearer()

async def verify_lark_token(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> dict:
    """Verify Lark access token"""
    token = credentials.credentials
    
    try:
        # Validate token with Lark API
        user_info = await lark_client.get_user_info(token)
        return {
            "user_id": user_info["user_id"],
            "name": user_info["name"],
            "email": user_info["email"],
            "job_title": user_info["job_title"]
        }
    except Exception as e:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token"
        )

def get_user_role(job_title: str) -> str:
    """Map job title to user role"""
    job_title_lower = job_title.lower()
    
    if "functional consultant" in job_title_lower:
        return "fc"
    elif "developer" in job_title_lower or "engineer" in job_title_lower:
        return "developer"
    else:
        return "fc"  # Default to FC

@app.post("/agent/invoke")
async def invoke_agent(
    request: AgentRequest,
    user_info: dict = Depends(verify_lark_token)
):
    """Invoke agent with Lark authentication"""
    # Add user info to request
    request.user_id = user_info["user_id"]
    request.user_role = get_user_role(user_info["job_title"])
    
    result = await agent_orchestrator.process(request)
    return result
```

### JWT Authentication (Admin Console)

```python
from datetime import timedelta
from jose import JWTError, jwt
from passlib.context import CryptContext

# Configuration
SECRET_KEY = "your-secret-key-here"  # Load from environment
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 15
REFRESH_TOKEN_EXPIRE_DAYS = 7

pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")

class TokenData(BaseModel):
    user_id: UUID
    email: str
    role: str

class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify password against hash"""
    return pwd_context.verify(plain_password, hashed_password)

def create_access_token(data: dict, expires_delta: timedelta = None) -> str:
    """Create JWT access token"""
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=15))
    to_encode.update({"exp": expire, "type": "access"})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def create_refresh_token(data: dict) -> str:
    """Create JWT refresh token"""
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(days=7)
    to_encode.update({"exp": expire, "type": "refresh"})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> TokenData:
    """Get current user from JWT token"""
    token = credentials.credentials
    
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        
        # Verify token type
        if payload.get("type") != "access":
            raise HTTPException(status_code=401, detail="Invalid token type")
        
        user_id: str = payload.get("sub")
        email: str = payload.get("email")
        role: str = payload.get("role")
        
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid token")
        
        return TokenData(user_id=UUID(user_id), email=email, role=role)
    except JWTError:
        raise HTTPException(status_code=401, detail="Could not validate credentials")

async def get_current_admin(
    current_user: TokenData = Depends(get_current_user)
) -> TokenData:
    """Verify current user is admin"""
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    return current_user

# Login endpoint
class LoginRequest(BaseModel):
    email: str
    password: str

@app.post("/admin/auth/login", response_model=Token)
async def login(request: LoginRequest):
    """Admin login with email/password"""
    # Get user from database
    user = await db.get_user_by_email(request.email)
    if not user or not verify_password(request.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    
    # Create tokens
    token_data = {
        "sub": str(user["id"]),
        "email": user["email"],
        "role": user["role"]
    }
    access_token = create_access_token(token_data)
    refresh_token = create_refresh_token(token_data)
    
    # Update last login
    await db.update_last_login(user["id"])
    
    return Token(
        access_token=access_token,
        refresh_token=refresh_token
    )

# Protected endpoint
@app.get("/admin/users")
async def list_users(current_user: TokenData = Depends(get_current_admin)):
    """List all users (admin only)"""
    users = await db.list_users()
    return {"users": users}

# Refresh token endpoint
class RefreshRequest(BaseModel):
    refresh_token: str

@app.post("/admin/auth/refresh", response_model=Token)
async def refresh_token(request: RefreshRequest):
    """Refresh access token"""
    try:
        payload = jwt.decode(request.refresh_token, SECRET_KEY, algorithms=[ALGORITHM])
        
        if payload.get("type") != "refresh":
            raise HTTPException(status_code=401, detail="Invalid token type")
        
        # Create new access token
        token_data = {
            "sub": payload.get("sub"),
            "email": payload.get("email"),
            "role": payload.get("role")
        }
        access_token = create_access_token(token_data)
        
        return Token(
            access_token=access_token,
            refresh_token=request.refresh_token
        )
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid refresh token")
```

### Role-Based Access Control (RBAC)

```python
from functools import wraps
from typing import Callable

def require_role(*allowed_roles: str):
    """Decorator to require specific roles"""
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, current_user: TokenData = Depends(get_current_user), **kwargs):
            if current_user.role not in allowed_roles:
                raise HTTPException(
                    status_code=403,
                    detail=f"Access denied. Required roles: {', '.join(allowed_roles)}"
                )
            return await func(*args, current_user=current_user, **kwargs)
        return wrapper
    return decorator

@app.post("/admin/keys/rotate")
@require_role("admin")
async def rotate_api_key(
    service: str,
    environment: str,
    current_user: TokenData = Depends(get_current_user)
):
    """Rotate API key (admin only)"""
    result = await key_manager.rotate_key(service, environment, current_user.user_id)
    return result
```

## Webhook Handling (Lark)

### Webhook Signature Verification

```python
import hmac
import hashlib
from fastapi import Request, HTTPException

LARK_WEBHOOK_SECRET = "your-lark-webhook-secret"

async def verify_lark_signature(request: Request):
    """Verify Lark webhook signature"""
    timestamp = request.headers.get("X-Lark-Request-Timestamp")
    nonce = request.headers.get("X-Lark-Request-Nonce")
    signature = request.headers.get("X-Lark-Signature")
    
    if not all([timestamp, nonce, signature]):
        raise HTTPException(status_code=401, detail="Missing signature headers")
    
    # Get raw body
    body = await request.body()
    
    # Calculate expected signature
    string_to_sign = f"{timestamp}{nonce}{LARK_WEBHOOK_SECRET}{body.decode()}"
    expected_signature = hashlib.sha256(string_to_sign.encode()).hexdigest()
    
    # Compare signatures
    if not hmac.compare_digest(signature, expected_signature):
        raise HTTPException(status_code=401, detail="Invalid signature")

class LarkWebhookEvent(BaseModel):
    """Lark webhook event model"""
    schema_: str = Field(alias="schema")
    header: dict
    event: dict

@app.post("/webhooks/lark/events")
async def handle_lark_webhook(
    event: LarkWebhookEvent,
    request: Request
):
    """Handle Lark webhook events"""
    # Verify signature
    await verify_lark_signature(request)
    
    # Handle URL verification (first-time setup)
    if event.header.get("event_type") == "url_verification":
        challenge = event.event.get("challenge")
        return {"challenge": challenge}
    
    # Process event asynchronously
    background_tasks.add_task(process_lark_event, event)
    
    # Return 200 immediately (Lark requirement)
    return {"status": "ok"}
```

### Event Processing

```python
async def process_lark_event(event: LarkWebhookEvent):
    """Process Lark event in background"""
    event_type = event.header.get("event_type")
    
    if event_type == "im.message.receive_v1":
        await handle_message_receive(event.event)
    elif event_type == "card.action.trigger":
        await handle_card_action(event.event)
    else:
        print(f"Unhandled event type: {event_type}")

async def handle_message_receive(event_data: dict):
    """Handle incoming message from Lark"""
    sender = event_data["sender"]
    message = event_data["message"]
    
    # Extract user info
    user_id = sender["sender_id"]["user_id"]
    
    # Extract message content
    content = json.loads(message["content"])
    text = content.get("text", "")
    
    # Authenticate user
    user_info = await lark_client.get_user_info_by_id(user_id)
    
    # Create agent request
    request = AgentRequest(
        user_id=user_id,
        user_role=get_user_role(user_info["job_title"]),
        lark_chat_id=message["chat_id"],
        message=text
    )
    
    # Process with agent
    response = await agent_orchestrator.process(request)
    
    # Send response back to Lark
    await lark_client.send_message(message["chat_id"], response.agent_response)
```

## Background Tasks

### Simple Background Tasks

```python
from fastapi import BackgroundTasks

def send_email_notification(email: str, subject: str, body: str):
    """Send email notification (blocking)"""
    # Email sending logic
    print(f"Sending email to {email}: {subject}")

@app.post("/admin/users/invite")
async def invite_user(
    email: str,
    role: str,
    background_tasks: BackgroundTasks,
    current_user: TokenData = Depends(get_current_admin)
):
    """Invite user with background email"""
    # Create user invite
    invite = await db.create_user_invite(email, role, current_user.user_id)
    
    # Send email in background
    background_tasks.add_task(
        send_email_notification,
        email=email,
        subject="Invitation to Project Clover",
        body=f"You've been invited to Project Clover. Invite code: {invite['code']}"
    )
    
    return {"invite_id": invite["id"], "status": "pending"}
```

### Celery Integration (Heavy Background Jobs)

```python
from celery import Celery

# Celery app
celery_app = Celery(
    "project_clover",
    broker="redis://localhost:6379/0",
    backend="redis://localhost:6379/0"
)

@celery_app.task
def process_document_ingestion(job_id: str, file_path: str, metadata: dict):
    """Process document ingestion in Celery worker"""
    # Parse document
    text = parse_document(file_path)
    
    # Chunk document
    chunks, chunk_metadatas = chunk_document(text, metadata)
    
    # Update job status
    update_job_status(job_id, "processing", chunks_total=len(chunks))
    
    # Generate embeddings and insert into ChromaDB
    for i, (chunk, chunk_meta) in enumerate(zip(chunks, chunk_metadatas)):
        embedding = generate_embedding(chunk)
        chromadb_client.add_document(chunk, embedding, chunk_meta)
        
        # Update progress
        update_job_status(job_id, "processing", chunks_processed=i+1)
    
    # Sync metadata to Lark Base
    lark_base_id = sync_to_lark_base(job_id, metadata)
    
    # Mark complete
    update_job_status(job_id, "completed", lark_base_id=lark_base_id)

# Trigger from FastAPI
@app.post("/admin/documents/upload")
async def upload_document(
    file: UploadFile,
    metadata: DocumentUploadMetadata,
    current_user: TokenData = Depends(get_current_admin)
):
    """Upload document and trigger Celery job"""
    # Save file
    file_path = await save_uploaded_file(file)
    
    # Create job record
    job_id = await db.create_ingestion_job(file.filename, metadata, current_user.user_id)
    
    # Trigger Celery task
    process_document_ingestion.delay(str(job_id), file_path, metadata.dict())
    
    return {"job_id": job_id, "status": "pending"}

# Check job status
@app.get("/admin/documents/jobs/{job_id}")
async def get_job_status(
    job_id: UUID,
    current_user: TokenData = Depends(get_current_admin)
):
    """Get ingestion job status"""
    job = await db.get_ingestion_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    return {
        "job_id": job["id"],
        "status": job["status"],
        "progress": f"{job['chunks_processed']}/{job['chunks_total']}",
        "created_at": job["created_at"],
        "finished_at": job["finished_at"]
    }
```

## Async Patterns

### Async/Await Best Practices

```python
import asyncio
from typing import List

# Good: Use async for I/O-bound operations
async def fetch_issue_from_lark(issue_id: str) -> dict:
    """Async fetch from Lark Base"""
    async with httpx.AsyncClient() as client:
        response = await client.get(f"https://api.lark.com/issues/{issue_id}")
        return response.json()

async def query_chromadb_async(query: str) -> list:
    """Async ChromaDB query"""
    # Note: ChromaDB client may not be truly async, use run_in_executor
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, chromadb_client.query, query)

# Good: Concurrent operations with asyncio.gather
async def fetch_multiple_contexts(issue_ids: List[str]) -> List[dict]:
    """Fetch multiple issues concurrently"""
    tasks = [fetch_issue_from_lark(issue_id) for issue_id in issue_ids]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    
    # Filter out errors
    valid_results = [r for r in results if not isinstance(r, Exception)]
    return valid_results

# Good: Timeout for external calls
async def fetch_with_timeout(url: str, timeout: float = 5.0) -> dict:
    """Fetch with timeout"""
    async with httpx.AsyncClient(timeout=timeout) as client:
        try:
            response = await client.get(url)
            return response.json()
        except httpx.TimeoutException:
            raise HTTPException(status_code=504, detail="Request timeout")
```

### Mixing Sync and Async Code

```python
from concurrent.futures import ThreadPoolExecutor

# Thread pool for CPU-bound tasks
executor = ThreadPoolExecutor(max_workers=4)

def cpu_intensive_task(data: str) -> str:
    """CPU-intensive task (blocking)"""
    # Complex text processing, parsing, etc.
    import time
    time.sleep(2)  # Simulate heavy processing
    return data.upper()

@app.post("/process")
async def process_data(data: str):
    """Run CPU-intensive task without blocking event loop"""
    loop = asyncio.get_event_loop()
    result = await loop.run_in_executor(executor, cpu_intensive_task, data)
    return {"result": result}
```

## Error Handling

### Custom Exception Handlers

```python
from fastapi import Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError

class ProjectCloverException(Exception):
    """Base exception for Project Clover"""
    def __init__(self, message: str, status_code: int = 500):
        self.message = message
        self.status_code = status_code

class ChromaDBUnavailable(ProjectCloverException):
    """ChromaDB service unavailable"""
    def __init__(self):
        super().__init__("Documentation search temporarily unavailable", 503)

class LarkAPIError(ProjectCloverException):
    """Lark API error"""
    def __init__(self, message: str):
        super().__init__(f"Lark API error: {message}", 502)

# Exception handlers
@app.exception_handler(ProjectCloverException)
async def project_clover_exception_handler(request: Request, exc: ProjectCloverException):
    """Handle custom exceptions"""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.message,
            "timestamp": datetime.utcnow().isoformat()
        }
    )

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handle validation errors"""
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "error": "Validation error",
            "detail": exc.errors(),
            "timestamp": datetime.utcnow().isoformat()
        }
    )

@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Catch-all exception handler"""
    # Log error
    print(f"Unhandled exception: {exc}")
    
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "Internal server error",
            "detail": "An unexpected error occurred",
            "timestamp": datetime.utcnow().isoformat()
        }
    )
```

### Structured Error Responses

```python
class ErrorDetail(BaseModel):
    """Detailed error information"""
    loc: list[str]  # Location of error
    msg: str  # Error message
    type: str  # Error type

class ErrorResponse(BaseModel):
    """Standard error response"""
    error: str
    detail: str | list[ErrorDetail] | None = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)

def raise_validation_error(field: str, message: str):
    """Raise validation error"""
    raise HTTPException(
        status_code=422,
        detail=ErrorResponse(
            error="Validation error",
            detail=[ErrorDetail(loc=[field], msg=message, type="value_error")]
        ).dict()
    )

# Usage
@app.post("/documents/upload")
async def upload_document(file: UploadFile):
    if not file.filename.endswith((".pdf", ".docx", ".pptx")):
        raise_validation_error("file", "Invalid file format. Allowed: PDF, DOCX, PPTX")
```

## Middleware

### Logging Middleware

```python
import time
import logging
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger(__name__)

class LoggingMiddleware(BaseHTTPMiddleware):
    """Log all requests and responses"""
    async def dispatch(self, request: Request, call_next):
        # Generate request ID
        request_id = str(uuid.uuid4())
        
        # Log request
        logger.info(f"[{request_id}] {request.method} {request.url.path}")
        
        # Time the request
        start_time = time.time()
        
        try:
            response = await call_next(request)
            duration = time.time() - start_time
            
            # Log response
            logger.info(
                f"[{request_id}] {response.status_code} "
                f"({duration:.3f}s)"
            )
            
            # Add headers
            response.headers["X-Request-ID"] = request_id
            response.headers["X-Process-Time"] = str(duration)
            
            return response
        except Exception as e:
            duration = time.time() - start_time
            logger.error(f"[{request_id}] ERROR: {str(e)} ({duration:.3f}s)")
            raise

app.add_middleware(LoggingMiddleware)
```

### Rate Limiting Middleware

```python
from fastapi import Request
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

@app.post("/webhooks/lark/events")
@limiter.limit("100/minute")
async def handle_webhook(request: Request, event: LarkWebhookEvent):
    """Rate-limited webhook endpoint"""
    # Process webhook
    pass

# Advanced: Per-user rate limiting
def get_user_id(request: Request) -> str:
    """Extract user ID from token"""
    auth_header = request.headers.get("Authorization")
    if not auth_header:
        return get_remote_address(request)
    
    try:
        token = auth_header.split(" ")[1]
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload.get("sub", get_remote_address(request))
    except:
        return get_remote_address(request)

user_limiter = Limiter(key_func=get_user_id)

@app.post("/agent/invoke")
@user_limiter.limit("50/minute")
async def invoke_agent(request: Request, agent_request: AgentRequest):
    """Per-user rate limiting"""
    pass
```

### CORS Middleware (Detailed)

```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://admin.projectclover.internal",
        "http://localhost:3000",  # Dev only
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=[
        "Authorization",
        "Content-Type",
        "X-Request-ID"
    ],
    expose_headers=["X-Request-ID", "X-Process-Time"],
    max_age=3600  # Cache preflight for 1 hour
)
```

### Request Context Middleware

```python
from contextvars import ContextVar

# Context variables for request-scoped data
request_id_var: ContextVar[str] = ContextVar("request_id", default="")
user_id_var: ContextVar[str] = ContextVar("user_id", default="")

class RequestContextMiddleware(BaseHTTPMiddleware):
    """Add request context for logging and tracing"""
    async def dispatch(self, request: Request, call_next):
        request_id = str(uuid.uuid4())
        request_id_var.set(request_id)
        
        # Extract user ID from token if available
        auth_header = request.headers.get("Authorization")
        if auth_header:
            try:
                token = auth_header.split(" ")[1]
                payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
                user_id_var.set(payload.get("sub", ""))
            except:
                pass
        
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response

app.add_middleware(RequestContextMiddleware)

# Use in logging
def log_with_context(message: str):
    """Log with request context"""
    request_id = request_id_var.get()
    user_id = user_id_var.get()
    logger.info(f"[{request_id}] [User: {user_id}] {message}")
```

## Testing

### Unit Tests with pytest

```python
# tests/test_api.py
import pytest
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_health_check():
    """Test health check endpoint"""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"

def test_login_success():
    """Test successful login"""
    response = client.post(
        "/admin/auth/login",
        json={"email": "admin@test.com", "password": "password123"}
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data

def test_login_invalid_credentials():
    """Test login with invalid credentials"""
    response = client.post(
        "/admin/auth/login",
        json={"email": "admin@test.com", "password": "wrong"}
    )
    assert response.status_code == 401

def test_protected_endpoint_without_token():
    """Test protected endpoint without token"""
    response = client.get("/admin/users")
    assert response.status_code == 403  # Unauthorized

def test_protected_endpoint_with_token():
    """Test protected endpoint with valid token"""
    # Login first
    login_response = client.post(
        "/admin/auth/login",
        json={"email": "admin@test.com", "password": "password123"}
    )
    token = login_response.json()["access_token"]
    
    # Access protected endpoint
    response = client.get(
        "/admin/users",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200
```

### Testing with Mocks

```python
from unittest.mock import AsyncMock, patch

@pytest.mark.asyncio
async def test_agent_invoke_with_mock():
    """Test agent invocation with mocked dependencies"""
    # Mock ChromaDB client
    mock_chromadb = AsyncMock()
    mock_chromadb.query.return_value = {
        "documents": [["Sample document"]],
        "metadatas": [[{"source": "test.pdf"}]],
        "distances": [[0.3]]
    }
    
    # Mock Lark client
    mock_lark = AsyncMock()
    mock_lark.send_message.return_value = {"message_id": "test123"}
    
    with patch("app.chromadb_client", mock_chromadb):
        with patch("app.lark_client", mock_lark):
            response = client.post(
                "/agent/invoke",
                json={
                    "user_id": "test-user",
                    "user_role": "fc",
                    "lark_chat_id": "test-chat",
                    "message": "How do I configure payroll?"
                }
            )
            
            assert response.status_code == 200
            assert "agent_response" in response.json()
```

### Test Fixtures

```python
# conftest.py
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

@pytest.fixture
def test_db():
    """Create test database"""
    engine = create_engine("postgresql://test:test@localhost/test_db")
    SessionLocal = sessionmaker(bind=engine)
    
    # Create tables
    Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    yield db
    
    # Cleanup
    db.close()
    Base.metadata.drop_all(bind=engine)

@pytest.fixture
def test_user(test_db):
    """Create test user"""
    user = User(
        email="test@example.com",
        password_hash=hash_password("testpass"),
        role="admin"
    )
    test_db.add(user)
    test_db.commit()
    return user

@pytest.fixture
def auth_headers(test_user):
    """Get auth headers for test user"""
    token = create_access_token({"sub": str(test_user.id)})
    return {"Authorization": f"Bearer {token}"}

# Usage
def test_create_document(test_db, auth_headers):
    """Test document creation"""
    response = client.post(
        "/admin/documents",
        headers=auth_headers,
        json={"filename": "test.pdf", "system": "PNX"}
    )
    assert response.status_code == 201
```

## Environment Variables

### Configuration with Pydantic Settings

```python
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    """Application settings"""
    # App
    app_name: str = "Project Clover"
    environment: str = "development"
    debug: bool = False
    
    # Database
    database_url: str
    
    # ChromaDB
    chromadb_host: str
    chromadb_port: int = 8000
    
    # Lark
    lark_app_id: str
    lark_app_secret: str
    lark_webhook_secret: str
    
    # Authentication
    secret_key: str
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    
    # OpenAI
    openai_api_key: str
    
    # Redis
    redis_url: str = "redis://localhost:6379/0"
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

# Create global settings instance
settings = Settings()

# Usage
@app.get("/config")
async def get_config():
    """Get public config (for debugging)"""
    return {
        "app_name": settings.app_name,
        "environment": settings.environment,
        "debug": settings.debug
    }
```

### Multiple Environment Files

```python
import os

class Settings(BaseSettings):
    """Settings with environment-specific config"""
    
    class Config:
        # Load base .env, then environment-specific
        @classmethod
        def customise_sources(cls, init_settings, env_settings, file_secret_settings):
            return (
                init_settings,
                env_settings,
                file_secret_settings(f".env.{os.getenv('ENVIRONMENT', 'development')}"),
                file_secret_settings(".env"),
            )

# .env (base)
# DATABASE_URL=postgresql://...

# .env.development
# DEBUG=true
# LOG_LEVEL=DEBUG

# .env.production
# DEBUG=false
# LOG_LEVEL=INFO
```

## Best Practices Summary

### 1. Type Safety
- ✅ Use Pydantic models for all request/response bodies
- ✅ Add type hints to all function parameters and return values
- ✅ Use `Literal` for enums and fixed choices
- ✅ Validate with `field_validator` for complex rules

### 2. Async/Await
- ✅ Use `async def` for all endpoints (even if no await)
- ✅ Use `asyncio.gather()` for concurrent operations
- ✅ Use `run_in_executor()` for CPU-bound tasks
- ✅ Set timeouts for external API calls

### 3. Authentication
- ✅ Use HTTPBearer for token authentication
- ✅ Implement JWT with short-lived access tokens + refresh tokens
- ✅ Hash passwords with Argon2 or bcrypt
- ✅ Implement RBAC with dependency injection

### 4. Error Handling
- ✅ Create custom exception classes
- ✅ Add exception handlers for consistent error responses
- ✅ Use appropriate HTTP status codes
- ✅ Include timestamps and request IDs in errors

### 5. Background Tasks
- ✅ Use FastAPI BackgroundTasks for simple tasks
- ✅ Use Celery for heavy/long-running jobs
- ✅ Return 202 Accepted for async operations
- ✅ Provide job status endpoints

### 6. Testing
- ✅ Use TestClient for integration tests
- ✅ Mock external dependencies
- ✅ Use fixtures for test data
- ✅ Test both success and error cases

### 7. Configuration
- ✅ Use pydantic-settings for type-safe config
- ✅ Store secrets in environment variables
- ✅ Never commit .env files
- ✅ Validate required settings at startup

### 8. Documentation
- ✅ Add docstrings to all endpoints
- ✅ Use response_model for automatic docs
- ✅ Provide examples in schemas
- ✅ Document error responses

## Project Clover-Specific Patterns

### Webhook → Agent Flow

```python
@app.post("/webhooks/lark/events")
async def lark_webhook(
    event: LarkWebhookEvent,
    request: Request,
    background_tasks: BackgroundTasks
):
    """Lark webhook with signature verification"""
    await verify_lark_signature(request)
    
    if event.header["event_type"] == "url_verification":
        return {"challenge": event.event["challenge"]}
    
    # Process asynchronously
    background_tasks.add_task(process_lark_event, event)
    return {"status": "ok"}

async def process_lark_event(event: LarkWebhookEvent):
    """Process event and invoke agent"""
    if event.header["event_type"] == "im.message.receive_v1":
        # Extract message
        message_data = event.event["message"]
        content = json.loads(message_data["content"])
        
        # Get user info
        user_id = event.event["sender"]["sender_id"]["user_id"]
        user_info = await lark_client.get_user_info(user_id)
        
        # Invoke agent
        response = await agent_orchestrator.process(
            user_id=user_id,
            user_role=get_user_role(user_info["job_title"]),
            message=content["text"],
            chat_id=message_data["chat_id"]
        )
        
        # Send response
        await lark_client.send_message(
            message_data["chat_id"],
            response.agent_response
        )
```

### Document Ingestion Pipeline

```python
@app.post("/admin/documents/upload")
async def upload_document(
    file: UploadFile,
    system: str = Form(...),
    module: str = Form(...),
    version: str | None = Form(None),
    tags: list[str] = Form(default_factory=list),
    current_user: TokenData = Depends(get_current_admin)
):
    """Complete ingestion pipeline"""
    # Validate
    if not file.filename.endswith((".pdf", ".docx", ".pptx")):
        raise HTTPException(400, "Invalid file format")
    
    # Save file
    file_path = await save_file(file)
    
    # Create job
    metadata = DocumentUploadMetadata(
        system=system,
        module=module,
        version=version,
        tags=tags
    )
    job_id = await db.create_ingestion_job(
        filename=file.filename,
        metadata=metadata,
        created_by=current_user.user_id
    )
    
    # Trigger Celery task
    process_document_ingestion.delay(
        str(job_id),
        file_path,
        metadata.dict()
    )
    
    return {
        "job_id": job_id,
        "status": "pending",
        "estimated_duration": "2-5 minutes"
    }
```

## References

- FastAPI Documentation: https://fastapi.tiangolo.com/
- Pydantic Documentation: https://docs.pydantic.dev/
- Starlette Documentation: https://www.starlette.io/
- Project Clover SRS: Sections 5, 7, 11