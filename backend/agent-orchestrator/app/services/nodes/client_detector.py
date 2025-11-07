"""
Client Detector Node - Detects if client context is needed
"""
import logging
import json
from typing import Optional, Dict, Any
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_core.runnables import RunnableSerializable
from langchain_core.prompts import ChatPromptTemplate

from app.services.prompt_loader import get_prompt
from app.services.data_models import DetectedClientNeed
from app.config import settings
from app.services.agent_state import AgentState

logger = logging.getLogger(__name__)


# Common client keywords that might indicate client-specific queries
CLIENT_KEYWORDS = [
    "client", "customer", "company", "organization", "tenant",
    "specific", "their", "custom", "configuration"
]


def client_detector_node(state: AgentState) -> AgentState:
    """
    Detect if client context is needed and prompt user if necessary
    
    This node:
    1. Checks if client context is already set
    2. Analyzes query for workflow/client-specific indicators
    3. Prompts user to specify client if needed
    4. Extracts client name from user response
    
    Args:
        state: Current agent state
        
    Returns:
        Updated agent state with client context
    """
    logger.info("Executing client detector node")
    
    # Update execution metadata
    if "execution_metadata" not in state:
        state["execution_metadata"] = {}
    state["execution_metadata"]["client_detector_executed"] = True
    
    message_content = state["messages"][-1].content
    
    # Check if client context already exists and is confirmed
    if state.get("client_context") and state["client_context"].get("confirmed"):
        logger.info(f"Client context already confirmed: {state['client_context']['client_name']}")
        state["needs_client_clarification"] = False
        return state
    
    # Check if user is responding to a client clarification request
    if state.get("needs_client_clarification"):
        client_name = extract_client_name(message_content, state)
        if client_name:
            logger.info(f"Client name extracted from response: {client_name}")
            state["client_context"] = {
                "client_name": client_name,
                "detected": True,
                "confirmed": True,
                "source": "user_response"
            }
            state["needs_client_clarification"] = False
            # Continue to RAG with client filter
            state["next_action"] = "retrieve_docs"
            return state
        else:
            # User didn't provide clear client name
            logger.warning("Could not extract client name from user response")
            state["needs_client_clarification"] = True
            state["next_action"] = "request_client_clarification"
            return state
    
    # Detect if query is client/workflow-specific
    needs_client_context = detect_client_need(message_content, state)
    
    if needs_client_context:
        # Try to extract client name from the query
        detected_client = extract_client_name(message_content, state)
        
        if detected_client:
            logger.info(f"Client detected in query: {detected_client}")
            state["client_context"] = {
                "client_name": detected_client,
                "detected": True,
                "confirmed": False,  # Will be confirmed implicitly by continuing
                "source": "query_detection"
            }
            state["needs_client_clarification"] = False
            # Continue to RAG with client filter
            state["next_action"] = "retrieve_docs"
        else:
            logger.info("Client-specific query detected, but no client name found")
            state["needs_client_clarification"] = True
            state["next_action"] = "request_client_clarification"
    else:
        # Not client-specific, proceed normally
        logger.info("Query does not require client context")
        state["needs_client_clarification"] = False
        state["next_action"] = "retrieve_docs"
    
    return state


def build_client_detector_agent() -> RunnableSerializable:
    
    try:
        # Initialize LLM
        llm = ChatOpenAI(
            model=settings.OPENAI_MODEL_MINI,
            temperature=0,
            api_key=settings.OPENAI_API_KEY,
            base_url=settings.OPENAI_BASE_URL
        )
        
        # Load system prompt
        system_prompt = get_prompt("detect_client_prompt")
        
        # Build prompt template
        prompt = ChatPromptTemplate.from_messages(
            [
                SystemMessage(content=system_prompt)
            ]
        )
        
        # Bind structured output model
        agent_with_structured_output = llm.with_structured_output(DetectedClientNeed)
        
        # Chain the prompt with Agent with structured output
        client_detector_agent = prompt | agent_with_structured_output
        
        logger.info(f"Successfully Built Client Detector Agent.")
        
        return client_detector_agent
    except Exception as e:
        logger.error(f"Error building intent parser agent: {e}")
        raise e

def detect_client_need(message: str, state: AgentState) -> bool:
    """
    Detect if the query requires client-specific context
    
    Uses LLM to analyze if the question is about a specific client's
    workflow or configuration
    
    Args:
        message: User message
        state: Current agent state
        
    Returns:
        True if client context is needed
    """
    # Quick keyword check first
    message_lower = message.lower()
    has_client_keyword = any(keyword in message_lower for keyword in CLIENT_KEYWORDS)
    
    # If no client keywords and query is short/simple, skip LLM
    if not has_client_keyword and len(message.split()) < 10:
        return False
    
    try:
        
        # Initialize Client Detector Agent
        client_detector_agent = build_client_detector_agent()
        
        messages = [
            HumanMessage(content=f"User question: {message}")
        ]
        
        response = client_detector_agent.invoke(messages)
        result = response.model_dump()
        
        needs_client = result.get("needs_client", False)
        confidence = result.get("confidence", 0.0)
        
        logger.info(f"Client detection: {needs_client} (confidence: {confidence})")
        logger.info(f"Reasoning: {result.get('reasoning', 'N/A')}")
        
        # Only require client if confidence is high
        return needs_client and confidence >= 0.7
        
    except Exception as e:
        logger.error(f"Error detecting client need: {e}")
        # Fallback to keyword-based detection
        return has_client_keyword


def extract_client_name(message: str, state: AgentState) -> Optional[str]:
    """
    Extract client name from message
    
    Args:
        message: User message
        state: Current agent state
        
    Returns:
        Client name if detected, None otherwise
    """
    try:
        llm = ChatOpenAI(
            model=settings.OPENAI_MODEL_MINI,
            temperature=0,
            api_key=settings.OPENAI_API_KEY,
            base_url=settings.OPENAI_BASE_URL
        )
        
        system_prompt = """You are a client name extractor.

Extract the client/company name from the user's message.

Examples:
- "How does Acme Corp handle payroll?" → "Acme Corp"
- "Show me XYZ Company's configuration" → "XYZ Company"
- "The client is Contoso Ltd" → "Contoso Ltd"
- "For ABC Inc." → "ABC Inc"

If no clear client name is found, return null.

Respond ONLY with valid JSON:
{
    "client_name": "extracted name" or null,
    "confidence": 0.0-1.0
}"""
        
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=f"User message: {message}")
        ]
        
        response = llm.invoke(messages)
        result = json.loads(response.content)
        
        client_name = result.get("client_name")
        confidence = result.get("confidence", 0.0)
        
        # Only return if confidence is reasonable
        if client_name and confidence >= 0.6:
            logger.info(f"Extracted client name: {client_name} (confidence: {confidence})")
            return client_name
        
        return None
        
    except Exception as e:
        logger.error(f"Error extracting client name: {e}")
        return None
