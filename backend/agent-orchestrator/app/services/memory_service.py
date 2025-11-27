"""
Memory Service for Semantic and Episodic Memory Management
Handles CRUD operations and memory retrieval with caching
"""
import hashlib
import logging
from datetime import datetime
from typing import List, Dict, Any, Optional
from uuid import UUID
from sqlalchemy.orm import Session
from sqlalchemy import and_, desc

from ..models import SemanticMemory, EpisodicMemory, MemoryCacheTracking, Conversation
from ..database import get_db_context

logger = logging.getLogger(__name__)


class MemoryService:
    """Service for managing semantic and episodic memories"""

    def __init__(self, db: Optional[Session] = None):
        """
        Initialize memory service

        Args:
            db: Optional SQLAlchemy session. If None, will use context manager
        """
        self.db = db

    # ============================================================================
    # SEMANTIC MEMORY OPERATIONS
    # ============================================================================

    async def save_semantic_memory(
        self,
        user_id: str,
        namespace: str,
        memory_key: str,
        memory_value: Dict[str, Any],
        confidence_score: float = 1.0,
        source_conversation_id: Optional[UUID] = None
    ) -> SemanticMemory:
        """
        Save or update a semantic memory

        Args:
            user_id: User ID (Lark user ID)
            namespace: Memory category (user_profile, preferences, client_context, domain_expertise)
            memory_key: Specific key within namespace
            memory_value: JSON-serializable value
            confidence_score: Confidence level 0-1
            source_conversation_id: Optional conversation reference

        Returns:
            SemanticMemory instance
        """
        with get_db_context() as db:
            # Check if memory already exists
            existing = db.query(SemanticMemory).filter(
                and_(
                    SemanticMemory.user_id == user_id,
                    SemanticMemory.namespace == namespace,
                    SemanticMemory.memory_key == memory_key
                )
            ).first()

            if existing:
                # Update existing memory
                existing.memory_value = memory_value
                existing.confidence_score = confidence_score
                existing.updated_at = datetime.utcnow()
                existing.last_accessed_at = datetime.utcnow()
                db.commit()
                db.refresh(existing)
                logger.info(f"Updated semantic memory: {namespace}/{memory_key} for user {user_id}")
                return existing
            else:
                # Create new memory
                memory = SemanticMemory(
                    user_id=user_id,
                    namespace=namespace,
                    memory_key=memory_key,
                    memory_value=memory_value,
                    confidence_score=confidence_score,
                    source_conversation_id=source_conversation_id
                )
                db.add(memory)
                db.commit()
                db.refresh(memory)
                logger.info(f"Created semantic memory: {namespace}/{memory_key} for user {user_id}")
                return memory

    async def get_semantic_memories(
        self,
        user_id: str,
        namespace: Optional[str] = None,
        min_confidence: float = 0.1
    ) -> List[SemanticMemory]:
        """
        Retrieve semantic memories for a user

        Args:
            user_id: User ID
            namespace: Optional namespace filter
            min_confidence: Minimum confidence threshold

        Returns:
            List of SemanticMemory instances
        """
        with get_db_context() as db:
            query = db.query(SemanticMemory).filter(
                and_(
                    SemanticMemory.user_id == user_id,
                    SemanticMemory.confidence_score >= min_confidence
                )
            )

            if namespace:
                query = query.filter(SemanticMemory.namespace == namespace)

            memories = query.order_by(desc(SemanticMemory.confidence_score)).all()

            # Update access tracking
            for memory in memories:
                memory.last_accessed_at = datetime.utcnow()
                memory.access_count += 1

            db.commit()

            logger.info(f"Retrieved {len(memories)} semantic memories for user {user_id}")
            return memories

    async def delete_semantic_memory(
        self,
        user_id: str,
        namespace: str,
        memory_key: str
    ) -> bool:
        """
        Delete a semantic memory

        Args:
            user_id: User ID
            namespace: Memory namespace
            memory_key: Memory key

        Returns:
            True if deleted, False if not found
        """
        with get_db_context() as db:
            memory = db.query(SemanticMemory).filter(
                and_(
                    SemanticMemory.user_id == user_id,
                    SemanticMemory.namespace == namespace,
                    SemanticMemory.memory_key == memory_key
                )
            ).first()

            if memory:
                db.delete(memory)
                db.commit()
                logger.info(f"Deleted semantic memory: {namespace}/{memory_key} for user {user_id}")
                return True

            return False

    # ============================================================================
    # EPISODIC MEMORY OPERATIONS
    # ============================================================================

    async def save_episodic_memory(
        self,
        user_id: str,
        episode_type: str,
        episode_summary: str,
        full_context: Dict[str, Any],
        success_score: float = 0.5,
        embedding: Optional[List[float]] = None,
        conversation_id: Optional[UUID] = None,
        client_name: Optional[str] = None,
        intent: Optional[str] = None,
        tags: Optional[List[str]] = None,
        execution_time_ms: Optional[int] = None,
        tokens_used: Optional[int] = None
    ) -> EpisodicMemory:
        """
        Save an episodic memory

        Args:
            user_id: User ID
            episode_type: Type (issue_resolution, query_pattern, tool_usage, conversation_summary)
            episode_summary: Brief summary
            full_context: Complete interaction context
            success_score: Success rating 0-1
            embedding: Optional vector embedding
            conversation_id: Source conversation
            client_name: Client name
            intent: Query intent
            tags: Metadata tags
            execution_time_ms: Execution time
            tokens_used: Token count

        Returns:
            EpisodicMemory instance
        """
        with get_db_context() as db:
            memory = EpisodicMemory(
                user_id=user_id,
                episode_type=episode_type,
                episode_summary=episode_summary,
                full_context=full_context,
                success_score=success_score,
                embedding=embedding,
                conversation_id=conversation_id,
                client_name=client_name,
                intent=intent,
                tags=tags or [],
                execution_time_ms=execution_time_ms,
                tokens_used=tokens_used
            )
            db.add(memory)
            db.commit()
            db.refresh(memory)
            logger.info(f"Created episodic memory: {episode_type} for user {user_id}")
            return memory

    async def get_episodic_memories(
        self,
        user_id: str,
        episode_type: Optional[str] = None,
        client_name: Optional[str] = None,
        min_success_score: float = 0.3,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Retrieve episodic memories for a user

        Args:
            user_id: User ID
            episode_type: Optional type filter
            client_name: Optional client filter
            min_success_score: Minimum success threshold
            limit: Maximum results

        Returns:
            List of episodic memory dictionaries (not ORM objects to avoid detached instance errors)
        """
        with get_db_context() as db:
            query = db.query(EpisodicMemory).filter(
                and_(
                    EpisodicMemory.user_id == user_id,
                    EpisodicMemory.success_score >= min_success_score
                )
            )

            if episode_type:
                query = query.filter(EpisodicMemory.episode_type == episode_type)

            if client_name:
                query = query.filter(EpisodicMemory.client_name == client_name)

            memories = query.order_by(
                desc(EpisodicMemory.success_score),
                desc(EpisodicMemory.created_at)
            ).limit(limit).all()

            # Update access tracking and convert to dicts before session closes
            memory_dicts = []
            for memory in memories:
                memory.last_accessed_at = datetime.utcnow()
                memory.access_count += 1
                
                # Convert to dict while still in session to avoid detached instance errors
                memory_dicts.append({
                    "id": memory.id,
                    "user_id": memory.user_id,
                    "episode_type": memory.episode_type,
                    "episode_summary": memory.episode_summary,
                    "success_score": memory.success_score,
                    "client_name": memory.client_name,
                    "intent": memory.intent,
                    "tags": memory.tags,
                    "execution_time_ms": memory.execution_time_ms,
                    "tokens_used": memory.tokens_used,
                    "created_at": memory.created_at,
                    "last_accessed_at": memory.last_accessed_at,
                    "access_count": memory.access_count
                })

            db.commit()

            logger.info(f"Retrieved {len(memory_dicts)} episodic memories for user {user_id}")
            return memory_dicts

    async def search_episodic_by_similarity(
        self,
        user_id: str,
        query_embedding: List[float],
        limit: int = 3,
        min_success_score: float = 0.3
    ) -> List[EpisodicMemory]:
        """
        Search episodic memories by vector similarity

        Args:
            user_id: User ID
            query_embedding: Query vector (1536-dim for OpenAI)
            limit: Maximum results
            min_success_score: Minimum success threshold

        Returns:
            List of EpisodicMemory instances ordered by similarity
        """
        with get_db_context() as db:
            # Vector similarity search using pgvector
            # Note: Uses cosine distance (<=> operator)
            memories = db.query(EpisodicMemory).filter(
                and_(
                    EpisodicMemory.user_id == user_id,
                    EpisodicMemory.success_score >= min_success_score,
                    EpisodicMemory.embedding.isnot(None)
                )
            ).order_by(
                EpisodicMemory.embedding.cosine_distance(query_embedding)
            ).limit(limit).all()

            # Update access tracking
            for memory in memories:
                memory.last_accessed_at = datetime.utcnow()
                memory.access_count += 1

            db.commit()

            logger.info(f"Retrieved {len(memories)} similar episodic memories for user {user_id}")
            return memories

    # ============================================================================
    # USER PROFILE INITIALIZATION
    # ============================================================================

    async def initialize_user_profile_from_lark(
        self,
        user_id: str,
        lark_profile: Dict[str, Any]
    ) -> List[SemanticMemory]:
        """
        Initialize user semantic memory from Lark profile

        Args:
            user_id: Lark user ID
            lark_profile: User profile data from Lark
                Expected keys: lark_user_name, company, role, department,
                              handled_clients, additional_info

        Returns:
            List of created SemanticMemory instances
        """
        memories = []

        # Store basic profile info
        basic_info = await self.save_semantic_memory(
            user_id=user_id,
            namespace="user_profile",
            memory_key="basic_info",
            memory_value={
                "full_name": lark_profile.get("lark_user_name"),
                "company": lark_profile.get("company"),
                "role": lark_profile.get("role"),
                "department": lark_profile.get("department"),
                "handled_clients": lark_profile.get("handled_clients", []),
                "additional_info": lark_profile.get("additional_info")
            },
            confidence_score=1.0
        )
        memories.append(basic_info)

        # Initialize default preferences
        preferences = await self.save_semantic_memory(
            user_id=user_id,
            namespace="preferences",
            memory_key="communication",
            memory_value={
                "style": "professional",  # Will be learned over time
                "format": "mixed",
                "language": "en"
            },
            confidence_score=0.5  # Low initial confidence
        )
        memories.append(preferences)

        # Initialize client context if clients provided
        if lark_profile.get("handled_clients"):
            client_context = await self.save_semantic_memory(
                user_id=user_id,
                namespace="client_context",
                memory_key="primary_clients",
                memory_value={
                    "clients": lark_profile.get("handled_clients", []),
                    "primary_client": lark_profile.get("handled_clients", [None])[0]
                },
                confidence_score=1.0
            )
            memories.append(client_context)

        logger.info(f"Initialized {len(memories)} semantic memories for user {user_id}")
        return memories

    # ============================================================================
    # MEMORY CACHE OPERATIONS
    # ============================================================================

    def _generate_cache_key(self, user_id: str, query: str) -> str:
        """Generate cache key from user_id and query"""
        query_hash = hashlib.md5(query.encode()).hexdigest()
        return f"mem:{user_id}:{query_hash}"

    async def invalidate_user_cache(self, user_id: str) -> int:
        """
        Invalidate all cache entries for a user

        Args:
            user_id: User ID

        Returns:
            Number of cache entries invalidated
        """
        with get_db_context() as db:
            result = db.query(MemoryCacheTracking).filter(
                and_(
                    MemoryCacheTracking.user_id == user_id,
                    MemoryCacheTracking.invalidated == False
                )
            ).update({
                "invalidated": True
            })
            db.commit()
            logger.info(f"Invalidated {result} cache entries for user {user_id}")
            return result

    # ============================================================================
    # CONVERSATION SUMMARIZATION
    # ============================================================================

    async def check_conversation_needs_summarization(
        self,
        conversation_id: UUID
    ) -> bool:
        """
        Check if conversation needs summarization (>= 12 pairs)

        Args:
            conversation_id: Conversation ID

        Returns:
            True if summarization needed
        """
        with get_db_context() as db:
            conversation = db.query(Conversation).filter(
                Conversation.id == conversation_id
            ).first()

            if not conversation:
                return False

            # Summarize if >= 12 pairs and not summarized recently
            needs_summary = conversation.message_pairs_count >= 12

            if conversation.last_summarized_at:
                from datetime import timedelta
                # Don't summarize if summarized within last hour
                recent_threshold = datetime.utcnow() - timedelta(hours=1)
                needs_summary = needs_summary and (conversation.last_summarized_at < recent_threshold)

            return needs_summary

    async def mark_conversation_summarized(self, conversation_id: UUID) -> None:
        """
        Mark conversation as summarized and reset message pair count

        Args:
            conversation_id: Conversation ID
        """
        with get_db_context() as db:
            db.query(Conversation).filter(
                Conversation.id == conversation_id
            ).update({
                "last_summarized_at": datetime.utcnow(),
                "message_pairs_count": 0  # Reset counter
            })
            db.commit()
            logger.info(f"Marked conversation {conversation_id} as summarized")


# Singleton instance
_memory_service = None

def get_memory_service() -> MemoryService:
    """Get singleton memory service instance"""
    global _memory_service
    if _memory_service is None:
        _memory_service = MemoryService()
    return _memory_service
