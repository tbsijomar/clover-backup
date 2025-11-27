"""
Redis Conversation Management Service
Handles conversation messages, profiling state, and concurrency locks
"""
import logging
import json
from typing import List, Dict, Any, Optional
from datetime import datetime
from redis.exceptions import RedisError

from app.config import settings
from app.services.redis_store import redis_store

logger = logging.getLogger(__name__)


class RedisConversationService:
    """
    Redis-based conversation management

    Key Features:
    - Store conversation messages with TTL (avoid PostgreSQL bloat)
    - Profiling session state for onboarding
    - Conversation locks for concurrent user handling
    - Message pair counting for auto-summarization trigger
    - LLM response caching
    """

    def __init__(self):
        """Use existing redis_store client"""
        self.redis_client = redis_store.redis_client

        # TTL configurations (in seconds)
        self.CONVERSATION_TTL = 3600  # 1 hour
        self.PROFILING_STATE_TTL = 1800  # 30 minutes
        self.LOCK_TTL = 30  # 30 seconds
        self.LLM_CACHE_TTL = 86400  # 1 day

        logger.info("RedisConversationService initialized")

    # =============================================================================
    # CONVERSATION LOCKS (Prevent concurrent message processing)
    # =============================================================================

    def _lock_key(self, user_id: str, conversation_id: str) -> str:
        """Generate lock key for conversation"""
        return f"clover:lock:user:{user_id}:conv:{conversation_id}"

    async def acquire_conversation_lock(
        self,
        user_id: str,
        conversation_id: str,
        timeout: int = 30
    ) -> bool:
        """
        Acquire exclusive lock for conversation to prevent race conditions

        Args:
            user_id: User ID
            conversation_id: Conversation ID
            timeout: Lock expiry in seconds

        Returns:
            True if lock acquired, False otherwise

        Raises:
            LockError: If lock cannot be acquired (another message processing)
        """
        try:
            lock_key = self._lock_key(user_id, conversation_id)

            # Try to acquire lock with NX (set if not exists)
            acquired = self.redis_client.set(
                lock_key,
                "1",
                nx=True,  # Only set if key doesn't exist
                ex=timeout  # Expire after timeout seconds
            )

            if not acquired:
                logger.warning(
                    f"Lock already held for conversation {conversation_id} "
                    f"by user {user_id}"
                )
                return False

            logger.debug(f"Acquired lock for conversation {conversation_id}")
            return True

        except RedisError as e:
            logger.error(f"Error acquiring conversation lock: {e}")
            return False

    async def release_conversation_lock(
        self,
        user_id: str,
        conversation_id: str
    ) -> bool:
        """
        Release conversation lock

        Args:
            user_id: User ID
            conversation_id: Conversation ID

        Returns:
            True if lock released successfully
        """
        try:
            lock_key = self._lock_key(user_id, conversation_id)
            deleted = self.redis_client.delete(lock_key)

            if deleted:
                logger.debug(f"Released lock for conversation {conversation_id}")
                return True
            else:
                logger.warning(f"No lock found for conversation {conversation_id}")
                return False

        except RedisError as e:
            logger.error(f"Error releasing conversation lock: {e}")
            return False

    # =============================================================================
    # CONVERSATION MESSAGES (Store in Redis with TTL)
    # =============================================================================

    def _messages_key(self, conversation_id: str) -> str:
        """Generate messages key for conversation"""
        return f"clover:conv:{conversation_id}:messages"

    async def add_message(
        self,
        conversation_id: str,
        role: str,
        content: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Add message to conversation in Redis

        Args:
            conversation_id: Conversation ID
            role: Message role (user, assistant, system)
            content: Message content
            metadata: Optional metadata (retrieved_docs, etc.)

        Returns:
            True if message added successfully
        """
        try:
            key = self._messages_key(conversation_id)

            message_data = {
                "role": role,
                "content": content,
                "timestamp": datetime.utcnow().isoformat(),
                "metadata": metadata or {}
            }

            # Append to list (RPUSH = append to right/end)
            self.redis_client.rpush(key, json.dumps(message_data))

            # Set/refresh TTL
            self.redis_client.expire(key, self.CONVERSATION_TTL)

            logger.debug(
                f"Added {role} message to conversation {conversation_id}"
            )
            return True

        except RedisError as e:
            logger.error(f"Error adding message to Redis: {e}")
            return False

    async def get_messages(
        self,
        conversation_id: str,
        limit: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Retrieve messages from Redis conversation

        Args:
            conversation_id: Conversation ID
            limit: Optional limit on number of messages (most recent)

        Returns:
            List of message dictionaries
        """
        try:
            key = self._messages_key(conversation_id)

            if limit:
                # Get last N messages (negative index from end)
                messages_raw = self.redis_client.lrange(key, -limit, -1)
            else:
                # Get all messages
                messages_raw = self.redis_client.lrange(key, 0, -1)

            messages = []
            for msg_str in messages_raw:
                try:
                    msg = json.loads(msg_str)
                    messages.append(msg)
                except json.JSONDecodeError as e:
                    logger.error(f"Error decoding message: {e}")
                    continue

            return messages

        except RedisError as e:
            logger.error(f"Error retrieving messages from Redis: {e}")
            return []

    async def get_message_count(self, conversation_id: str) -> int:
        """
        Get total message count for conversation

        Args:
            conversation_id: Conversation ID

        Returns:
            Number of messages
        """
        try:
            key = self._messages_key(conversation_id)
            count = self.redis_client.llen(key)
            return count

        except RedisError as e:
            logger.error(f"Error getting message count: {e}")
            return 0

    async def get_message_pairs_count(self, conversation_id: str) -> int:
        """
        Get number of user-assistant message pairs

        Args:
            conversation_id: Conversation ID

        Returns:
            Number of message pairs (user + assistant = 1 pair)
        """
        count = await self.get_message_count(conversation_id)
        # Each pair is 2 messages (user + assistant)
        return count // 2

    async def clear_messages(self, conversation_id: str) -> bool:
        """
        Clear all messages for conversation (used after summarization)

        Args:
            conversation_id: Conversation ID

        Returns:
            True if cleared successfully
        """
        try:
            key = self._messages_key(conversation_id)
            deleted = self.redis_client.delete(key)

            if deleted:
                logger.info(f"Cleared messages for conversation {conversation_id}")
                return True
            else:
                logger.warning(
                    f"No messages found for conversation {conversation_id}"
                )
                return False

        except RedisError as e:
            logger.error(f"Error clearing messages: {e}")
            return False

    # =============================================================================
    # PROFILING STATE (Session memory for onboarding)
    # =============================================================================

    def _profiling_state_key(self, conversation_id: str) -> str:
        """Generate profiling state key"""
        return f"clover:conv:{conversation_id}:profiling_state"

    async def save_profiling_response(
        self,
        conversation_id: str,
        field: str,
        value: Any
    ) -> bool:
        """
        Save profiling response to Redis session memory

        Args:
            conversation_id: Conversation ID
            field: Profiling field (company, role, solutions, clients)
            value: User's response

        Returns:
            True if saved successfully
        """
        try:
            key = self._profiling_state_key(conversation_id)

            # Store as hash field
            self.redis_client.hset(key, field, json.dumps(value))

            # Set/refresh TTL
            self.redis_client.expire(key, self.PROFILING_STATE_TTL)

            logger.debug(
                f"Saved profiling response: {field}={value} "
                f"for conversation {conversation_id}"
            )
            return True

        except RedisError as e:
            logger.error(f"Error saving profiling response: {e}")
            return False

    async def get_profiling_state(
        self,
        conversation_id: str
    ) -> Dict[str, Any]:
        """
        Retrieve all profiling responses from session memory

        Args:
            conversation_id: Conversation ID

        Returns:
            Dictionary of profiling responses
        """
        try:
            key = self._profiling_state_key(conversation_id)

            # Get all hash fields
            profiling_data = self.redis_client.hgetall(key)

            # Decode JSON values
            result = {}
            for field, value in profiling_data.items():
                try:
                    result[field] = json.loads(value)
                except json.JSONDecodeError:
                    result[field] = value

            return result

        except RedisError as e:
            logger.error(f"Error retrieving profiling state: {e}")
            return {}

    async def clear_profiling_state(self, conversation_id: str) -> bool:
        """
        Clear profiling state after completion

        Args:
            conversation_id: Conversation ID

        Returns:
            True if cleared successfully
        """
        try:
            key = self._profiling_state_key(conversation_id)
            deleted = self.redis_client.delete(key)

            if deleted:
                logger.info(
                    f"Cleared profiling state for conversation {conversation_id}"
                )
                return True
            else:
                logger.warning(
                    f"No profiling state found for conversation {conversation_id}"
                )
                return False

        except RedisError as e:
            logger.error(f"Error clearing profiling state: {e}")
            return False

    # =============================================================================
    # LLM RESPONSE CACHING (Reduce OpenAI costs)
    # =============================================================================

    def _cache_key(self, query: str, context_hash: str) -> str:
        """Generate cache key for LLM response"""
        import hashlib
        query_hash = hashlib.md5(
            f"{query}:{context_hash}".encode()
        ).hexdigest()
        return f"clover:llm_cache:{query_hash}"

    async def get_cached_response(
        self,
        query: str,
        context_hash: str
    ) -> Optional[str]:
        """
        Retrieve cached LLM response

        Args:
            query: User query
            context_hash: Hash of context (profile, docs, etc.)

        Returns:
            Cached response or None
        """
        try:
            key = self._cache_key(query, context_hash)
            cached = self.redis_client.get(key)

            if cached:
                logger.debug(f"Cache hit for query: {query[:50]}...")
                return cached
            else:
                logger.debug(f"Cache miss for query: {query[:50]}...")
                return None

        except RedisError as e:
            logger.error(f"Error retrieving cached response: {e}")
            return None

    async def cache_response(
        self,
        query: str,
        context_hash: str,
        response: str
    ) -> bool:
        """
        Cache LLM response

        Args:
            query: User query
            context_hash: Hash of context
            response: LLM response to cache

        Returns:
            True if cached successfully
        """
        try:
            key = self._cache_key(query, context_hash)

            self.redis_client.setex(
                key,
                self.LLM_CACHE_TTL,
                response
            )

            logger.debug(f"Cached response for query: {query[:50]}...")
            return True

        except RedisError as e:
            logger.error(f"Error caching response: {e}")
            return False

    # =============================================================================
    # HEALTH & DIAGNOSTICS
    # =============================================================================

    async def get_conversation_stats(
        self,
        conversation_id: str
    ) -> Dict[str, Any]:
        """
        Get statistics for a conversation

        Args:
            conversation_id: Conversation ID

        Returns:
            Dictionary with conversation stats
        """
        message_count = await self.get_message_count(conversation_id)
        message_pairs = await self.get_message_pairs_count(conversation_id)
        profiling_state = await self.get_profiling_state(conversation_id)

        return {
            "conversation_id": conversation_id,
            "message_count": message_count,
            "message_pairs": message_pairs,
            "has_profiling_state": bool(profiling_state),
            "profiling_fields": list(profiling_state.keys()) if profiling_state else []
        }


# Global instance
redis_conversation_service = RedisConversationService()
