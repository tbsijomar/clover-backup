"""
Updated Conversational User Profiling Node
Handles step-by-step user profiling with correct questions and Redis session memory
"""
import logging
import asyncio
from typing import Dict, Any

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage

from app.config import settings
from app.services.agent_state import AgentState
from app.services.data_models import UserProfile
from app.services.lark_client import lark_client
from app.services.lark_card_builder import build_profile_summary_card
from app.services.profile_service import profile_service
from app.services.conversation_service import get_conversation_service
from app.services.redis_conversation_service import redis_conversation_service

logger = logging.getLogger(__name__)


# Profiling step definitions
PROFILING_STEPS = {
    "company": {
        "question": (
            "Let's start with the basics - **which company are you with?**\n"
            "_(e.g., Direc Business, Techignite, or another company)_"
        ),
        "next": "role"
    },
    "role": {
        "question": (
            "What's your role?\n"
            "_(e.g., Functional Consultant, R&D Technical Consultant, "
            "HRS Technical Consultant, QA Tester, System Analyst)_"
        ),
        "next": "solutions"
    },
    "solutions": {
        "question": (
            "Which **Direc Business Technologies Solutions** do you currently support?\n"
            "_(e.g., People Navee, SAP, Direc Apps, Lark, etc. - "
            "separate multiple with commas)_"
        ),
        "next_fn": lambda responses: (
            "clients" if _is_fc_role(responses.get("role", "")) else "summary"
        )
    },
    "clients": {
        "question": (
            "Which clients do you currently handle?\n"
            "_(e.g., BSFIL, Mamasitas, Xentro, etc. - "
            "separate multiple with commas)_"
        ),
        "next": "summary"
    },
    "summary": {
        "question": None,  # No question - show AI-generated summary
        "next": "confirm"
    },
    "confirm": {
        "question": "Is this information correct? (Reply 'yes' to confirm or 'no' to restart)",
        "next": "complete"
    }
}


def _is_fc_role(role: str) -> bool:
    """Check if role is Functional Consultant"""
    role_lower = role.lower()
    return (
        "functional consultant" in role_lower or
        "fc" in role_lower or
        role_lower.strip() == "fc"
    )


async def generate_profile_summary_with_gpt4o_mini(
    profiling_responses: Dict[str, str]
) -> str:
    """
    Generate human-readable profile summary using gpt-4o-mini

    Args:
        profiling_responses: Dictionary of profiling responses

    Returns:
        Formatted summary string
    """
    logger.info("Generating profile summary with gpt-4o-mini")

    # Build summary input
    summary_input = f"""
Company: {profiling_responses.get('company', 'Not specified')}
Role: {profiling_responses.get('role', 'Not specified')}
Solutions Supported: {profiling_responses.get('solutions', 'Not specified')}
Handled Clients: {profiling_responses.get('clients', 'N/A')}
"""

    summary_prompt = f"""Generate a clear, professional summary of this user profile:

{summary_input}

Format it as bullet points for easy reading. Be concise but complete.
"""

    llm = ChatOpenAI(
        model=settings.OPENAI_MODEL_MINI,  # gpt-4o-mini
        temperature=0.3,
        api_key=settings.OPENAI_API_KEY,
        base_url=settings.OPENAI_BASE_URL
    )

    messages = [HumanMessage(content=summary_prompt)]
    response = await llm.ainvoke(messages)

    summary = response.content
    logger.info(f"Generated summary: {summary[:200]}...")

    return summary


