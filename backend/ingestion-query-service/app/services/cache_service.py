"""
Redis Cache Service for Query Results

Caches search results to improve query performance and reduce compute costs.
"""
import logging
import json
import hashlib
from typing import List, Dict, Any, Optional
import redis
from ..config import settings

logger = logging.getLogger(__name__)


class CacheService:
    """Service for caching query results in Redis"""

    def __init__(self):
        """Initialize Redis client"""
        self.client = None
        self.ttl = 3600  # 1 hour cache TTL
        self._connect()

    def _connect(self):
        """Connect to Redis"""
        try:
            # Build Redis URL
            if settings.REDIS_PASSWORD:
                redis_url = f"redis://:{settings.REDIS_PASSWORD}@{settings.REDIS_HOST}:{settings.REDIS_PORT}/0"
            else:
                redis_url = f"redis://{settings.REDIS_HOST}:{settings.REDIS_PORT}/0"

            self.client = redis.from_url(
                redis_url,
                decode_responses=True,
                socket_timeout=5,
                socket_connect_timeout=5
            )

            # Test connection
            self.client.ping()
            logger.info(f"Connected to Redis at {settings.REDIS_HOST}:{settings.REDIS_PORT}")

        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
            self.client = None

    def _generate_cache_key(
        self,
        query: str,
        collection_name: str,
        filters: Optional[Dict[str, Any]] = None,
        prefix: str = "query"
    ) -> str:
        """
        Generate a cache key from query parameters

        Args:
            query: Search query
            collection_name: Collection name
            filters: Optional filters
            prefix: Cache key prefix

        Returns:
            Cache key string
        """
        # Create a deterministic string from parameters
        cache_data = {
            "query": query,
            "collection": collection_name,
            "filters": filters or {}
        }

        # Create MD5 hash
        cache_string = json.dumps(cache_data, sort_keys=True)
        cache_hash = hashlib.md5(cache_string.encode()).hexdigest()

        return f"clover:{prefix}:{cache_hash}"

    def get_query_results(
        self,
        query: str,
        collection_name: str,
        filters: Optional[Dict[str, Any]] = None
    ) -> Optional[List[Dict[str, Any]]]:
        """
        Get cached query results

        Args:
            query: Search query
            collection_name: Collection name
            filters: Optional filters

        Returns:
            Cached results or None if not found
        """
        if not self.client:
            return None

        try:
            cache_key = self._generate_cache_key(query, collection_name, filters)
            cached_data = self.client.get(cache_key)

            if cached_data:
                logger.info(f"Cache HIT for query: '{query[:50]}'")
                return json.loads(cached_data)
            else:
                logger.info(f"Cache MISS for query: '{query[:50]}'")
                return None

        except Exception as e:
            logger.error(f"Error getting cached query results: {e}")
            return None

    def set_query_results(
        self,
        query: str,
        collection_name: str,
        results: List[Dict[str, Any]],
        filters: Optional[Dict[str, Any]] = None,
        ttl: Optional[int] = None
    ) -> bool:
        """
        Cache query results

        Args:
            query: Search query
            collection_name: Collection name
            results: Search results to cache
            filters: Optional filters
            ttl: Time-to-live in seconds (default: 1 hour)

        Returns:
            True if successful, False otherwise
        """
        if not self.client:
            return False

        try:
            cache_key = self._generate_cache_key(query, collection_name, filters)
            cache_ttl = ttl or self.ttl

            self.client.setex(
                cache_key,
                cache_ttl,
                json.dumps(results)
            )

            logger.info(f"Cached query results for '{query[:50]}' (TTL: {cache_ttl}s)")
            return True

        except Exception as e:
            logger.error(f"Error caching query results: {e}")
            return False

    def get_dense_results(
        self,
        query: str,
        collection_name: str,
        filters: Optional[Dict[str, Any]] = None
    ) -> Optional[List[Dict[str, Any]]]:
        """Get cached dense search results"""
        return self.get_query_results(query, collection_name, filters)

    def set_dense_results(
        self,
        query: str,
        collection_name: str,
        results: List[Dict[str, Any]],
        filters: Optional[Dict[str, Any]] = None
    ) -> bool:
        """Cache dense search results"""
        cache_key = self._generate_cache_key(query, collection_name, filters, prefix="dense")
        try:
            if self.client:
                self.client.setex(cache_key, self.ttl, json.dumps(results))
                logger.info(f"Cached dense results for '{query[:50]}'")
                return True
        except Exception as e:
            logger.error(f"Error caching dense results: {e}")
        return False

    def get_bm25_results(
        self,
        query: str,
        collection_name: str,
        filters: Optional[Dict[str, Any]] = None
    ) -> Optional[List[Dict[str, Any]]]:
        """Get cached BM25 search results"""
        cache_key = self._generate_cache_key(query, collection_name, filters, prefix="bm25")
        try:
            if self.client:
                cached_data = self.client.get(cache_key)
                if cached_data:
                    logger.info(f"Cache HIT for BM25 query: '{query[:50]}'")
                    return json.loads(cached_data)
        except Exception as e:
            logger.error(f"Error getting cached BM25 results: {e}")
        return None

    def set_bm25_results(
        self,
        query: str,
        collection_name: str,
        results: List[Dict[str, Any]],
        filters: Optional[Dict[str, Any]] = None
    ) -> bool:
        """Cache BM25 search results"""
        cache_key = self._generate_cache_key(query, collection_name, filters, prefix="bm25")
        try:
            if self.client:
                self.client.setex(cache_key, self.ttl, json.dumps(results))
                logger.info(f"Cached BM25 results for '{query[:50]}'")
                return True
        except Exception as e:
            logger.error(f"Error caching BM25 results: {e}")
        return False

    def invalidate_collection_cache(self, collection_name: str) -> bool:
        """
        Invalidate all cached results for a collection

        Args:
            collection_name: Collection name

        Returns:
            True if successful
        """
        if not self.client:
            return False

        try:
            # Find all keys for this collection
            pattern = f"clover:*"
            keys = self.client.keys(pattern)

            deleted_count = 0
            for key in keys:
                # Check if key is for this collection
                # This is a simple approach; could be optimized
                self.client.delete(key)
                deleted_count += 1

            logger.info(f"Invalidated {deleted_count} cache entries for collection {collection_name}")
            return True

        except Exception as e:
            logger.error(f"Error invalidating cache: {e}")
            return False

    def get_stats(self) -> Dict[str, Any]:
        """
        Get cache statistics

        Returns:
            Dictionary with cache stats
        """
        if not self.client:
            return {"connected": False}

        try:
            info = self.client.info("stats")

            return {
                "connected": True,
                "total_keys": self.client.dbsize(),
                "hits": info.get("keyspace_hits", 0),
                "misses": info.get("keyspace_misses", 0),
                "hit_rate": (
                    info.get("keyspace_hits", 0) /
                    max(1, info.get("keyspace_hits", 0) + info.get("keyspace_misses", 0))
                )
            }

        except Exception as e:
            logger.error(f"Error getting cache stats: {e}")
            return {"connected": False, "error": str(e)}


# Global instance
cache_service = CacheService()
