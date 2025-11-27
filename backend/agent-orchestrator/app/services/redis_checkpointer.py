"""
Custom Redis Checkpointer for LangGraph
Implements BaseCheckpointSaver interface using Redis for state persistence
"""
import logging
import json
import pickle
from typing import Optional, Dict, Any, List, Tuple, Iterator
from datetime import datetime
import redis
from redis.exceptions import RedisError

from langgraph.checkpoint.base import BaseCheckpointSaver, Checkpoint, CheckpointMetadata
from app.config import settings

logger = logging.getLogger(__name__)


class RedisCheckpointer(BaseCheckpointSaver):
    """
    Redis-based checkpointer for LangGraph state persistence

    Stores checkpoints as serialized state in Redis with TTL
    Supports conversation history and state recovery
    """

    def __init__(self, redis_client: Optional[redis.Redis] = None, ttl: int = 3600):
        """
        Initialize Redis checkpointer

        Args:
            redis_client: Existing Redis client (optional)
            ttl: Time-to-live for checkpoints in seconds (default: 1 hour)
        """
        if redis_client:
            self.redis_client = redis_client
        else:
            # Create new Redis client
            self.redis_client = redis.Redis(
                host=settings.REDIS_HOST,
                port=settings.REDIS_PORT,
                db=settings.REDIS_DB,
                password=settings.REDIS_PASSWORD if settings.REDIS_PASSWORD else None,
                decode_responses=False,  # We'll handle serialization manually
                socket_connect_timeout=5,
                socket_keepalive=True,
                health_check_interval=30
            )

        self.ttl = ttl

        try:
            self.redis_client.ping()
            logger.info(f"Redis checkpointer initialized with TTL={ttl}s")
        except RedisError as e:
            logger.error(f"Failed to connect to Redis for checkpointing: {e}")
            raise

    def _checkpoint_key(self, thread_id: str, checkpoint_id: str) -> str:
        """Generate Redis key for checkpoint"""
        return f"clover:checkpoint:{thread_id}:{checkpoint_id}"

    def _checkpoint_list_key(self, thread_id: str) -> str:
        """Generate Redis key for checkpoint list (ordered set)"""
        return f"clover:checkpoint_list:{thread_id}"

    def _metadata_key(self, thread_id: str, checkpoint_id: str) -> str:
        """Generate Redis key for checkpoint metadata"""
        return f"clover:checkpoint_metadata:{thread_id}:{checkpoint_id}"

    def put(
        self,
        config: Dict[str, Any],
        checkpoint: Checkpoint,
        metadata: CheckpointMetadata,
        new_versions: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Save checkpoint to Redis

        Args:
            config: Configuration dict with thread_id
            checkpoint: Checkpoint data to save
            metadata: Checkpoint metadata
            new_versions: Channel versions for this checkpoint

        Returns:
            Updated config with checkpoint_id
        """
        try:
            thread_id = config["configurable"]["thread_id"]

            # Generate checkpoint ID if not present
            checkpoint_id = checkpoint.get("id") or datetime.utcnow().isoformat()

            # Serialize checkpoint using pickle (preserves Python objects)
            checkpoint_data = pickle.dumps(checkpoint)

            # Store checkpoint
            checkpoint_key = self._checkpoint_key(thread_id, checkpoint_id)
            self.redis_client.setex(checkpoint_key, self.ttl, checkpoint_data)

            # Store metadata as JSON (with safe serialization)
            metadata_key = self._metadata_key(thread_id, checkpoint_id)
            
            # Safely serialize metadata (convert non-JSON-serializable objects to strings)
            safe_metadata = {
                "step": metadata.get("step", 0),
                "source": metadata.get("source", "update"),
                "writes": str(metadata.get("writes")) if metadata.get("writes") else None,
                "new_versions": {k: str(v) if not isinstance(v, (str, int, float, bool, type(None))) else v 
                                 for k, v in (new_versions or {}).items()},
                "timestamp": datetime.utcnow().isoformat()
            }
            
            metadata_json = json.dumps(safe_metadata)
            self.redis_client.setex(metadata_key, self.ttl, metadata_json)

            # Add to ordered list (sorted set) with timestamp as score
            list_key = self._checkpoint_list_key(thread_id)
            timestamp = datetime.utcnow().timestamp()
            self.redis_client.zadd(list_key, {checkpoint_id: timestamp})
            self.redis_client.expire(list_key, self.ttl)

            logger.debug(f"Saved checkpoint {checkpoint_id} for thread {thread_id}")

            # Return updated config with checkpoint_id
            updated_config = config.copy()
            updated_config["configurable"]["checkpoint_id"] = checkpoint_id

            return updated_config

        except Exception as e:
            logger.error(f"Error saving checkpoint: {e}", exc_info=True)
            # Return original config on error (graceful degradation)
            return config

    def get_tuple(
        self,
        config: Dict[str, Any]
    ) -> Optional[Tuple[Dict[str, Any], Checkpoint, CheckpointMetadata]]:
        """
        Retrieve checkpoint tuple from Redis

        Args:
            config: Configuration dict with thread_id and optional checkpoint_id

        Returns:
            Tuple of (config, checkpoint, metadata) or None if not found
        """
        try:
            thread_id = config["configurable"]["thread_id"]
            checkpoint_id = config["configurable"].get("checkpoint_id")

            if not checkpoint_id:
                # Get latest checkpoint
                checkpoint_id = self._get_latest_checkpoint_id(thread_id)
                if not checkpoint_id:
                    logger.debug(f"No checkpoints found for thread {thread_id}")
                    return None

            # Retrieve checkpoint
            checkpoint_key = self._checkpoint_key(thread_id, checkpoint_id)
            checkpoint_data = self.redis_client.get(checkpoint_key)

            if not checkpoint_data:
                logger.debug(f"Checkpoint {checkpoint_id} not found for thread {thread_id}")
                return None

            # Deserialize checkpoint
            checkpoint = pickle.loads(checkpoint_data)

            # Retrieve metadata
            metadata_key = self._metadata_key(thread_id, checkpoint_id)
            metadata_json = self.redis_client.get(metadata_key)

            if metadata_json:
                metadata = json.loads(metadata_json)
            else:
                metadata = {}

            # Build config for this checkpoint
            checkpoint_config = {
                "configurable": {
                    "thread_id": thread_id,
                    "checkpoint_id": checkpoint_id
                }
            }

            logger.debug(f"Retrieved checkpoint {checkpoint_id} for thread {thread_id}")
            return (checkpoint_config, checkpoint, metadata)

        except Exception as e:
            logger.error(f"Error retrieving checkpoint: {e}", exc_info=True)
            return None

    def list(
        self,
        config: Dict[str, Any],
        before: Optional[str] = None,
        limit: Optional[int] = None
    ) -> Iterator[Tuple[Dict[str, Any], Checkpoint, CheckpointMetadata]]:
        """
        List checkpoints for a thread

        Args:
            config: Configuration dict with thread_id
            before: Optional checkpoint_id to start from
            limit: Optional limit on number of checkpoints

        Yields:
            Tuples of (config, checkpoint, metadata)
        """
        try:
            thread_id = config["configurable"]["thread_id"]
            list_key = self._checkpoint_list_key(thread_id)

            # Get checkpoint IDs in reverse chronological order
            if before:
                # Get checkpoints before the specified timestamp
                before_score = self.redis_client.zscore(list_key, before)
                checkpoint_ids = self.redis_client.zrevrangebyscore(
                    list_key,
                    before_score,
                    "-inf",
                    start=0,
                    num=limit if limit else -1
                )
            else:
                # Get latest checkpoints
                checkpoint_ids = self.redis_client.zrevrange(
                    list_key,
                    0,
                    limit - 1 if limit else -1
                )

            for checkpoint_id_bytes in checkpoint_ids:
                # Handle both bytes and strings (depending on Redis decode_responses setting)
                checkpoint_id = checkpoint_id_bytes.decode('utf-8') if isinstance(checkpoint_id_bytes, bytes) else checkpoint_id_bytes

                # Retrieve checkpoint
                checkpoint_key = self._checkpoint_key(thread_id, checkpoint_id)
                checkpoint_data = self.redis_client.get(checkpoint_key)

                if not checkpoint_data:
                    continue

                checkpoint = pickle.loads(checkpoint_data)

                # Retrieve metadata
                metadata_key = self._metadata_key(thread_id, checkpoint_id)
                metadata_json = self.redis_client.get(metadata_key)

                if metadata_json:
                    metadata = json.loads(metadata_json)
                else:
                    metadata = {}

                # Build config for this checkpoint
                checkpoint_config = {
                    "configurable": {
                        "thread_id": thread_id,
                        "checkpoint_id": checkpoint_id
                    }
                }

                yield (checkpoint_config, checkpoint, metadata)

        except Exception as e:
            logger.error(f"Error listing checkpoints: {e}", exc_info=True)
            return

    def _get_latest_checkpoint_id(self, thread_id: str) -> Optional[str]:
        """
        Get the most recent checkpoint ID for a thread

        Args:
            thread_id: Thread ID

        Returns:
            Latest checkpoint ID or None
        """
        try:
            list_key = self._checkpoint_list_key(thread_id)
            latest = self.redis_client.zrevrange(list_key, 0, 0)

            if latest:
                # Handle both bytes and strings (depending on Redis decode_responses setting)
                result = latest[0]
                logger.info(f"Most recent checkpoint from: {__file__} -- {result} with Type: {type(result)}")
                
                if not isinstance(result, bytes):
                    return result
                
                return result.decode('utf-8')

            return None

        except Exception as e:
            logger.error(f"Error getting latest checkpoint: {e}", exc_info=True)
            return None

    async def aget_tuple(
        self,
        config: Dict[str, Any]
    ) -> Optional[Tuple[Dict[str, Any], Checkpoint, CheckpointMetadata]]:
        """Async version of get_tuple (delegates to sync version)"""
        return self.get_tuple(config)

    async def aput(
        self,
        config: Dict[str, Any],
        checkpoint: Checkpoint,
        metadata: CheckpointMetadata,
        new_versions: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Async version of put (delegates to sync version)"""
        return self.put(config, checkpoint, metadata, new_versions)

    async def alist(
        self,
        config: Dict[str, Any],
        before: Optional[str] = None,
        limit: Optional[int] = None
    ) -> Iterator[Tuple[Dict[str, Any], Checkpoint, CheckpointMetadata]]:
        """Async version of list (delegates to sync version)"""
        return self.list(config, before, limit)

    def put_writes(
        self,
        config: Dict[str, Any],
        writes: List[Tuple[str, Any]],
        task_id: str
    ) -> None:
        """
        Store intermediate writes from a checkpoint

        Args:
            config: Configuration dict with thread_id
            writes: List of (channel, value) tuples
            task_id: Task identifier
        """
        # For this simple implementation, we don't need to store writes separately
        # They will be included in the checkpoint when put() is called
        pass

    async def aput_writes(
        self,
        config: Dict[str, Any],
        writes: List[Tuple[str, Any]],
        task_id: str
    ) -> None:
        """Async version of put_writes"""
        self.put_writes(config, writes, task_id)
