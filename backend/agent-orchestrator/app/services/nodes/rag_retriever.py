"""
RAG Retriever Node - Retrieves relevant documentation with user profile filtering
"""
import logging
from typing import Dict, Any, List, Optional

from app.config import settings
from app.services.agent_state import AgentState
from app.services.ingestion_client import ingestion_client
from app.services.data_models import UserProfile

logger = logging.getLogger(__name__)


def _should_apply_profile_filter(query: str, user_profile: Optional[UserProfile]) -> bool:
    """
    Determine if profile-based filtering should be applied
    
    Some queries are general and shouldn't be filtered by user profile.
    This function uses heuristics to detect when filtering is appropriate.
    
    Args:
        query: User's query
        user_profile: User's profile from Lark Base
        
    Returns:
        True if profile filtering should be applied
    """
    if not user_profile or not user_profile.is_complete():
        return False
    
    # Keywords that suggest general queries (shouldn't filter)
    general_keywords = [
        "what is", "explain", "how to", "tutorial", "guide",
        "documentation", "example", "definition", "meaning",
        "overview", "introduction", "getting started"
    ]
    
    query_lower = query.lower()
    
    # Don't filter if query contains general keywords
    if any(keyword in query_lower for keyword in general_keywords):
        logger.info("Query appears to be general, skipping profile filter")
        return False
    
    # Keywords that suggest client-specific queries (should filter)
    specific_keywords = [
        "client", "issue", "error", "problem", "ticket",
        "bug", "feature", "request", "deployment", "production",
        "system", "module", "version"
    ]
    
    # Apply filter if query contains specific keywords
    if any(keyword in query_lower for keyword in specific_keywords):
        logger.info("Query appears to be client-specific, applying profile filter")
        return True
    
    # Default: apply profile filter for most queries
    logger.info("Applying profile filter by default")
    return True


def _build_profile_filters(user_profile: UserProfile, apply_filter: bool) -> Dict[str, Any]:
    """
    Build metadata filters based on user profile
    
    Args:
        user_profile: User's profile from Lark Base
        apply_filter: Whether to apply profile-based filtering
        
    Returns:
        Dictionary of filters for ingestion service
    """
    filters = {}
    
    if not apply_filter or not user_profile or not user_profile.is_complete():
        return filters
    
    # Filter by handled clients (primary filter)
    if user_profile.handled_clients:
        filters["client"] = user_profile.handled_clients
        logger.info(f"Applying client filter: {user_profile.handled_clients}")
    
    # Add company context (for cross-company queries)
    if user_profile.company:
        filters["company"] = user_profile.company
        logger.info(f"Adding company context: {user_profile.company}")
    
    # Add department context (optional, for department-specific docs)
    if user_profile.department:
        filters["department"] = user_profile.department
        logger.info(f"Adding department context: {user_profile.department}")
    
    return filters


async def rag_retriever_node(state: AgentState) -> AgentState:
    """
    Retrieve relevant documentation using RAG with user profile filtering
    
    Features:
    - Queries ingestion-query-service
    - User profile-based filtering (company, department, handled_clients)
    - Intelligent filter detection (general vs specific queries)
    - Metadata filtering (system, module, version)
    - Score-based filtering
    - Citation tracking
    
    Args:
        state: Current agent state
        
    Returns:
        Updated agent state with retrieved_docs
    """
    logger.info("Executing RAG retriever node")
    
    # Update execution metadata
    if "execution_metadata" not in state:
        state["execution_metadata"] = {}
    state["execution_metadata"]["rag_retriever_executed"] = True
    
    # Get query from last message
    query = state["messages"][-1].content
    
    # Get user profile from state
    user_profile = state.get("user_profile")
    
    # Determine if we should apply profile filtering
    apply_profile_filter = _should_apply_profile_filter(query, user_profile)
    
    # Build filters from user profile
    filters = _build_profile_filters(user_profile, apply_profile_filter)
    
    # Add filters from issue context (these override profile filters)
    issue_context = state.get("issue_context")
    if issue_context:
        if issue_context.get("system"):
            filters["system"] = issue_context["system"]
        if issue_context.get("module"):
            filters["module"] = issue_context["module"]
        if issue_context.get("version"):
            filters["version"] = issue_context["version"]
        logger.info(f"Applying filters from issue context: {filters}")
    
    # Track profile usage in metadata
    if user_profile:
        state["execution_metadata"]["rag_user_profile"] = {
            "company": user_profile.company,
            "department": user_profile.department,
            "handled_clients": user_profile.handled_clients,
            "filter_applied": apply_profile_filter
        }
    
    try:
        # Query the ingestion service (now properly awaited)
        documents = await ingestion_client.query_documents(
            query=query,
            top_k=settings.RAG_TOP_K,
            filters=filters if filters else None
        )
        
        if documents:
            logger.info(f"Retrieved {len(documents)} documents from RAG")
            
            # Store documents in state
            if "retrieved_docs" not in state:
                state["retrieved_docs"] = []
            
            # Add new documents (avoid duplicates)
            existing_ids = {doc.get("id") for doc in state["retrieved_docs"]}
            new_docs = [
                doc for doc in documents
                if doc.get("id") not in existing_ids
            ]
            
            state["retrieved_docs"].extend(new_docs)
            state["execution_metadata"]["rag_docs_count"] = len(new_docs)
            
            logger.info(f"Added {len(new_docs)} new documents to state")
        else:
            logger.warning("No documents retrieved from RAG")
            state["execution_metadata"]["rag_docs_count"] = 0
        
        # Set next action to respond
        state["next_action"] = "respond"
        
    except Exception as e:
        logger.error(f"RAG retrieval failed: {e}")
        state["error"] = f"Document retrieval error: {str(e)}"
        state["execution_metadata"]["rag_error"] = str(e)
        
        # Continue to respond even if RAG fails
        state["next_action"] = "respond"
        
        # Ensure retrieved_docs is initialized
        if "retrieved_docs" not in state:
            state["retrieved_docs"] = []
    
    return state


