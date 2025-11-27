"""
Redis Session Store
Provides shared session storage across multiple gunicorn workers
"""
import logging
import json
from typing import Optional, Dict, Any
from datetime import timedelta
import redis
from redis.exceptions import RedisError

from app.config import settings

logger = logging.getLogger(__name__)


class RedisSessionStore:
    """
    Redis-based session storage for Lark user authentication

    Solves the multi-worker problem where in-memory storage is not shared
    across different gunicorn worker processes.
    """

    def __init__(self):
        """Initialize Redis connection"""
        try:
            self.redis_client = redis.Redis(
                host=settings.REDIS_HOST,
                port=settings.REDIS_PORT,
                db=settings.REDIS_DB,
                password=settings.REDIS_PASSWORD if settings.REDIS_PASSWORD else None,
                decode_responses=True,  # Auto-decode bytes to strings
                socket_connect_timeout=5,
                socket_keepalive=True,
                health_check_interval=30
            )

            # Test connection
            self.redis_client.ping()
            logger.info(f"Connected to Redis at {settings.REDIS_HOST}:{settings.REDIS_PORT}")

        except RedisError as e:
            logger.error(f"Failed to connect to Redis: {e}")
            logger.warning("Session storage will not work properly without Redis!")
            raise

    def _make_key(self, user_id: str, key_type: str = "session") -> str:
        """
        Generate Redis key for user data

        Args:
            user_id: Lark user ID
            key_type: Type of data (session, profile, etc.)

        Returns:
            Redis key string
        """
        return f"clover:{key_type}:{user_id}"

    def store_session(
        self,
        user_id: str,
        access_token: str,
        refresh_token: Optional[str],
        expires_in: int,
        user_info: Dict[str, Any]
    ) -> bool:
        """
        Store user session in Redis

        Args:
            user_id: Lark user ID
            access_token: User access token
            refresh_token: Refresh token (optional)
            expires_in: Token expiration in seconds
            user_info: User information from Lark

        Returns:
            True if stored successfully
        """
        try:
            session_data = {
                "access_token": access_token,
                "refresh_token": refresh_token,
                "expires_in": expires_in,
                "user_info": user_info
            }

            key = self._make_key(user_id, "session")

            # Store as JSON string with TTL
            # Use the session TTL from config (default 24 hours)
            ttl = settings.REDIS_SESSION_TTL

            self.redis_client.setex(
                key,
                ttl,
                json.dumps(session_data)
            )

            logger.info(f"Stored session for user {user_id} with TTL {ttl}s")
            return True

        except RedisError as e:
            logger.error(f"Error storing session: {e}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error storing session: {e}")
            return False

    def get_session(self, user_id: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve user session from Redis

        Args:
            user_id: Lark user ID

        Returns:
            Session dict or None if not found
        """
        try:
            key = self._make_key(user_id, "session")
            data = self.redis_client.get(key)

            if not data:
                return None

            return json.loads(data)

        except RedisError as e:
            logger.error(f"Error retrieving session: {e}")
            return None
        except json.JSONDecodeError as e:
            logger.error(f"Error decoding session data: {e}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error retrieving session: {e}")
            return None

    def is_authenticated(self, user_id: str) -> bool:
        """
        Check if user has a valid session

        Args:
            user_id: Lark user ID

        Returns:
            True if user has valid session
        """
        try:
            key = self._make_key(user_id, "session")
            return self.redis_client.exists(key) > 0

        except RedisError as e:
            logger.error(f"Error checking authentication: {e}")
            return False

    def update_session(self, user_id: str, updates: Dict[str, Any]) -> bool:
        """
        Update existing session data

        Args:
            user_id: Lark user ID
            updates: Dictionary of fields to update

        Returns:
            True if updated successfully
        """
        try:
            session = self.get_session(user_id)
            if not session:
                logger.warning(f"Cannot update non-existent session for user {user_id}")
                return False

            # Merge updates
            session.update(updates)

            # Store back with same key
            key = self._make_key(user_id, "session")

            # Get remaining TTL
            ttl = self.redis_client.ttl(key)
            if ttl <= 0:
                ttl = settings.REDIS_SESSION_TTL

            self.redis_client.setex(
                key,
                ttl,
                json.dumps(session)
            )

            logger.info(f"Updated session for user {user_id}")
            return True

        except RedisError as e:
            logger.error(f"Error updating session: {e}")
            return False

    def delete_session(self, user_id: str) -> bool:
        """
        Delete user session (logout)

        Args:
            user_id: Lark user ID

        Returns:
            True if deleted successfully
        """
        try:
            key = self._make_key(user_id, "session")
            deleted = self.redis_client.delete(key)

            if deleted:
                logger.info(f"Deleted session for user {user_id}")
                return True
            else:
                logger.warning(f"No session found to delete for user {user_id}")
                return False

        except RedisError as e:
            logger.error(f"Error deleting session: {e}")
            return False

    def extend_session(self, user_id: str, additional_ttl: int = None) -> bool:
        """
        Extend session TTL

        Args:
            user_id: Lark user ID
            additional_ttl: Additional seconds to add (default: reset to full TTL)

        Returns:
            True if extended successfully
        """
        try:
            key = self._make_key(user_id, "session")

            if not self.redis_client.exists(key):
                return False

            if additional_ttl:
                # Extend by additional time
                self.redis_client.expire(key, self.redis_client.ttl(key) + additional_ttl)
            else:
                # Reset to full TTL
                self.redis_client.expire(key, settings.REDIS_SESSION_TTL)

            logger.debug(f"Extended session for user {user_id}")
            return True

        except RedisError as e:
            logger.error(f"Error extending session: {e}")
            return False

    def get_all_active_users(self) -> list[str]:
        """
        Get list of all users with active sessions

        Returns:
            List of user IDs
        """
        try:
            pattern = self._make_key("*", "session")
            keys = self.redis_client.keys(pattern)

            # Extract user IDs from keys
            user_ids = [key.split(":")[-1] for key in keys]
            return user_ids

        except RedisError as e:
            logger.error(f"Error getting active users: {e}")
            return []

    def is_event_processed(self, event_id: str) -> bool:
        """
        Check if a Lark event has already been processed

        Args:
            event_id: Lark event ID from webhook

        Returns:
            True if event was already processed
        """
        try:
            key = f"clover:event:{event_id}"
            return self.redis_client.exists(key) > 0

        except RedisError as e:
            logger.error(f"Error checking event processing: {e}")
            # On error, assume not processed to avoid blocking messages
            return False

    def mark_event_processed(self, event_id: str, ttl: int = 300) -> bool:
        """
        Mark a Lark event as processed to prevent duplicates

        Args:
            event_id: Lark event ID from webhook
            ttl: Time to live in seconds (default 5 minutes)

        Returns:
            True if marked successfully
        """
        try:
            key = f"clover:event:{event_id}"
            # Store with TTL to prevent Redis from growing indefinitely
            self.redis_client.setex(key, ttl, "1")
            logger.debug(f"Marked event {event_id} as processed")
            return True

        except RedisError as e:
            logger.error(f"Error marking event processed: {e}")
            return False

    def health_check(self) -> Dict[str, Any]:
        """
        Check Redis health and return stats

        Returns:
            Health check dict
        """
        try:
            self.redis_client.ping()
            info = self.redis_client.info()

            return {
                "status": "healthy",
                "connected": True,
                "redis_version": info.get("redis_version"),
                "used_memory_human": info.get("used_memory_human"),
                "connected_clients": info.get("connected_clients"),
                "total_commands_processed": info.get("total_commands_processed")
            }

        except RedisError as e:
            return {
                "status": "unhealthy",
                "connected": False,
                "error": str(e)
            }


# Global instance
redis_store = RedisSessionStore()
