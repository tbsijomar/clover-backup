"""
BM25 Sparse Search Service

Implements BM25 (Best Matching 25) algorithm for sparse keyword-based search.
This complements dense vector search with exact keyword matching.

Uses LangChain's BM25Retriever as per bm25_common_setup.md
"""
import logging
from typing import List, Dict, Any, Optional
from langchain_community.retrievers import BM25Retriever
from langchain_core.documents import Document
import tiktoken

logger = logging.getLogger(__name__)


class BM25SearchService:
    """Service for BM25-based sparse search using LangChain"""

    def __init__(self):
        """Initialize BM25 search service with tiktoken tokenizer"""
        try:
            # Use tiktoken for consistent tokenization with OpenAI models
            self.tiktoken_tokenizer = tiktoken.get_encoding("cl100k_base")
            logger.info("Initialized BM25 service with tiktoken tokenizer")
        except Exception as e:
            logger.warning(f"Failed to initialize tiktoken, will use default tokenizer: {e}")
            self.tiktoken_tokenizer = None

    def search(
        self,
        query: str,
        documents: List[Dict[str, Any]],
        top_k: int = 15
    ) -> List[Dict[str, Any]]:
        """
        Perform BM25 search on a list of documents

        Args:
            query: Search query
            documents: List of document dicts with 'id', 'text', 'metadata'
            top_k: Number of top results to return

        Returns:
            List of search results with BM25 scores
        """
        if not documents:
            logger.warning("No documents provided for BM25 search")
            return []

        try:
            # Convert to LangChain Document objects
            langchain_docs = []
            for doc in documents:
                langchain_docs.append(
                    Document(
                        page_content=doc.get('text', ''),
                        metadata={
                            'id': doc.get('id', ''),
                            **doc.get('metadata', {})
                        }
                    )
                )

            # Create BM25 retriever
            retriever = BM25Retriever.from_documents(
                langchain_docs,
                k=top_k,
                preprocess_func=self.tiktoken_tokenizer.encode if self.tiktoken_tokenizer else None
            )

            # Retrieve documents
            retrieved_docs = retriever.invoke(query)

            # Convert back to our format
            results = []
            for idx, doc in enumerate(retrieved_docs):
                # BM25Retriever doesn't return scores directly, so we'll use inverse rank
                # The first result is the best, so higher rank = higher score
                score = 1.0 / (idx + 1)  # Simple inverse rank scoring

                results.append({
                    'id': doc.metadata.get('id', f'doc_{idx}'),
                    'text': doc.page_content,
                    'metadata': {k: v for k, v in doc.metadata.items() if k != 'id'},
                    'score': float(score),
                    'source': 'sparse_bm25'
                })

            logger.info(
                f"BM25 search returned {len(results)} results for query: '{query[:50]}'"
            )

            return results

        except Exception as e:
            logger.error(f"Error in BM25 search: {e}", exc_info=True)
            return []

    def search_with_expanded_queries(
        self,
        queries: List[str],
        documents: List[Dict[str, Any]],
        top_k: int = 15
    ) -> List[Dict[str, Any]]:
        """
        Perform BM25 search with multiple queries and merge results

        Args:
            queries: List of search queries (original + expanded)
            documents: List of document dicts
            top_k: Number of top results to return

        Returns:
            Merged and deduplicated search results
        """
        if not queries:
            logger.warning("No queries provided for BM25 search")
            return []

        all_results = {}  # doc_id -> result dict (with max score)

        for query in queries:
            results = self.search(query, documents, top_k=top_k * 2)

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
        )[:top_k]

        logger.info(f"Merged BM25 results from {len(queries)} queries: {len(merged_results)} unique docs")

        return merged_results


# Global instance
bm25_search_service = BM25SearchService()
