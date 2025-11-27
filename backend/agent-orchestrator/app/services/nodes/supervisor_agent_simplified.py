"""
Simplified Supervisor Agent Node
Simple router that classifies intent and delegates to specialized agents
"""
import logging
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field

from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage

from app.config import settings
from app.services.agent_state import AgentState

logger = logging.getLogger(__name__)


class IntentClassification(BaseModel):
    """Structured output for intent classification"""
    intent: str = Field(
        description="Intent type: profiling, greeting, documentation_query, lark_operation, odoo_query, general_knowledge"
    )
    confidence: float = Field(
        description="Confidence score 0.0-1.0",
        ge=0.0,
        le=1.0
    )
    reasoning: str = Field(description="Brief explanation of classification")
    needs_rag: bool = Field(
        description="Whether RAG retrieval is needed",
        default=False
    )
    needs_lark_mcp: bool = Field(
        description="Whether Lark MCP operations are needed",
        default=False
    )
    needs_odoo: bool = Field(
        description="Whether Odoo documentation is needed",
        default=False
    )


async def classify_user_intent(
    user_message: str,
    user_profile: Optional[Any] = None,
    user_role: str = "fc"
) -> IntentClassification:
    """
    Classify user intent using structured output

    Args:
        user_message: User's message
        user_profile: User profile object
        user_role: User role (fc, developer, etc.)

    Returns:
        IntentClassification with routing decisions
    """
    # Build context from profile
    context_info = ""
    if user_profile:
        context_info = f"""
User Context:
- Company: {user_profile.company or 'Not specified'}
- Role: {user_profile.role or 'Not specified'}
- Handled Clients: {', '.join(user_profile.handled_clients) if user_profile.handled_clients else 'None'}
"""

    classification_prompt = f"""You are a routing assistant for Clover, an AI copilot for Direc Business Technologies.

Classify the user's intent and determine which specialized agents are needed.

{context_info}

User Role: {user_role}

INTENT TYPES:
- profiling: User needs to complete their profile (missing company, role, clients, solutions)
- greeting: Simple greetings (hi, hello, how are you, etc.)
- documentation_query: Questions about People Navee, SAP, or other system documentation
- lark_operation: Requests to read/update Lark Base, Lark Docs, Lark Sheets, or create Lark Tasks
- odoo_query: Questions about Odoo 17 framework or development
- general_knowledge: General questions not specific to company systems

ROUTING FLAGS:
- needs_rag: Set to true if user needs documentation from vector database
- needs_lark_mcp: Set to true if user wants Lark Base/Docs/Sheets operations
- needs_odoo: Set to true if user asks about Odoo

Analyze the query and provide classification with reasoning.
"""

    llm = ChatOpenAI(
        model=settings.OPENAI_MODEL_MINI,  # Use mini for classification
        temperature=0.1,
        api_key=settings.OPENAI_API_KEY,
        base_url=settings.OPENAI_BASE_URL
    ).with_structured_output(IntentClassification)

    messages = [
        SystemMessage(content=classification_prompt),
        HumanMessage(content=f"Classify this query:\n\n{user_message}")
    ]

    logger.info("Classifying user intent with structured output")
    classification = await llm.ainvoke(messages)

    logger.info(
        f"Intent: {classification.intent} "
        f"(confidence: {classification.confidence:.2f})"
    )
    logger.debug(f"Reasoning: {classification.reasoning}")
    logger.debug(
        f"Needs: RAG={classification.needs_rag}, "
        f"Lark={classification.needs_lark_mcp}, "
        f"Odoo={classification.needs_odoo}"
    )

    return classification