def format_document_for_context(doc: Dict[str, Any], include_client: bool = True) -> str:
    """
    Format a retrieved document for use in LLM context
    
    Args:
        doc: Document dictionary with text and metadata
        include_client: Whether to include client information
        
    Returns:
        Formatted string for LLM context
    """
    metadata = doc.get("metadata", {})
    
    # Build metadata string
    meta_parts = []
    if metadata.get("filename"):
        meta_parts.append(f"Source: {metadata['filename']}")
    if metadata.get("system"):
        meta_parts.append(f"System: {metadata['system']}")
    if metadata.get("module"):
        meta_parts.append(f"Module: {metadata['module']}")
    if include_client and metadata.get("client"):
        meta_parts.append(f"Client: {metadata['client']}")
    if metadata.get("company"):
        meta_parts.append(f"Company: {metadata['company']}")
    
    meta_str = " | ".join(meta_parts) if meta_parts else "Unknown source"
    
    # Format document
    return f"""[{meta_str}]
{doc.get('text', doc.get('content', ''))}
---
"""


def build_rag_context(
    documents: List[Dict[str, Any]], 
    max_length: int = 4000,
    user_profile: Optional[UserProfile] = None
) -> str:
    """
    Build RAG context string from retrieved documents
    
    Args:
        documents: List of retrieved documents
        max_length: Maximum character length for context
        user_profile: Optional user profile for context header
        
    Returns:
        Formatted context string
    """
    if not documents:
        return ""
    
    context_parts = []
    
    # Add user profile context if available
    if user_profile and user_profile.is_complete():
        profile_summary = user_profile.get_context_summary()
        context_parts.append(f"\n\n### User Context:\n{profile_summary}\n")
    
    context_parts.append("\n\n### Retrieved Documentation:\n\n")
    current_length = sum(len(p) for p in context_parts)
    
    for i, doc in enumerate(documents, 1):
        doc_str = format_document_for_context(doc)
        
        # Check if adding this doc would exceed max length
        if current_length + len(doc_str) > max_length:
            remaining = len(documents) - i + 1
            context_parts.append(f"\n... and {remaining} more documents\n")
            break
        
        context_parts.append(doc_str)
        current_length += len(doc_str)
    
    return "".join(context_parts)


def get_profile_context_for_llm(user_profile: Optional[UserProfile]) -> str:
    """
    Get user profile context formatted for LLM prompt
    
    Args:
        user_profile: User's profile from Lark Base
        
    Returns:
        Formatted profile context string
    """
    if not user_profile or not user_profile.is_complete():
        return ""
    
    context_parts = ["\n### User Profile:"]
    
    if user_profile.company:
        context_parts.append(f"Company: {user_profile.company}")
    
    if user_profile.role:
        context_parts.append(f"Role: {user_profile.role}")
    
    if user_profile.department:
        context_parts.append(f"Department: {user_profile.department}")
    
    if user_profile.handled_clients:
        clients_str = ", ".join(user_profile.handled_clients)
        context_parts.append(f"Handled Clients: {clients_str}")
    
    if user_profile.additional_info:
        context_parts.append(f"Additional Info: {user_profile.additional_info}")
    
    return "\n".join(context_parts) + "\n"


if __name__ == "__main__":
    # Test RAG Retriever
    import asyncio
    
    async def test_rag_retriever():
        test_state = AgentState(messages=[{"content": "How to resolve client deployment issues?"}])
        test_state["user_profile"] = UserProfile(
            company="TechCorp",
            department="Engineering",
            handled_clients=["ClientA", "ClientB"],
            role="DevOps Engineer"
        )
        
        updated_state = await rag_retriever_node(test_state)
        print("Retrieved Documents:", updated_state.get("retrieved_docs"))