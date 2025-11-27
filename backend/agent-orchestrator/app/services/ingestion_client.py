"""
Client for interacting with the ingestion-query-service
"""
import logging
from typing import List, Dict, Any, Optional
import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from app.config import settings

logger = logging.getLogger(__name__)


class IngestionServiceClient:
    """Client for querying the ingestion-query-service"""
    
    def __init__(self):
        self.base_url = settings.INGESTION_SERVICE_URL
        self.bot_secret = settings.BOT_API_SECRET  # Use bot secret instead of API key
        self.timeout = 30.0
        
    def _get_headers(self) -> Dict[str, str]:
        """Get request headers with bot authentication"""
        headers = {
            "Content-Type": "application/json",
        }
        if self.bot_secret:
            headers["Authorization"] = f"Bearer {self.bot_secret}"
        return headers
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    async def query_documents(
        self,
        query: str,
        top_k: int = None,
        filters: Optional[Dict[str, Any]] = None,
        collection_name: str = None
    ) -> List[Dict[str, Any]]:
        """
        Query documents using RAG
        
        Args:
            query: Search query
            top_k: Number of results to return (default from config)
            filters: Optional metadata filters
            collection_name: ChromaDB collection to query (default: "clover_docs")
            
        Returns:
            List of document chunks with metadata and scores
        """
        top_k = top_k or settings.RAG_TOP_K
        collection_name = collection_name or "clover_docs"
        
        payload = {
            "query": query,
            "collection_name": collection_name,
            "top_k": top_k,
        }
        
        if filters:
            payload["filters"] = filters
        
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.base_url}/api/v1/query/bot",  # Use bot endpoint
                    json=payload,
                    headers=self._get_headers()
                )
                response.raise_for_status()
                
                result = response.json()
                
                # Extract results from response
                results = result.get("results", [])
                
                # Filter by score threshold and format documents
                documents = []
                for doc in results:
                    if doc.get("score", 0) >= settings.RAG_SCORE_THRESHOLD:
                        documents.append({
                            "id": doc.get("id"),
                            "text": doc.get("text"),
                            "metadata": doc.get("metadata", {}),
                            "score": doc.get("score", 0),
                            "source": doc.get("source", "unknown")
                        })
                
                logger.info(
                    f"Retrieved {len(documents)} documents (filtered from {len(results)}) "
                    f"for query: '{query[:50]}...'"
                )
                
                return documents
                
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error querying ingestion service: {e}")
            logger.error(f"Response: {e.response.text}")
            raise  # Re-raise to trigger retry
        except httpx.RequestError as e:
            logger.error(f"Request error querying ingestion service: {e}")
            raise  # Re-raise to trigger retry
        except Exception as e:
            logger.error(f"Unexpected error querying ingestion service: {e}")
            raise  # Re-raise to trigger retry
    
    async def health_check(self) -> bool:
        """
        Check if ingestion service is healthy
        
        Returns:
            True if service is healthy, False otherwise
        """
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(
                    f"{self.base_url}/api/v1/health",
                    headers=self._get_headers()
                )
                return response.status_code == 200
        except Exception as e:
            logger.error(f"Ingestion service health check failed: {e}")
            return False


# Global client instance
ingestion_client = IngestionServiceClient()