def determine_collection_name(query: str, user_profile: Optional[Any] = None) -> str:
    """
    Determine which ChromaDB collection to query based on query content
    
    Args:
        query: User query
        user_profile: User profile with department/solutions info
        
    Returns:
        Collection name to query
    """
    query_lower = query.lower()
    
    # Check for People Navee keywords
    pnx_keywords = ["people navee", "pnx", "peoplenavee", "payroll", "hr system", "employee", "leave", "attendance", "bulk upload"]
    if any(keyword in query_lower for keyword in pnx_keywords):
        logger.info("Routing to People Navee collection (pnx_collection)")
        return "pnx_collection"
    
    # Check for SAP keywords
    sap_keywords = ["sap", "sap b1", "business one", "general ledger", "accounts payable", "accounts receivable"]
    if any(keyword in query_lower for keyword in sap_keywords):
        logger.info("Routing to SAP collection (sap_collection)")
        return "sap_collection"
    
    # Check user profile department/solutions
    if user_profile:
        if hasattr(user_profile, 'department'):
            if user_profile.department and "people navee" in user_profile.department.lower():
                logger.info("Routing to People Navee collection based on user department")
                return "pnx_collection"
        
        if hasattr(user_profile, 'additional_info'):
            if user_profile.additional_info:
                profile_info_lower = str(user_profile.additional_info).lower()
                if "people navee" in profile_info_lower:
                    logger.info("Routing to People Navee collection based on user profile")
                    return "pnx_collection"
    
    # Default to main collection
    logger.info("Routing to default collection (clover_docs)")
    return "clover_docs"


async def call_rag_retriever_agent(
    state: AgentState,
    query: str
) -> List[Dict[str, Any]]:
    """
    Call RAG retriever agent for documentation search

    Args:
        state: Current agent state
        query: User query

    Returns:
        List of retrieved documents
    """
    from app.services.ingestion_client import ingestion_client

    logger.info("Calling RAG retriever agent")

    # Determine collection based on query content and user profile
    user_profile = state.get("user_profile")
    collection_name = determine_collection_name(query, user_profile)
    
    # Build metadata filter if client-specific filtering is needed
    # Note: Client filtering is optional and may be too restrictive
    filters = None
    if user_profile and hasattr(user_profile, 'handled_clients') and user_profile.handled_clients:
        client_name = user_profile.handled_clients[0]
        # Check if document has client-specific metadata (e.g., tags field)
        # Only apply filter if collection supports it
        if collection_name == "clover_docs":
            filters = {
                "client": client_name
            }
            logger.info(f"Applying metadata filter - client: {client_name}")
        else:
            logger.info(f"Skipping client filter for collection: {collection_name}")

    try:
        # Query ingestion service
        documents = await ingestion_client.query_documents(
            query=query,
            collection_name=collection_name,
            top_k=settings.RAG_TOP_K,
            filters=filters
        )

        logger.info(f"RAG retriever returned {len(documents)} documents from {collection_name}")

        return documents

    except Exception as e:
        logger.error(f"Error calling RAG retriever: {e}", exc_info=True)
        return []


async def call_lark_mcp_agent(
    state: AgentState,
    operation: str
) -> Dict[str, Any]:
    """
    Call Lark MCP agent for Lark Base/Docs operations

    Args:
        state: Current agent state
        operation: Operation description

    Returns:
        Operation result
    """

    logger.info(f"Calling Lark MCP agent for: {operation}")

    try:
        # Parse operation type from user message
        # For now, this is simplified - can be enhanced with structured extraction
        result = {
            "operation": operation,
            "status": "pending",
            "message": "Lark MCP integration in progress"
        }

        logger.info("Lark MCP operation queued")
        return result

    except Exception as e:
        logger.error(f"Error calling Lark MCP agent: {e}", exc_info=True)
        return {
            "operation": operation,
            "status": "error",
            "error": str(e)
        }


async def call_odoo_agent(
    state: AgentState,
    query: str
) -> List[Dict[str, Any]]:
    """
    Call Odoo agent for Odoo 17 documentation

    Args:
        state: Current agent state
        query: User query about Odoo

    Returns:
        List of Odoo documentation results
    """
    from app.services.ingestion_client import ingestion_client

    logger.info("Calling Odoo agent")

    try:
        # Query ingestion service with Odoo collection
        documents = await ingestion_client.query_documents(
            query=query,
            collection_name="odoo_collection",  # Odoo-specific collection
            top_k=5,
            filters=None
        )

        logger.info(f"Odoo agent returned {len(documents)} documents")

        return documents

    except Exception as e:
        logger.error(f"Error calling Odoo agent: {e}", exc_info=True)
        return []


