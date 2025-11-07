"""
User Profiling Agent Node
Handles initial user profiling conversation to gather work context
"""
import logging
from typing import Dict, Any
import asyncio

from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate

from app.services.agent_state import AgentState
from app.services.data_models import UserProfileExtraction, ProfileQuestions, UserProfile
from app.services.prompt_loader import get_prompt
from app.services.lark_client import lark_client
from app.config import settings

logger = logging.getLogger(__name__)


class UserProfilingAgent:
    """
    Agent for extracting and managing user profile information
    Follows the metadata_extractor.py pattern for structured output
    """
    
    def __init__(self):
        try:
            self.client = ChatOpenAI(
                model=settings.OPENAI_MODEL_MINI,  # Use gpt-4o-mini for cost efficiency
                api_key=settings.OPENAI_API_KEY,
                temperature=0.3  # Lower temperature for consistent extraction
            )
            
            # Cache agents to avoid rebuilding
            self._extraction_agent = None
            self._questions_agent = None
            
            logger.info("UserProfilingAgent initialized successfully")
            
        except Exception as e:
            logger.error(f"Error initializing UserProfilingAgent: {e}")
            raise RuntimeError("Failed to initialize UserProfilingAgent") from e
    
    def _get_extraction_agent(self):
        """Get or build the profile extraction agent"""
        if self._extraction_agent is None:
            self._extraction_agent = self._build_extraction_agent()
            logger.info("Profile extraction agent cached")
        return self._extraction_agent
    
    def _get_questions_agent(self):
        """Get or build the questions generator agent"""
        if self._questions_agent is None:
            self._questions_agent = self._build_questions_agent()
            logger.info("Questions generator agent cached")
        return self._questions_agent
    
    def _build_extraction_agent(self):
        """Build agent for extracting profile information with structured output"""
        try:
            # Load system prompt
            system_prompt = get_prompt("user_profiling_agent_prompt")
            
            # Build prompt template
            prompt = ChatPromptTemplate.from_messages([
                ("system", system_prompt)
            ])
            
            # Bind structured output model
            agent_with_output = self.client.with_structured_output(UserProfileExtraction)
            
            # Chain prompt with agent
            return prompt | agent_with_output
            
        except Exception as e:
            logger.error(f"Error building extraction agent: {e}")
            raise
    
    def _build_questions_agent(self):
        """Build agent for generating profile questions with structured output"""
        try:
            # Load system prompt
            system_prompt = get_prompt("profile_questions_generator_prompt")
            
            # Build prompt template
            prompt = ChatPromptTemplate.from_messages([
                ("system", system_prompt)
            ])
            
            # Bind structured output model
            agent_with_output = self.client.with_structured_output(ProfileQuestions)
            
            # Chain prompt with agent
            return prompt | agent_with_output
            
        except Exception as e:
            logger.error(f"Error building questions agent: {e}")
            raise
    
    async def extract_profile_info(
        self,
        conversation_history: str,
        user_message: str
    ) -> UserProfileExtraction:
        """
        Extract profile information from user's message
        
        Args:
            conversation_history: Previous conversation context
            user_message: User's latest response
            
        Returns:
            UserProfileExtraction with extracted fields
        """
        try:
            agent = self._get_extraction_agent()
            
            response = await agent.ainvoke({
                "$conversation_history": conversation_history,
                "$user_message": user_message
            })
            
            logger.info(f"Extracted profile info: {response.model_dump()}")
            return response
            
        except Exception as e:
            logger.error(f"Error extracting profile info: {e}")
            # Return empty extraction on error
            return UserProfileExtraction()
    
    async def generate_profile_questions(
        self,
        current_profile: UserProfile
    ) -> ProfileQuestions:
        """
        Generate questions to complete missing profile information
        
        Args:
            current_profile: Current state of user profile
            
        Returns:
            ProfileQuestions with generated questions
        """
        try:
            agent = self._get_questions_agent()
            
            # Determine missing fields
            missing_fields = []
            if not current_profile.company:
                missing_fields.append("company")
            if not current_profile.role:
                missing_fields.append("role")
            if not current_profile.department:
                missing_fields.append("department")
            if not current_profile.handled_clients:
                missing_fields.append("handled_clients")
            
            response = await agent.ainvoke({
                "$current_profile": current_profile.get_context_summary(),
                "$missing_fields": ", ".join(missing_fields)
            })
            
            logger.info(f"Generated {len(response.questions)} questions for missing fields: {missing_fields}")
            return response
            
        except Exception as e:
            logger.error(f"Error generating questions: {e}")
            # Return default questions on error
            return ProfileQuestions(
                questions=["Which company are you with?"],
                missing_fields=["company", "role", "department"]
            )
    
    async def send_welcome_message(self, lark_user_id: str, message_id: str) -> bool:
        """
        Send welcome message to new user starting profiling
        
        Args:
            lark_user_id: Lark user ID
            message_id: Message ID to reply to
            
        Returns:
            Success status
        """
        try:
            welcome_text = """👋 Hi there! I'm Clover, your intelligent work assistant.

To help you better, I'd like to learn a bit about your work context. This will allow me to provide more relevant and personalized assistance.

**Let's start with the basics - which company are you with?**

_(e.g., Direc Business, Techignite, or another company)_"""
            
            await lark_client.send_text_message(
                receive_id=lark_user_id,
                content=welcome_text
            )
            
            logger.info(f"Sent welcome message to user {lark_user_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error sending welcome message: {e}")
            return False
    
    async def send_profile_question(
        self,
        lark_user_id: str,
        question: str,
        message_id: str
    ) -> bool:
        """
        Send a single profile question to user
        
        Args:
            lark_user_id: Lark user ID
            question: Question to ask
            message_id: Message ID to reply to
            
        Returns:
            Success status
        """
        try:
            await lark_client.send_text_message(
                receive_id=lark_user_id,
                content=question
            )
            
            logger.info(f"Sent profile question to user {lark_user_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error sending profile question: {e}")
            return False
    
    async def send_completion_message(
        self,
        lark_user_id: str,
        profile: UserProfile,
        message_id: str
    ) -> bool:
        """
        Send completion message after profile is complete
        
        Args:
            lark_user_id: Lark user ID
            profile: Completed user profile
            message_id: Message ID to reply to
            
        Returns:
            Success status
        """
        try:
            clients_str = ", ".join(profile.handled_clients) if profile.handled_clients else "None specified"
            
            completion_text = f"""✅ Perfect! Your profile is all set up.

**Here's what I know about you:**
- **Company:** {profile.company}
- **Role:** {profile.role}
- **Department:** {profile.department}
- **Clients:** {clients_str}

I'll use this context to provide more relevant answers to your questions. Feel free to ask me anything about your work, processes, or the clients you handle! 🚀"""
            
            await lark_client.send_text_message(
                receive_id=lark_user_id,
                content=completion_text
            )
            
            logger.info(f"Sent completion message to user {lark_user_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error sending completion message: {e}")
            return False


