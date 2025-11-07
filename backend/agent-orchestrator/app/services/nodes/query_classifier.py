"""
Query Classifier Node - DEPRECATED in v2.3.1+

This node is now deprecated and replaced by the unified supervisor_agent.
The supervisor_agent now handles both query classification AND routing in a single step.

Flow change:
- OLD: memory_loader → query_classifier → supervisor_agent (if complex) → agents
- NEW: memory_loader → supervisor_agent → agents (supervisor handles classification)

Reason for deprecation:
Having both a query_classifier AND supervisor_agent was confusing since both performed
routing decisions. The supervisor now handles:
1. Query type classification (9 types)
2. Routing decision (which agent to invoke)
3. Execution planning (for complex queries)
4. User guidance (Lark tasks creation)

This file is kept for reference only.
"""
import logging
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_core.prompts import ChatPromptTemplate

from app.config import settings
from app.services.prompt_loader import get_prompt
from app.services.data_models import QueryClassification
from app.services.agent_state import AgentState

logger = logging.getLogger(__name__)


def classify_query_node(state: AgentState) -> AgentState:
    """
    Classify user query into 9 types and determine routing

    Query Types:
    1. SIMPLE_GREETING → response_builder only
    2. SIMPLE_CONFIRMATION → context-dependent
    3. GENERAL_KNOWLEDGE → rag_retriever → response_builder
    4. CLIENT_SPECIFIC → rag_retriever → response_builder
    5. ISSUE_TRACKING → lark_mcp → rag_retriever → response_builder
    6. CODE_SEARCH → rag_retriever → response_builder
    7. TEST_GENERATION → lark_mcp → playwright_mcp → rag_retriever (supervised)
    8. CONVERSATION_SEARCH → conversation_search → response_builder
    9. COMPLEX_MULTI_STEP → supervisor_agent (multi-node routing)

    Args:
        state: Current agent state

    Returns:
        Updated state with query_classification and next_action
    """
    message_content = state["messages"][-1].content
    user_role = state.get("user_role", "fc")
    user_profile = state.get("user_profile")

    logger.info(f"Classifying query for {user_role}: '{message_content[:100]}...'")

    # Initialize metadata
    if "execution_metadata" not in state:
        state["execution_metadata"] = {}
    state["execution_metadata"]["query_classifier_executed"] = True

    try:
        # Initialize LLM with lower temperature for consistent classification
        llm = ChatOpenAI(
            model=settings.OPENAI_MODEL_MINI,  # Use mini for cost efficiency
            temperature=0,
            api_key=settings.OPENAI_API_KEY,
            base_url=settings.OPENAI_BASE_URL
        )

        # Extract user context from profile
        company = "Not specified"
        department = "Not specified"
        handled_clients = []
        recent_topics = []

        if user_profile:
            company = user_profile.company or "Not specified"
            department = user_profile.department or "Not specified"
            handled_clients = user_profile.handled_clients or []

        # Get recent topics from execution metadata (if available)
        if "recent_topics" in state.get("execution_metadata", {}):
            recent_topics = state["execution_metadata"]["recent_topics"]

        # Format the prompt with user context
        prompt_text = get_prompt(
            "query_classification_enhanced",
            user_role=user_role,
            company=company,
            department=department,
            handled_clients=", ".join(handled_clients) if handled_clients else "None",
            recent_topics=", ".join(recent_topics) if recent_topics else "None",
            user_query=message_content
        )

        # Build prompt template
        messages = [
            SystemMessage(content=prompt_text)
        ]

        prompt = ChatPromptTemplate.from_messages(messages)

        # Bind structured output
        classifier_with_structured_output = llm.with_structured_output(QueryClassification)

        # Chain and invoke
        chain = prompt | classifier_with_structured_output
        result = chain.invoke({})

        # Extract classification
        classification = result.model_dump()

        logger.info(
            f"Query classified as {classification['query_type']} "
            f"(confidence: {classification['confidence']:.2f})"
        )
        logger.debug(f"Reasoning: {classification['reasoning']}")
        logger.debug(f"Required nodes: {classification['required_nodes']}")

        # Store classification in state
        if "query_classification" not in state:
            state["query_classification"] = {}

        state["query_classification"] = classification
        state["intent"] = classification["query_type"]
        state["confidence"] = classification["confidence"]
        state["execution_metadata"]["classification_reasoning"] = classification["reasoning"]

        # Determine next action based on query type
        next_action_map = {
            "SIMPLE_GREETING": "response_builder",
            "SIMPLE_CONFIRMATION": "response_builder",  # Context-dependent
            "GENERAL_KNOWLEDGE": "rag_retriever",
            "CLIENT_SPECIFIC": "rag_retriever",
            "ISSUE_TRACKING": "lark_mcp",
            "CODE_SEARCH": "rag_retriever",
            "TEST_GENERATION": "supervisor_agent",  # Multi-step
            "CONVERSATION_SEARCH": "conversation_search",
            "COMPLEX_MULTI_STEP": "supervisor_agent"
        }

        state["next_action"] = next_action_map.get(
            classification["query_type"],
            "rag_retriever"  # Default to RAG
        )

        logger.info(f"Next action determined: {state['next_action']}")

    except Exception as e:
        logger.error(f"Error in query classification: {e}")

        # Fallback to safe default
        state["query_classification"] = {
            "query_type": "GENERAL_KNOWLEDGE",
            "confidence": 0.0,
            "required_nodes": ["rag_retriever", "response_builder"],
            "reasoning": f"Classification failed: {str(e)}"
        }
        state["intent"] = "GENERAL_KNOWLEDGE"
        state["next_action"] = "rag_retriever"
        state["confidence"] = 0.0
        state["error"] = f"Query classification error: {str(e)}"

        logger.warning("Falling back to GENERAL_KNOWLEDGE with RAG retrieval")

    return state


def route_from_classification(state: AgentState) -> str:
    """
    Router function for conditional edges based on classification

    Args:
        state: Agent state with query_classification

    Returns:
        Next node name
    """
    classification = state.get("query_classification", {})
    query_type = classification.get("query_type", "GENERAL_KNOWLEDGE")

    # Route based on query type
    route_map = {
        "SIMPLE_GREETING": "response_builder",
        "SIMPLE_CONFIRMATION": "response_builder",
        "GENERAL_KNOWLEDGE": "rag_retriever",
        "CLIENT_SPECIFIC": "rag_retriever",
        "ISSUE_TRACKING": "lark_mcp",
        "CODE_SEARCH": "rag_retriever",
        "TEST_GENERATION": "supervisor_agent",
        "CONVERSATION_SEARCH": "conversation_search",
        "COMPLEX_MULTI_STEP": "supervisor_agent"
    }

    next_node = route_map.get(query_type, "rag_retriever")
    logger.info(f"Routing {query_type} to {next_node}")

    return next_node