async def synthesize_response(
    state: AgentState,
    classification: IntentClassification,
    retrieved_docs: List[Dict[str, Any]] = None
) -> str:
    """
    Synthesize final response from gathered context

    Args:
        state: Current agent state
        classification: Intent classification
        retrieved_docs: Retrieved documents (if any)

    Returns:
        Final response string
    """
    user_message = state["messages"][-1].content
    user_profile = state.get("user_profile")

    # For greetings, use simple template
    if classification.intent == "greeting":
        user_name = user_profile.user_name if user_profile else "there"
        return f"Hello {user_name}! How can I help you today?"

    # For queries with documentation, use RAG synthesis
    if retrieved_docs:
        logger.info("Synthesizing response with RAG context")

        # Build context from documents
        context_parts = []
        for i, doc in enumerate(retrieved_docs[:3], 1):  # Top 3 docs
            context_parts.append(
                f"[Document {i}]\n"
                f"Source: {doc.get('metadata', {}).get('source_filename', 'Unknown')}\n"
                f"Content: {doc.get('content', '')[:500]}...\n"
            )

        context = "\n".join(context_parts)

        synthesis_prompt = f"""You are Clover, an AI copilot for Direc Business Technologies.

Based on the following documentation, provide a helpful answer to the user's question.

DOCUMENTATION CONTEXT:
{context}

USER QUESTION:
{user_message}

Provide a clear, concise answer with citations to the source documents.
"""

        llm = ChatOpenAI(
            model=settings.OPENAI_MODEL,  # Use full model for synthesis
            temperature=0.3,
            api_key=settings.OPENAI_API_KEY,
            base_url=settings.OPENAI_BASE_URL
        )

        messages = [
            SystemMessage(content=synthesis_prompt),
            HumanMessage(content=user_message)
        ]

        response = await llm.ainvoke(messages)
        return response.content

    # Fallback for general knowledge
    logger.info("Synthesizing response without RAG context")

    fallback_prompt = f"""You are Clover, an AI copilot for Direc Business Technologies.

Answer the user's question in a helpful, professional manner.

USER QUESTION:
{user_message}
"""

    llm = ChatOpenAI(
        model=settings.OPENAI_MODEL_MINI,
        temperature=0.5,
        api_key=settings.OPENAI_API_KEY,
        base_url=settings.OPENAI_BASE_URL
    )

    response = await llm.ainvoke([HumanMessage(content=fallback_prompt)])
    return response.content


class ContextEvaluation(BaseModel):
    """Evaluation of whether gathered context is sufficient"""
    is_sufficient: bool = Field(
        description="Whether the gathered context is sufficient to answer the query"
    )
    missing_information: Optional[str] = Field(
        description="What information is still needed (if any)",
        default=None
    )
    should_call_rag: bool = Field(
        description="Should call RAG retriever again with refined query",
        default=False
    )
    should_call_lark: bool = Field(
        description="Should call Lark MCP for more context",
        default=False
    )
    should_call_odoo: bool = Field(
        description="Should call Odoo agent for more context",
        default=False
    )
    refined_query: Optional[str] = Field(
        description="Refined query for next iteration",
        default=None
    )


