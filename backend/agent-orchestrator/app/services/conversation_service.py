"""
Conversation Service for managing conversation lifecycle
Handles UserSession and Conversation CRUD operations
"""
import logging
from datetime import datetime
from typing import Optional, Tuple
from uuid import UUID, uuid4
from sqlalchemy.orm import Session
from sqlalchemy import and_

from ..models import UserSession, Conversation, Message
from ..database import get_db_context

logger = logging.getLogger(__name__)


class ConversationService:
    """Service for managing conversation lifecycle"""

    def __init__(self, db: Optional[Session] = None):
        """
        Initialize conversation service

        Args:
            db: Optional SQLAlchemy session. If None, will use context manager
        """
        self.db = db

    async def get_or_create_session(
        self,
        user_id: str,
        user_role: str,
        user_metadata: Optional[dict] = None
    ) -> UserSession:
        """
        Get or create a user session

        Args:
            user_id: User ID (Lark user ID)
            user_role: User role (fc, developer, admin)
            user_metadata: Optional user metadata

        Returns:
            UserSession instance
        """
        with get_db_context() as db:
            # Check if session exists
            session = db.query(UserSession).filter(
                UserSession.user_id == user_id
            ).first()

            if session:
                # Update last_active_at
                session.last_active_at = datetime.utcnow()
                session.user_role = user_role  # Update role in case it changed
                if user_metadata:
                    session.user_metadata = user_metadata
                db.flush()  # Flush changes
                # Refresh to ensure all attributes are loaded from database
                db.refresh(session)
                # Commit immediately to ensure changes are persisted
                db.commit()
                # Refresh AFTER commit to reload attributes that may have expired
                db.refresh(session)
                # Store the ID before expunging
                session_id = session.id
                # Expunge after commit so object can be used outside session
                db.expunge(session)
                logger.debug(f"Retrieved existing session {session_id} for user {user_id}")
                return session
            else:
                # Create new session
                session = UserSession(
                    user_id=user_id,
                    user_role=user_role,
                    user_metadata=user_metadata or {},
                    last_active_at=datetime.utcnow()
                )
                db.add(session)
                db.flush()  # Flush to get the ID
                # Refresh to ensure all attributes are loaded from database
                db.refresh(session)
                # Commit immediately to ensure session is persisted
                db.commit()
                # Refresh AFTER commit to reload attributes that may have expired
                db.refresh(session)
                # Store the ID before expunging
                session_id = session.id
                # Expunge after commit so object can be used outside session
                db.expunge(session)
                logger.info(f"Created new session {session_id} for user {user_id}")
                return session

    async def get_or_create_conversation(
        self,
        user_session_id: UUID,
        lark_chat_id: str,
        conversation_id: Optional[str] = None,
        client_name: Optional[str] = None,
        title: Optional[str] = None
    ) -> Tuple[Conversation, bool]:
        """
        Get or create a conversation

        Args:
            user_session_id: User session ID
            lark_chat_id: Lark chat ID
            conversation_id: Optional conversation ID to retrieve specific conversation
            client_name: Optional client name
            title: Optional conversation title

        Returns:
            Tuple of (Conversation instance, is_new boolean)
        """
        with get_db_context() as db:
            # If conversation_id provided, try to retrieve it
            if conversation_id:
                try:
                    conv_uuid = UUID(conversation_id)
                    conversation = db.query(Conversation).filter(
                        Conversation.id == conv_uuid
                    ).first()

                    if conversation:
                        # Refresh to ensure all attributes are loaded from database
                        db.refresh(conversation)
                        # Commit to ensure it's in database
                        db.commit()
                        # Refresh AFTER commit to reload attributes that may have expired
                        db.refresh(conversation)
                        # Store the ID before expunging
                        conversation_id_value = conversation.id
                        # Expunge after commit so object can be used outside session
                        db.expunge(conversation)
                        logger.debug(f"Retrieved existing conversation {conversation_id_value}")
                        return conversation, False
                except ValueError:
                    logger.warning(f"Invalid conversation_id format: {conversation_id}")

            # Try to find active conversation by lark_chat_id
            conversation = db.query(Conversation).filter(
                and_(
                    Conversation.user_session_id == user_session_id,
                    Conversation.lark_chat_id == lark_chat_id
                )
            ).order_by(Conversation.updated_at.desc()).first()

            if conversation:
                # Refresh to ensure all attributes are loaded from database
                db.refresh(conversation)
                # Commit to ensure it's in database
                db.commit()
                # Refresh AFTER commit to reload attributes that may have expired
                db.refresh(conversation)
                # Store the ID before expunging
                conversation_id_value = conversation.id
                # Expunge after commit so object can be used outside session
                db.expunge(conversation)
                logger.debug(f"Retrieved conversation by lark_chat_id {lark_chat_id}")
                return conversation, False

            # Create new conversation
            conversation = Conversation(
                id=UUID(conversation_id) if conversation_id else uuid4(),
                user_session_id=user_session_id,
                lark_chat_id=lark_chat_id,
                title=title or f"Conversation {datetime.utcnow().strftime('%Y-%m-%d %H:%M')}",
                client_name=client_name,
                message_count=0,
                message_pairs_count=0
            )
            db.add(conversation)
            db.flush()  # Ensure the ID is generated and object is in the session
            # Refresh to ensure all attributes are loaded from database
            db.refresh(conversation)
            # Commit immediately to ensure conversation is persisted
            db.commit()
            # Refresh AFTER commit to reload attributes that may have expired
            db.refresh(conversation)
            # Store the ID before expunging
            conversation_id_created = conversation.id
            # Expunge after commit so object can be used outside session
            db.expunge(conversation)
            logger.info(f"Created new conversation {conversation_id_created}")
            return conversation, True

    async def increment_message_pairs(self, conversation_id: UUID) -> None:
        """
        Increment message_pairs_count for a conversation

        Called after a complete user-assistant exchange

        Args:
            conversation_id: Conversation ID
        """
        with get_db_context() as db:
            conversation = db.query(Conversation).filter(
                Conversation.id == conversation_id
            ).first()

            if conversation:
                conversation.message_pairs_count += 1
                conversation.message_count += 2  # User + assistant message
                conversation.updated_at = datetime.utcnow()
                db.flush()  # Flush changes, commit happens via context manager
                logger.debug(
                    f"Incremented message_pairs_count to {conversation.message_pairs_count} "
                    f"for conversation {conversation_id}"
                )
            else:
                logger.warning(f"Conversation {conversation_id} not found for increment")

    async def save_messages(
        self,
        conversation_id: UUID,
        user_message: str,
        assistant_message: str,
        lark_message_id: Optional[str] = None,
        retrieved_docs: Optional[list] = None,
        metadata: Optional[dict] = None
    ) -> Tuple[Message, Message]:
        """
        Save user and assistant messages to database

        Args:
            conversation_id: Conversation ID
            user_message: User message content
            assistant_message: Assistant message content
            lark_message_id: Optional Lark message ID
            retrieved_docs: Optional retrieved documents (for RAG citations)
            metadata: Optional message metadata

        Returns:
            Tuple of (user_message, assistant_message) Message instances
        """
        with get_db_context() as db:
            # Create user message
            user_msg = Message(
                conversation_id=conversation_id,
                role="user",
                content=user_message,
                lark_message_id=lark_message_id,
                _metadata=metadata or {}
            )
            db.add(user_msg)

            # Create assistant message
            assistant_msg = Message(
                conversation_id=conversation_id,
                role="assistant",
                content=assistant_message,
                retrieved_docs=retrieved_docs or [],
                _metadata=metadata or {}
            )
            db.add(assistant_msg)

            db.flush()  # Flush to ensure IDs are generated, commit via context manager
            logger.debug(f"Saved messages for conversation {conversation_id}")
            return user_msg, assistant_msg

    async def get_conversation_history(
        self,
        conversation_id: UUID,
        limit: int = 20
    ) -> list[Message]:
        """
        Get conversation history

        Args:
            conversation_id: Conversation ID
            limit: Maximum number of messages to retrieve

        Returns:
            List of Message instances
        """
        with get_db_context() as db:
            messages = db.query(Message).filter(
                Message.conversation_id == conversation_id
            ).order_by(Message.created_at.desc()).limit(limit).all()

            # Reverse to get chronological order
            messages.reverse()

            logger.debug(f"Retrieved {len(messages)} messages for conversation {conversation_id}")
            return messages


# Singleton instance
_conversation_service = None


def get_conversation_service() -> ConversationService:
    """Get singleton conversation service instance"""
    global _conversation_service
    if _conversation_service is None:
        _conversation_service = ConversationService()
    return _conversation_service
