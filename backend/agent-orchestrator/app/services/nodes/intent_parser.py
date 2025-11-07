"""
Intent Parser Node - Analyzes user message and determines routing
"""
import logging
import json
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableSerializable

from app.config import settings
from app.services.prompt_loader import get_prompt
from app.services.data_models import ParsedIntent
from app.services.agent_state import AgentState

logger = logging.getLogger(__name__)

def build_intent_parser_agent(user_message: str) -> RunnableSerializable:
    
    try:
        # Initialize LLM
        llm = ChatOpenAI(
            model=settings.OPENAI_MODEL_MINI,
            temperature=0,
            api_key=settings.OPENAI_API_KEY,
            base_url=settings.OPENAI_BASE_URL
        )
        
        # Load system prompt
        system_prompt = get_prompt("parse_intent_prompt")
        
        # Build prompt template
        prompt =  ChatPromptTemplate.from_messages(
            [
                SystemMessage(content=system_prompt),
                HumanMessage(content=f"User message: {user_message}")
            ]
        )
        
        # Bind structured output model
        agent_with_structured_output = llm.with_structured_output(ParsedIntent)
        
        # Chain the prompt with Agent with structured output
        intent_parser_agent = prompt | agent_with_structured_output
        
        logger.info(f"Successfully Built Intent Parser Agent.")
        
        return intent_parser_agent
    except Exception as e:
        logger.error(f"Error building intent parser agent: {e}")
        raise e

def parse_intent_node(state: AgentState) -> AgentState:
    """
    Parse user message and extract intent, entities, and context
    
    Handles:
    - Slash commands (/issue, /search, /help)
    - Natural language queries
    - Context extraction (issue IDs, keywords)
    - Role-based intent classification
    
    Args:
        state: Current agent state
        
    Returns:
        Updated agent state with intent and next_action
    """
    message_content = state["messages"][-1].content
    user_role = state["user_role"]
    
    logger.info(f"Parsing intent for {user_role}: '{message_content[:100]}...'")
    
    # Initialize metadata
    if "execution_metadata" not in state:
        state["execution_metadata"] = {}
    state["execution_metadata"]["intent_parser_executed"] = True
    
    # Fast path: Slash command detection
    if message_content.startswith("/issue "):
        logger.info("Detected /issue slash command")
        issue_id = message_content.split(" ", 1)[1].strip()
        state["next_action"] = "fetch_issue"
        state["intent"] = "fetch_issue"
        state["entities"] = {"issue_id": issue_id}
        state["confidence"] = 1.0
        return state
    
    if message_content.startswith("/search "):
        logger.info("Detected /search slash command")
        search_query = message_content.split(" ", 1)[1].strip()
        state["next_action"] = "search_conversations"
        state["intent"] = "search_conversations"
        state["entities"] = {"search_query": search_query}
        state["confidence"] = 1.0
        return state
    
    if message_content.startswith("/help"):
        logger.info("Detected /help slash command")
        state["next_action"] = "show_help"
        state["intent"] = "show_help"
        state["entities"] = {}
        state["confidence"] = 1.0
        return state
    
    # Natural language classification using LLM
    try:
        
        # Build the Intent Parser Agent
        intent_parser_agent = build_intent_parser_agent(user_message=message_content)
        
        # Build role-specific prompt
        role_intents = {
            "fc": [
                "configuration: Questions about system setup, configuration, or documentation",
                "issue: Questions about a specific issue or problem",
                "general: General conversation or clarification"
            ],
            "developer": [
                "code: Questions about code implementation, debugging, or architecture",
                "configuration: Questions about system configuration or documentation",
                "issue: Questions about a specific issue or problem",
                "general: General conversation or clarification"
            ]
        }
        
        intents_text = "\n".join(
            f"- {intent}" for intent in role_intents.get(user_role, role_intents["fc"])
        )
        
        response = intent_parser_agent.invoke(
            {
                "$intents_text": intents_text,
                "$user_role": user_role
            }
        )
        result = response.model_dump()
        
        logger.info(f"Intent classified: {result['intent']} (confidence: {result['confidence']})")
        
        # Map intent to action
        intent_map = {
            "configuration": "retrieve_docs",
            "code": "retrieve_docs",  # Still use RAG for code questions
            "issue": "fetch_issue",
            "general_query": "respond",
        }
        
        state["intent"] = result["intent"]
        state["next_action"] = intent_map.get(result["intent"], "respond")
        state["entities"] = result.get("entities", {})
        state["confidence"] = result.get("confidence", 0.0)
        state["execution_metadata"]["intent_reasoning"] = result.get("reasoning", "")
        
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse LLM response as JSON: {e}")
        logger.error(f"Response content: {response.content}")
        # Fallback to general intent
        state["intent"] = "general"
        state["next_action"] = "retrieve_docs"  # Default to RAG retrieval
        state["entities"] = {}
        state["confidence"] = 0.5
        state["error"] = "Intent classification produced invalid JSON"
        
    except Exception as e:
        logger.error(f"Error in intent classification: {e}")
        # Fallback to safe default
        state["intent"] = "general"
        state["next_action"] = "retrieve_docs"
        state["entities"] = {}
        state["confidence"] = 0.0
        state["error"] = f"Intent classification error: {str(e)}"
    
    return state