async def evaluate_context_sufficiency(
    user_message: str,
    retrieved_docs: List[Dict[str, Any]],
    lark_results: Optional[Dict[str, Any]],
    iteration: int
) -> ContextEvaluation:
    """
    Evaluate if gathered context is sufficient to answer user's query

    Args:
        user_message: Original user query
        retrieved_docs: Documents retrieved so far
        lark_results: Lark MCP results (if any)
        iteration: Current iteration number

    Returns:
        ContextEvaluation with decision on whether to iterate
    """
    # Limit iterations to prevent infinite loops
    if iteration >= 3:
        logger.warning(f"Reached max iterations ({iteration}), forcing completion")
        return ContextEvaluation(
            is_sufficient=True,
            missing_information=None
        )

    # Build context summary
    context_summary = f"""
Retrieved Documents: {len(retrieved_docs)}
Lark Results: {'Yes' if lark_results else 'No'}
"""

    if retrieved_docs:
        context_summary += "\nDocument Snippets:\n"
        for i, doc in enumerate(retrieved_docs[:3], 1):
            context_summary += f"- Doc {i}: {doc.get('content', '')[:200]}...\n"

    evaluation_prompt = f"""You are evaluating whether sufficient context has been gathered to answer a user's query.

USER QUERY:
{user_message}

GATHERED CONTEXT:
{context_summary}

ITERATION: {iteration + 1}/3

Evaluate if this context is sufficient to provide a comprehensive answer.
If not, specify what's missing and which agents should be called next.
"""

    llm = ChatOpenAI(
        model=settings.OPENAI_MODEL_MINI,
        temperature=0.1,
        api_key=settings.OPENAI_API_KEY,
        base_url=settings.OPENAI_BASE_URL
    ).with_structured_output(ContextEvaluation)

    messages = [
        SystemMessage(content=evaluation_prompt),
        HumanMessage(content="Evaluate context sufficiency")
    ]

    evaluation = await llm.ainvoke(messages)

    logger.info(
        f"Context evaluation (iteration {iteration}): "
        f"Sufficient={evaluation.is_sufficient}"
    )
    if not evaluation.is_sufficient:
        logger.info(f"Missing: {evaluation.missing_information}")

    return evaluation


