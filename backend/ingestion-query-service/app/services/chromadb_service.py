"""
ChromaDB service for document storage and retrieval
"""
from typing import List, Dict, Any, Optional
import logging
import uuid
from datetime import datetime
import chromadb
from tenacity import retry, stop_after_attempt, wait_exponential
from chromadb.utils.embedding_functions import OpenAIEmbeddingFunction
from app.config import settings

logger = logging.getLogger(__name__)


class ChromaDBService:
    """Service for interacting with ChromaDB"""
    
    def __init__(self):
        """Initialize ChromaDB client"""
        self.client = None
        self._connect()
    
    def _connect(self):
        """Connect to ChromaDB server"""
        try:         
            self.client = chromadb.HttpClient(
                host=settings.CHROMADB_HOST,
                port=settings.CHROMADB_PORT,
                ssl=settings.CHROMADB_SSL
            )
            
            # Test connection
            heartbeat = self.client.heartbeat()
            
            logger.info(f"Connected to ChromaDB: {heartbeat}ms")
            
        except Exception as e:
            logger.error(f"Failed to connect to ChromaDB: {e}")
            raise
    
    def get_collection(self, collection_name: str):
        """Get or create a collection"""
        try:
            collection = self.client.get_or_create_collection(
                name=collection_name,
                embedding_function=OpenAIEmbeddingFunction(
                    model_name=settings.OPENAI_MODEL_EMBEDDING,
                    api_key=settings.OPENAI_API_KEY
                    ),
                metadata={
                    "domain": "direc_internalcls",
                    "description": "Project Clover document collection",
                    "hnsw:space": "cosine"
                }
            )
            return collection
        except Exception as e:
            logger.error(f"Error getting collection {collection_name}: {e}")
            raise
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    def upsert_documents(
        self,
        collection_name: str,
        texts: List[str],
        embeddings: List[List[float]],
        metadatas: List[Dict[str, Any]],
        job_id: str
    ) -> Dict[str, Any]:
        """
        Upsert documents to ChromaDB collection
        
        Args:
            collection_name: Name of the collection
            texts: List of text chunks
            embeddings: List of embedding vectors
            metadatas: List of metadata dicts
            job_id: Ingestion job ID
            
        Returns:
            Dictionary with success info
        """
        try:
            collection = self.get_collection(collection_name)
            
            # Generate IDs
            ids = [str(uuid.uuid4()) for _ in texts]
            
            # Add timestamp and job_id to metadata
            timestamp = datetime.utcnow().isoformat()
            for metadata in metadatas:
                metadata["ingest_job_id"] = job_id
                metadata["ingested_at"] = timestamp
            
            # Upsert in batches
            batch_size = settings.BATCH_SIZE
            total = len(texts)
            success_count = 0
            
            for i in range(0, total, batch_size):
                batch_end = min(i + batch_size, total)
                
                collection.upsert(
                    ids=ids[i:batch_end],
                    documents=texts[i:batch_end],
                    embeddings=embeddings[i:batch_end],
                    metadatas=metadatas[i:batch_end]
                )
                
                success_count += (batch_end - i)
                logger.info(f"Upserted batch {i//batch_size + 1}: {success_count}/{total} documents")
            
            return {
                "success": True,
                "collection": collection_name,
                "documents_added": success_count,
                "job_id": job_id,
                "error": None
            }
            
        except Exception as e:
            logger.error(f"Error upserting documents to {collection_name}: {e}")
            return {
                "success": False,
                "collection": collection_name,
                "documents_added": 0,
                "job_id": job_id,
                "error": str(e)
            }
    
    def query_collection(
        self,
        collection_name: str,
        query_text: str,
        n_results: int = 5,
        where_filter: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Query collection for similar documents
        
        Args:
            collection_name: Name of the collection
            query_text: Query text
            n_results: Number of results to return
            where_filter: Optional metadata filter
            
        Returns:
            Query results
        """
        try:
            collection = self.get_collection(collection_name)
            
            results = collection.query(
                query_texts=[query_text],
                n_results=n_results,
                where=where_filter,
                include=["documents", "metadatas", "distances"]
            )
            
            return {
                "success": True,
                "results": results,
                "error": None
            }
            
        except Exception as e:
            logger.error(f"Error querying collection {collection_name}: {e}")
            return {
                "success": False,
                "results": None,
                "error": str(e)
            }
    
    def delete_by_job_id(self, collection_name: str, job_id: str) -> Dict[str, Any]:
        """
        Delete all documents from a specific ingestion job
        
        Args:
            collection_name: Name of the collection
            job_id: Ingestion job ID
            
        Returns:
            Delete result
        """
        try:
            collection = self.get_collection(collection_name)
            
            # Delete by metadata filter
            collection.delete(
                where={"ingest_job_id": job_id}
            )
            
            return {
                "success": True,
                "job_id": job_id,
                "error": None
            }
            
        except Exception as e:
            logger.error(f"Error deleting documents for job {job_id}: {e}")
            return {
                "success": False,
                "job_id": job_id,
                "error": str(e)
            }
    
    def get_collection_stats(self, collection_name: str) -> Dict[str, Any]:
        """Get statistics for a collection"""
        try:
            collection = self.get_collection(collection_name)

            return {
                "success": True,
                "stats": {
                    "name": collection.name,
                    "count": collection.count(),
                    "metadata": collection.metadata
                },
                "error": None
            }

        except Exception as e:
            logger.error(f"Error getting stats for {collection_name}: {e}")
            return {
                "success": False,
                "stats": None,
                "error": str(e)
            }

    def dense_search(
        self,
        collection_name: str,
        query_text: str,
        n_results: int = 15,
        where_filter: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Perform dense vector search using ChromaDB embeddings

        Args:
            collection_name: Name of the collection
            query_text: Query text
            n_results: Number of results to return
            where_filter: Optional metadata filter

        Returns:
            List of search results with normalized scores
        """
        try:
            collection = self.get_collection(collection_name)

            results = collection.query(
                query_texts=[query_text],
                n_results=n_results,
                where=where_filter,
                include=["documents", "metadatas", "distances"]
            )

            # Transform results to standard format
            formatted_results = []
            if results and results.get('ids') and results['ids'][0]:
                for i in range(len(results['ids'][0])):
                    # Convert distance to similarity score (1 - distance for cosine)
                    distance = results['distances'][0][i]
                    score = 1.0 - distance

                    formatted_results.append({
                        'id': results['ids'][0][i],
                        'text': results['documents'][0][i],
                        'metadata': results['metadatas'][0][i],
                        'score': float(score),
                        'source': 'dense_chromadb'
                    })

            logger.info(f"Dense search returned {len(formatted_results)} results")
            return formatted_results

        except Exception as e:
            logger.error(f"Error in dense search for {collection_name}: {e}", exc_info=True)
            return []

    def dense_search_multi_query(
        self,
        collection_name: str,
        queries: List[str],
        n_results: int = 15,
        where_filter: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Perform dense search with multiple queries and merge results

        Args:
            collection_name: Name of the collection
            queries: List of query texts (original + expanded)
            n_results: Number of results to return
            where_filter: Optional metadata filter

        Returns:
            Merged and deduplicated search results
        """
        all_results = {}  # doc_id -> result dict (with max score)

        for query in queries:
            results = self.dense_search(
                collection_name,
                query,
                n_results=n_results * 2,  # Get more to account for overlap
                where_filter=where_filter
            )

            for result in results:
                doc_id = result['id']
                # Keep highest score across all queries
                if doc_id not in all_results or result['score'] > all_results[doc_id]['score']:
                    all_results[doc_id] = result

        # Sort by score and take top_k
        merged_results = sorted(
            all_results.values(),
            key=lambda x: x['score'],
            reverse=True
        )[:n_results]

        logger.info(
            f"Merged dense search from {len(queries)} queries: "
            f"{len(merged_results)} unique docs"
        )

        return merged_results

    def get_all_documents(
        self,
        collection_name: str,
        where_filter: Optional[Dict[str, Any]] = None,
        limit: int = 10000
    ) -> List[Dict[str, Any]]:
        """
        Get all documents from a collection (for BM25 search)

        Args:
            collection_name: Name of the collection
            where_filter: Optional metadata filter
            limit: Maximum number of documents to retrieve

        Returns:
            List of all documents with metadata
        """
        try:
            collection = self.get_collection(collection_name)

            # Get documents
            results = collection.get(
                where=where_filter,
                limit=limit,
                include=["documents", "metadatas"]
            )

            # Transform to standard format
            documents = []
            if results and results.get('ids'):
                for i in range(len(results['ids'])):
                    documents.append({
                        'id': results['ids'][i],
                        'text': results['documents'][i] if results['documents'] else '',
                        'metadata': results['metadatas'][i] if results['metadatas'] else {}
                    })

            logger.info(f"Retrieved {len(documents)} documents from {collection_name}")
            return documents

        except Exception as e:
            logger.error(f"Error getting all documents from {collection_name}: {e}", exc_info=True)
            return []


# Create global ChromaDB service instance
chromadb_service = ChromaDBService()

if __name__ == "__main__":
    
    # Simple Connection Test
    service = ChromaDBService()
    
    # Query Test
    returned_docs = service.query_collection(
        collection_name="clover_docs",
        query_text="What is Project Clover?",
        n_results=3
    )
    
    print(
        f"\n\n".join(
            [str(doc) for doc in returned_docs.get("results").get("documents", [])]
        )
    )
    
    # Dense Search Test
    dense_results = service.dense_search(
        collection_name="clover_docs",
        query_text="Explain Project Clover",
        n_results=5
    )
    
    for res in dense_results:
        print(f"Score: {res['score']:.4f} | Text: {res['text']}")
        
    
    # Multi-Query Dense Search Test
    multi_results = service.dense_search_multi_query(
        collection_name="clover_docs",
        queries=["Explain Project Clover", "What is Project Clover?", "Details about Project Clover"],
        n_results=5
    )
    
    for res in multi_results:
        print(f"Score: {res['score']:.4f} | Text: {res['text']}")
        
    
    