# Global profiling agent instance
profiling_agent = UserProfilingAgent()


def user_profiling_node(state: AgentState) -> AgentState:
    """
    Synchronous wrapper for user profiling node
    
    This node handles the user profiling conversation flow:
    1. Extract profile info from user's message
    2. Update profile state
    3. Check if profile is complete
    4. If incomplete, generate and send next question
    5. If complete, send completion message and proceed
    """
    return asyncio.run(user_profiling_node_async(state))


async def user_profiling_node_async(state: AgentState) -> AgentState:
    """
    Handle user profiling conversation
    
    Args:
        state: Current agent state
        
    Returns:
        Updated agent state
    """
    try:
        user_message = state["user_query"]
        lark_user_id = state["lark_user_id"]
        message_id = state["lark_message_id"]
        
        # Get or initialize user profile
        user_profile = state.get("user_profile")
        if user_profile is None:
            # First profiling message - send welcome
            user_profile = UserProfile(
                lark_user_id=lark_user_id,
                lark_user_name=state.get("lark_user_name", "User")
            )
            
            await profiling_agent.send_welcome_message(lark_user_id, message_id)
            
            state["user_profile"] = user_profile
            state["awaiting_profile_info"] = True
            state["next_action"] = "END"  # Wait for user response
            return state
        
        # Extract profile information from user's response
        conversation_history = "\n".join([
            f"{msg.type}: {msg.content}" 
            for msg in state.get("messages", [])[-5:]  # Last 5 messages
        ])
        
        extracted_info = await profiling_agent.extract_profile_info(
            conversation_history=conversation_history,
            user_message=user_message
        )
        
        # Update profile with extracted information
        if extracted_info.company:
            user_profile.company = extracted_info.company
        if extracted_info.role:
            user_profile.role = extracted_info.role
        if extracted_info.department:
            user_profile.department = extracted_info.department
        if extracted_info.handled_clients:
            user_profile.handled_clients.extend(extracted_info.handled_clients)
            # Remove duplicates
            user_profile.handled_clients = list(set(user_profile.handled_clients))
        if extracted_info.additional_info:
            user_profile.additional_info = extracted_info.additional_info
        
        # Check if profile is complete
        if user_profile.is_complete():
            user_profile.profile_completed = True
            
            # Send completion message
            await profiling_agent.send_completion_message(
                lark_user_id=lark_user_id,
                profile=user_profile,
                message_id=message_id
            )
            
            state["user_profile"] = user_profile
            state["profile_complete"] = True
            state["awaiting_profile_info"] = False
            state["next_action"] = "intent_parser"  # Proceed to normal flow
            
            logger.info(f"User profile completed for {lark_user_id}")
            
        else:
            # Generate next question for missing information
            questions_result = await profiling_agent.generate_profile_questions(user_profile)
            
            if questions_result.questions:
                next_question = questions_result.questions[0]
                
                await profiling_agent.send_profile_question(
                    lark_user_id=lark_user_id,
                    question=next_question,
                    message_id=message_id
                )
                
                state["user_profile"] = user_profile
                state["awaiting_profile_info"] = True
                state["next_action"] = "END"  # Wait for user response
            else:
                # No more questions but profile still incomplete - proceed anyway
                logger.warning(f"Profile incomplete but no questions generated for {lark_user_id}")
                state["user_profile"] = user_profile
                state["profile_complete"] = False
                state["next_action"] = "intent_parser"
        
        return state
        
    except Exception as e:
        logger.error(f"Error in user profiling node: {e}")
        state["error"] = str(e)
        state["next_action"] = "END"
        return state


if __name__ == "__main__":
    # Simple test run
    test_state = AgentState(
        user_query="I work at Techignite as a Developer in the Software department handling clients like Acme Corp.",
        lark_user_id="ou_7d8a6e6df7621556ce0d21922b676706ccs",
        lark_message_id="msg_456",
        lark_user_name="Test User"
    )
    
    updated_state = asyncio.run(user_profiling_node_async(test_state))
    print(updated_state)