async def supervisor_agent_node_simplified(state: AgentState) -> Dict[str, Any]:
    """
    Simplified Supervisor Agent - Router and Iterative Orchestrator

    Flow:
    1. Check if user is in profiling flow → route to profiling_agent
    2. Check if profiling needed (no profile/incomplete) → route to profiling_agent
    3. Classify user intent
    4. ITERATION LOOP (max 3 iterations):
       a. Call specialized agents based on needs
       b. Evaluate if context is sufficient
       c. If NO → refine query and call agents again
       d. If YES → break loop
    5. Synthesize final response from all gathered context
    6. Return to response_builder

    This allows the supervisor to call agents multiple times until
    it has sufficient context to answer the user's query.

    Args:
        state: Current agent state

    Returns:
        Updated state with final_response and routing decision
    """
    logger.info("=== Simplified Supervisor Agent (Iterative) ===")

    try:
        # Get user message and profile
        user_message = state["messages"][-1].content if state["messages"] else ""
        user_profile = state.get("user_profile")
        user_role = state.get("user_role", "fc")

        logger.info(f"Processing query from {user_role}: {user_message[:100]}...")

        # Step 1: Check if user is currently in profiling flow
        awaiting_profile_info = state.get("awaiting_profile_info", False)
        profiling_step = state.get("profiling_step")
        
        if awaiting_profile_info or (profiling_step and profiling_step != "complete"):
            logger.info(f"User is in profiling flow (step: {profiling_step}), routing to profiling_agent")
            return {
                "intent": "profiling",
                "next_action": "profiling_agent",
                "confidence": 1.0
            }

        # Step 2: Check if profiling needed (no profile or incomplete)
        if not user_profile or not user_profile.profile_completed:
            logger.info("User profile incomplete - routing to profiling_agent")
            return {
                "intent": "profiling",
                "next_action": "profiling_agent",
                "confidence": 1.0
            }

        # Step 3: Classify intent
        classification = await classify_user_intent(
            user_message=user_message,
            user_profile=user_profile,
            user_role=user_role
        )

        # Store classification in state
        state["intent"] = classification.intent
        state["confidence"] = classification.confidence

        # Step 4: Handle simple greetings directly (no iteration needed)
        if classification.intent == "greeting":
            logger.info("Simple greeting - generating direct response")
            response = await synthesize_response(state, classification)

            return {
                "intent": classification.intent,
                "confidence": classification.confidence,
                "final_response": response,
                "next_action": "response_builder"
            }

        # Step 5: ITERATION LOOP - Call agents until context is sufficient
        retrieved_docs = []
        lark_results = None
        current_query = user_message
        max_iterations = 3

        for iteration in range(max_iterations):
            logger.info(f"=== Iteration {iteration + 1}/{max_iterations} ===")

            # Determine which agents to call based on classification (first iteration)
            # or evaluation (subsequent iterations)
            if iteration == 0:
                # First iteration - use initial classification
                needs_rag = classification.needs_rag
                needs_lark = classification.needs_lark_mcp
                needs_odoo = classification.needs_odoo
            else:
                # Subsequent iterations - use evaluation feedback
                needs_rag = evaluation.should_call_rag
                needs_lark = evaluation.should_call_lark
                needs_odoo = evaluation.should_call_odoo
                if evaluation.refined_query:
                    current_query = evaluation.refined_query
                    logger.info(f"Using refined query: {current_query}")

            # Call specialized agents
            if needs_rag:
                logger.info(f"Calling RAG retriever agent (iteration {iteration + 1})")
                rag_docs = await call_rag_retriever_agent(state, current_query)
                retrieved_docs.extend(rag_docs)
                logger.info(f"Retrieved {len(rag_docs)} documents")

            if needs_odoo:
                logger.info(f"Calling Odoo agent (iteration {iteration + 1})")
                odoo_docs = await call_odoo_agent(state, current_query)
                retrieved_docs.extend(odoo_docs)
                logger.info(f"Retrieved {len(odoo_docs)} Odoo documents")

            if needs_lark:
                logger.info(f"Calling Lark MCP agent (iteration {iteration + 1})")
                lark_results = await call_lark_mcp_agent(state, current_query)
                state["lark_mcp_results"] = lark_results

            # Evaluate if context is sufficient
            evaluation = await evaluate_context_sufficiency(
                user_message=user_message,
                retrieved_docs=retrieved_docs,
                lark_results=lark_results,
                iteration=iteration
            )

            if evaluation.is_sufficient:
                logger.info(
                    f"Context sufficient after {iteration + 1} iteration(s), "
                    "proceeding to synthesis"
                )
                break
            else:
                logger.info(
                    f"Context insufficient, continuing iteration "
                    f"(missing: {evaluation.missing_information})"
                )

        # Step 6: Synthesize final response from all gathered context
        logger.info(
            f"Synthesizing final response with {len(retrieved_docs)} documents"
        )
        final_response = await synthesize_response(
            state,
            classification,
            retrieved_docs
        )

        logger.info(f"Supervisor completed - response length: {len(final_response)}")

        return {
            "intent": classification.intent,
            "confidence": classification.confidence,
            "retrieved_docs": retrieved_docs,
            "lark_mcp_results": lark_results,
            "final_response": final_response,
            "next_action": "response_builder",
            "execution_metadata": {
                **state.get("execution_metadata", {}),
                "iterations_used": iteration + 1,
                "total_docs_retrieved": len(retrieved_docs)
            }
        }

    except Exception as e:
        logger.error(f"Error in supervisor agent: {e}", exc_info=True)

        return {
            "intent": "error",
            "confidence": 0.0,
            "error": str(e),
            "final_response": "I encountered an error processing your request. Please try again.",
            "next_action": "response_builder"
        }


# Routing function
def route_from_supervisor_simplified(state: AgentState) -> str:
    """
    Route from supervisor to next node

    Args:
        state: Current agent state

    Returns:
        Next node name
    """
    next_action = state.get("next_action", "response_builder")

    if next_action == "profiling_agent":
        return "profiling_agent"
    else:
        return "response_builder"
