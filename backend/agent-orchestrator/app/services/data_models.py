"""
Pydantic models for structured outputs from LLM agents
"""
from pydantic import BaseModel, Field
from typing import List, Optional, Literal
from datetime import datetime


class UserProfileExtraction(BaseModel):
    """
    Structured output model for extracting user profile information from conversation
    """
    company: Optional[str] = Field(
        None,
        description="User's company name. Must be one of: 'Direc Business', 'Techignite', or specify other company name"
    )
    role: Optional[str] = Field(
        None,
        description="User's job role or position (e.g., 'HR Manager', 'Developer', 'Consultant')"
    )
    department: Optional[str] = Field(
        None,
        description="User's department (e.g., 'Human Resources', 'Engineering', 'Finance')"
    )
    handled_clients: List[str] = Field(
        default_factory=list,
        description="List of clients the user handles or works with"
    )
    additional_info: Optional[str] = Field(
        None,
        description="Any additional relevant information about the user's work context"
    )


class UserProfile(BaseModel):
    """
    Complete user profile stored in Lark Base
    """
    lark_user_id: str = Field(..., description="Lark user ID")
    lark_user_name: str = Field(..., description="Lark display name")
    company: Optional[str] = Field(None, description="Company name")
    role: Optional[str] = Field(None, description="Job role")
    department: Optional[str] = Field(None, description="Department")
    handled_clients: List[str] = Field(default_factory=list, description="List of handled clients")
    additional_info: Optional[str] = Field(None, description="Additional context")
    profile_completed: bool = Field(False, description="Whether profile is complete")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    def is_complete(self) -> bool:
        """Check if profile has minimum required information"""
        return bool(
            self.company and 
            self.role and 
            self.department
        )
    
    def to_lark_base_record(self) -> dict:
        """Convert profile to Lark Base record format"""
        return {
            "fields": {
                "user_id": self.lark_user_id,
                "full_name": self.lark_user_name,
                "company": self.company or "",
                "role": self.role or "",
                "department": self.department or "",
                "handled_clients": self.handled_clients,
                "additional_info": self.additional_info or "",
                "profile_completed": self.profile_completed,
                "last_updated": self.updated_at.isoformat()
            }
        }
    
    @classmethod
    def from_lark_base_record(cls, record: dict, user_id: str, user_name: str) -> "UserProfile":
        """Create UserProfile from Lark Base record"""
        fields = record.get("fields", {})
        
        return cls(
            lark_user_id=user_id,
            lark_user_name=user_name,
            company=fields.get("company"),
            role=fields.get("role"),
            department=fields.get("department"),
            handled_clients=fields.get("handled_clients", []),
            additional_info=fields.get("additional_info"),
            profile_completed=fields.get("profile_completed", False),
            created_at=datetime.fromisoformat(fields.get("created_at", datetime.utcnow().isoformat())),
            updated_at=datetime.fromisoformat(fields.get("last_updated", datetime.utcnow().isoformat()))
        )
    
    def get_context_summary(self) -> str:
        """Generate a summary of user profile for agent context"""
        summary_parts = [
            f"User: {self.lark_user_name}",
            f"Company: {self.company or 'Not specified'}",
            f"Role: {self.role or 'Not specified'}",
            f"Department: {self.department or 'Not specified'}"
        ]
        
        if self.handled_clients:
            summary_parts.append(f"Handled Clients: {', '.join(self.handled_clients)}")
        
        if self.additional_info:
            summary_parts.append(f"Additional Info: {self.additional_info}")
        
        return "\n".join(summary_parts)


class ProfileQuestions(BaseModel):
    """
    Structured output for generating profile questions
    """
    questions: List[str] = Field(
        ...,
        description="List of questions to ask the user to complete their profile",
        min_items=1,
        max_items=5
    )
    missing_fields: List[str] = Field(
        ...,
        description="List of profile fields that are still missing"
    )
    suggested_order: List[str] = Field(
        default_factory=list,
        description="Suggested order to ask questions for better conversation flow"
    )

class ParsedIntent(BaseModel):
    
    intent: Literal[
        "create_issue",
        "search_conversations",
        "show_help",
        "fetch_issue",
        "general_query"
    ] = Field(
        ...,
        description="Identified Intent from user message"
    )
    entities: dict = Field(
        default_factory=dict,
        description="Extracted entities relevant to the intent"
    )
    confidence: float = Field(
        ...,
        description="Confidence score of the intent classification (0.00 to 1.00)"
    )
    reasoning: str = Field(
        ...,
        description="Brief explanation of how the intent was determined."
    )

class DetectedClientNeed(BaseModel):
    """
    Structured output for client context detection
    """
    needs_client: bool = Field(
        ...,
        description="Whether the user message requires client-specific context"
    )
    reasoning: str = Field(
        ...,
        description="Brief explanation of the decision"
    )
    confidence: float = Field(
        ...,
        description="Confidence score of the detection (0.00 to 1.00)"
    )


class QueryClassification(BaseModel):
    """
    Structured output for enhanced query classification (v2.3.0+)
    Routes queries based on 9 query types for optimal node execution
    """
    query_type: Literal[
        "SIMPLE_GREETING",
        "SIMPLE_CONFIRMATION",
        "GENERAL_KNOWLEDGE",
        "CLIENT_SPECIFIC",
        "ISSUE_TRACKING",
        "CODE_SEARCH",
        "TEST_GENERATION",
        "CONVERSATION_SEARCH",
        "COMPLEX_MULTI_STEP"
    ] = Field(
        ...,
        description="Classified query type determining routing strategy"
    )
    confidence: float = Field(
        ...,
        description="Confidence score of classification (0.00 to 1.00)",
        ge=0.0,
        le=1.0
    )
    required_nodes: List[str] = Field(
        ...,
        description="List of nodes to execute in order (e.g., ['lark_mcp', 'rag_retriever', 'response_builder'])"
    )
    reasoning: str = Field(
        ...,
        description="Brief explanation of classification and routing decision"
    )