async def user_profiling_updated_async(state: AgentState) -> AgentState:
    """
    Handle conversational user profiling with Redis session memory

    Profiling Steps:
    1. company - Which company are you with?
    2. role - What's your role?
    3. solutions - Which Direc Business Technologies Solutions do you support?
    4. clients - Which clients do you handle? (FC only)
    5. summary - Show AI-generated summary with gpt-4o-mini
    6. confirm - Confirm or restart
    7. complete - Save to PostgreSQL and end profiling

    All responses are stored in Redis session memory during the flow.

    Args:
        state: Current agent state

    Returns:
        Updated agent state
    """
    try:
        # Extract message and user info
        messages = state.get("messages", [])
        if not messages:
            logger.error("No messages in state")
            state["error"] = "No messages in state"
            state["next_action"] = "END"
            return state

        user_message = messages[-1].content.strip()
        user_id = state["user_id"]
        lark_chat_id = state.get("lark_chat_id", "")
        conversation_id = state.get("conversation_id", user_id)

        # Get current profiling step from state
        profiling_step = state.get("profiling_step", "company")
        logger.info(
            f"Profiling step: {profiling_step}, "
            f"User message: '{user_message[:50]}...'"
        )

        # Load profiling responses from Redis session memory
        profiling_responses = await redis_conversation_service.get_profiling_state(
            conversation_id
        )

        logger.info(f"Loaded profiling responses: {profiling_responses}")

        # Ensure awaiting_profile_info is True during profiling
        state["awaiting_profile_info"] = True

        # Process user response based on current step
        if profiling_step == "company":
            # Store company in Redis
            await redis_conversation_service.save_profiling_response(
                conversation_id,
                "company",
                user_message
            )

            # Move to next step
            state["profiling_step"] = "role"
            state["awaiting_profile_info"] = True

            # Ask next question
            next_question = PROFILING_STEPS["role"]["question"]
            if lark_chat_id:  # Only send if we have a valid chat_id
                await lark_client.send_text_message(
                    receive_id=lark_chat_id,
                    content=(
                        f"Great! You're with **{user_message}**.\n\n"
                        f"{next_question}"
                    ),
                    receive_id_type="chat_id"
                )
            logger.info("Company stored, asked for role")

        elif profiling_step == "role":
            # Store role in Redis
            await redis_conversation_service.save_profiling_response(
                conversation_id,
                "role",
                user_message
            )

            # Move to next step
            state["profiling_step"] = "solutions"
            state["awaiting_profile_info"] = True

            # Ask next question
            next_question = PROFILING_STEPS["solutions"]["question"]
            if lark_chat_id:  # Only send if we have a valid chat_id
                await lark_client.send_text_message(
                    receive_id=lark_chat_id,
                    content=(
                        f"Got it! You're a **{user_message}**.\n\n"
                        f"{next_question}"
                    ),
                    receive_id_type="chat_id"
                )
            logger.info("Role stored, asked for solutions")

        elif profiling_step == "solutions":
            # Store solutions in Redis
            await redis_conversation_service.save_profiling_response(
                conversation_id,
                "solutions",
                user_message
            )

            # Reload responses to check role
            profiling_responses = await redis_conversation_service.get_profiling_state(
                conversation_id
            )

            # Determine next step based on role
            is_fc = _is_fc_role(profiling_responses.get("role", ""))

            if is_fc:
                # FC - ask for clients
                state["profiling_step"] = "clients"
                state["awaiting_profile_info"] = True

                next_question = PROFILING_STEPS["clients"]["question"]
                if lark_chat_id:
                    await lark_client.send_text_message(
                        receive_id=lark_chat_id,
                        content=(
                            f"Excellent! You support: **{user_message}**.\n\n"
                            f"{next_question}"
                        ),
                        receive_id_type="chat_id"
                    )
                logger.info("Solutions stored, asked for clients (FC)")
            else:
                # Non-FC - skip to summary
                state["profiling_step"] = "summary"
                state["awaiting_profile_info"] = True

                if lark_chat_id:
                    await lark_client.send_text_message(
                        receive_id=lark_chat_id,
                        content=f"Excellent! You support: **{user_message}**.",
                        receive_id_type="chat_id"
                    )

                # Generate and show summary
                summary = await generate_profile_summary_with_gpt4o_mini(
                    profiling_responses
                )

                summary_card = build_profile_summary_card({
                    "company": profiling_responses.get("company"),
                    "role": profiling_responses.get("role"),
                    "solutions": profiling_responses.get("solutions"),
                    "clients": None,  # Non-FC
                    "summary": summary
                })

                await lark_client.send_card_message(
                    receive_id=lark_chat_id,
                    card_content=summary_card,
                    receive_id_type="chat_id"
                )

                # Move to confirm step
                state["profiling_step"] = "confirm"

                logger.info("Solutions stored, showed summary (non-FC)")

        elif profiling_step == "clients":
            # Store clients in Redis (parse comma-separated list)
            clients = [c.strip() for c in user_message.split(",")]
            await redis_conversation_service.save_profiling_response(
                conversation_id,
                "clients",
                clients
            )

            # Move to summary step
            state["profiling_step"] = "summary"
            state["awaiting_profile_info"] = True

            await lark_client.send_text_message(
                receive_id=lark_chat_id,
                content=f"Perfect! You handle: **{', '.join(clients)}**.",
                receive_id_type="chat_id"
            )

            # Reload all responses
            profiling_responses = await redis_conversation_service.get_profiling_state(
                conversation_id
            )

            # Generate and show summary with gpt-4o-mini
            summary = await generate_profile_summary_with_gpt4o_mini(
                profiling_responses
            )

            summary_card = build_profile_summary_card({
                "company": profiling_responses.get("company"),
                "role": profiling_responses.get("role"),
                "solutions": profiling_responses.get("solutions"),
                "clients": profiling_responses.get("clients"),
                "summary": summary
            })

            await lark_client.send_card_message(
                receive_id=lark_chat_id,
                card_content=summary_card,
                receive_id_type="chat_id"
            )

            # Move to confirm step
            state["profiling_step"] = "confirm"

            logger.info("Clients stored, showed summary")

        elif profiling_step == "summary":
            # Summary step - should generate AI summary and show card
            # This should not normally receive user input, but if it does,
            # treat it as confirmation and move to confirm step
            logger.info("User at summary step, generating AI summary")
            
            # Reload all responses
            profiling_responses = await redis_conversation_service.get_profiling_state(
                conversation_id
            )
            
            # Generate and show summary with gpt-4o-mini
            summary = await generate_profile_summary_with_gpt4o_mini(
                profiling_responses
            )
            
            summary_card = build_profile_summary_card({
                "company": profiling_responses.get("company"),
                "role": profiling_responses.get("role"),
                "solutions": profiling_responses.get("solutions"),
                "clients": profiling_responses.get("clients"),
                "summary": summary
            })
            
            if lark_chat_id:
                await lark_client.send_card_message(
                    receive_id=lark_chat_id,
                    card_content=summary_card,
                    receive_id_type="chat_id"
                )
            
            # Move to confirm step
            state["profiling_step"] = "confirm"
            state["awaiting_profile_info"] = True
            
            logger.info("Summary shown, moved to confirm step")

        elif profiling_step == "confirm":
            # Check confirmation
            confirmation = user_message.lower()

            if confirmation in ["yes", "y", "correct", "confirm", "ok", "yeah", "yup"]:
                # User confirmed - save profile to PostgreSQL
                logger.info("User confirmed profile, saving to PostgreSQL")

                # Reload responses
                profiling_responses = await redis_conversation_service.get_profiling_state(
                    conversation_id
                )

                # Get or create session
                conversation_service = get_conversation_service()
                session = await conversation_service.get_or_create_session(
                    user_id=user_id,
                    user_role=state.get("user_role", "fc")
                )

                # Parse clients list
                clients = profiling_responses.get("clients", [])
                if isinstance(clients, str):
                    clients = [c.strip() for c in clients.split(",")]

                # Check if profile already exists
                existing_profile = await profile_service.get_user_profile(user_id)
                
                if existing_profile:
                    # Update existing profile
                    logger.info(f"Updating existing profile for user {user_id}")
                    await profile_service.update_user_profile(
                        user_id=user_id,
                        company=profiling_responses.get("company"),
                        role=profiling_responses.get("role"),
                        department=profiling_responses.get("solutions"),
                        handled_clients=clients,
                        additional_info=f"Solutions: {profiling_responses.get('solutions')}"
                    )
                else:
                    # Create new profile
                    logger.info(f"Creating new profile for user {user_id}")
                    await profile_service.create_user_profile(
                        user_session_id=session.id,
                        user_id=user_id,
                        user_name=state.get("user_name", "User"),
                        company=profiling_responses.get("company"),
                        role=profiling_responses.get("role"),
                        department=profiling_responses.get("solutions"),
                        handled_clients=clients,
                        additional_info=f"Solutions: {profiling_responses.get('solutions')}"
                    )

                logger.info(f"Profile saved to PostgreSQL for user {user_id}")

                # Clear Redis profiling state
                await redis_conversation_service.clear_profiling_state(conversation_id)

                # Mark profile as complete in state
                state["profiling_step"] = "complete"
                state["profile_complete"] = True
                state["awaiting_profile_info"] = False

                # Update user_profile in state
                updated_profile = await profile_service.get_user_profile(user_id)
                state["user_profile"] = updated_profile

                # Send completion message
                await lark_client.send_text_message(
                    receive_id=lark_chat_id,
                    content=(
                        "✅ **Profile Complete!**\n\n"
                        "Thank you! Your profile has been saved. "
                        "I now have a better understanding of your work context "
                        "and can provide more relevant assistance.\n\n"
                        "**What would you like to do next?**\n"
                        "• Ask me questions about your documentation\n"
                        "• Search for code snippets\n"
                        "• Track issues in your projects\n"
                        "• Manage Lark Base records\n\n"
                        "Just ask me anything to get started!"
                    ),
                    receive_id_type="chat_id"
                )

                # End profiling flow
                state["next_action"] = "END"

            else:
                # User wants to restart
                logger.info("User rejected profile, restarting")

                # Clear Redis profiling state
                await redis_conversation_service.clear_profiling_state(conversation_id)

                # Reset to company step
                state["profiling_step"] = "company"
                state["awaiting_profile_info"] = True

                await lark_client.send_text_message(
                    receive_id=lark_chat_id,
                    content=(
                        "No problem! Let's start over.\n\n"
                        f"{PROFILING_STEPS['company']['question']}"
                    ),
                    receive_id_type="chat_id"
                )

        else:
            # Unknown step - reset to company
            logger.warning(f"Unknown profiling step: {profiling_step}, resetting")

            # Clear Redis state
            await redis_conversation_service.clear_profiling_state(conversation_id)

            state["profiling_step"] = "company"
            state["awaiting_profile_info"] = True

            await lark_client.send_text_message(
                receive_id=lark_chat_id,
                content=PROFILING_STEPS["company"]["question"],
                receive_id_type="chat_id"
            )

        return state

    except Exception as e:
        logger.error(f"Error in conversational profiling: {e}", exc_info=True)
        state["error"] = str(e)
        state["next_action"] = "END"

        # Try to send error message to user
        try:
            await lark_client.send_text_message(
                receive_id=state["lark_chat_id"],
                content="Sorry, I encountered an error during profiling. Please try again later.",
                receive_id_type="chat_id"
            )
        except:
            pass

        return state


def user_profiling_updated_node(state: AgentState) -> AgentState:
    """
    Synchronous wrapper for updated profiling node

    Args:
        state: Current agent state

    Returns:
        Updated agent state
    """
    return asyncio.run(user_profiling_updated_async(state))
