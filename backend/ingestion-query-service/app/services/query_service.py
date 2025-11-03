"""
Query Service Orchestrator

Implements the complete query pipeline:
1. Query Expansion (GPT-4o-mini)
2. Dense Search (ChromaDB) + Sparse Search (BM25)
3. Reciprocal Rank Fusion (RRF)
4. Reranking (JINA AI)

With Redis caching at multiple stages for performance optimization.
"""
import logging
import time
from typing import List, Dict, Any, Optional

from .query_expansion import query_expansion_service
from .chromadb_service import chromadb_service
from .bm25_search import bm25_search_service
from .rrf_service import rrf_service
from .reranker_service import reranker_service
from .cache_service import cache_service

logger = logging.getLogger(__name__)


class QueryService:
    """Main query orchestration service"""

    def __init__(self):
        """Initialize query service"""
        self.query_expansion = query_expansion_service
        self.chromadb = chromadb_service
        self.bm25 = bm25_search_service
        self.rrf = rrf_service
        self.reranker = reranker_service
        self.cache = cache_service

    def query(
        self,
        query: str,
        collection_name: str = "clover_docs",
        top_k: int = 10,
        filters: Optional[Dict[str, Any]] = None,
        use_cache: bool = True,
        expand_queries: bool = True,
        use_hybrid_search: bool = True,
        use_reranking: bool = True
    ) -> Dict[str, Any]:
        """
        Execute complete query pipeline

        Args:
            query: User query
            collection_name: ChromaDB collection name
            top_k: Number of final results to return
            filters: Optional metadata filters
            use_cache: Whether to use Redis caching
            expand_queries: Whether to expand queries with GPT-4o-mini
            use_hybrid_search: Whether to use dense + sparse (BM25) search
            use_reranking: Whether to rerank with JINA AI

        Returns:
            Query response with results and metadata
        """
        start_time = time.time()
        logger.info(f"Starting query pipeline for: '{query[:50]}...'")

        # Check cache first
        cache_hit = False
        if use_cache:
            cached_results = self.cache.get_query_results(query, collection_name, filters)
            if cached_results:
                cache_hit = True
                processing_time = (time.time() - start_time) * 1000
                logger.info(f"Query completed from cache in {processing_time:.2f}ms")
                return {
                    'query': query,
                    'expanded_queries': [],
                    'results': cached_results,
                    'total_results': len(cached_results),
                    'processing_time_ms': processing_time,
                    'cache_hit': True,
                    'search_strategy': 'cached'
                }

        # Step 1: Query Expansion
        expanded_queries = [query]
        if expand_queries:
            try:
                expanded_queries = self.query_expansion.expand_query(query, num_expansions=2)
                logger.info(f"Expanded query to {len(expanded_queries)} variations")
            except Exception as e:
                logger.error(f"Query expansion failed: {e}")
                expanded_queries = [query]

        # Step 2: Dense Search (ChromaDB)
        dense_results = []
        try:
            dense_results = self.chromadb.dense_search_multi_query(
                collection_name=collection_name,
                queries=expanded_queries,
                n_results=15,
                where_filter=filters
            )
            logger.info(f"Dense search returned {len(dense_results)} results")
        except Exception as e:
            logger.error(f"Dense search failed: {e}")

        # Step 3: Sparse Search (BM25) - if hybrid search enabled
        sparse_results = []
        if use_hybrid_search:
            try:
                # Get all documents for BM25 search
                all_documents = self.chromadb.get_all_documents(
                    collection_name=collection_name,
                    where_filter=filters,
                    limit=10000
                )

                if all_documents:
                    sparse_results = self.bm25.search_with_expanded_queries(
                        queries=expanded_queries,
                        documents=all_documents,
                        top_k=15
                    )
                    logger.info(f"Sparse search returned {len(sparse_results)} results")
                else:
                    logger.warning("No documents retrieved for BM25 search")
            except Exception as e:
                logger.error(f"Sparse search failed: {e}")

        # Step 4: Fusion (RRF)
        fused_results = []
        search_strategy = "dense_only"

        if dense_results and sparse_results:
            try:
                fused_results = self.rrf.fuse_results(
                    dense_results=dense_results,
                    sparse_results=sparse_results,
                    dense_weight=0.5,
                    sparse_weight=0.5
                )
                search_strategy = "hybrid_rrf"
                logger.info(f"RRF fusion produced {len(fused_results)} results")
            except Exception as e:
                logger.error(f"RRF fusion failed: {e}")
                fused_results = dense_results
                search_strategy = "dense_only"
        elif dense_results:
            fused_results = dense_results
            search_strategy = "dense_only"
        elif sparse_results:
            fused_results = sparse_results
            search_strategy = "sparse_only"

        # Step 5: Reranking (JINA AI)
        final_results = fused_results
        if use_reranking and fused_results:
            try:
                final_results = self.reranker.rerank(
                    query=query,
                    results=fused_results,
                    top_n=top_k
                )
                search_strategy += "_reranked"
                logger.info(f"Reranking produced {len(final_results)} final results")
            except Exception as e:
                logger.error(f"Reranking failed: {e}")
                final_results = fused_results[:top_k]
        else:
            final_results = fused_results[:top_k]

        # Cache results
        if use_cache and final_results:
            self.cache.set_query_results(
                query=query,
                collection_name=collection_name,
                results=final_results,
                filters=filters
            )

        processing_time = (time.time() - start_time) * 1000
        logger.info(f"Query pipeline completed in {processing_time:.2f}ms with {len(final_results)} results")

        return {
            'query': query,
            'expanded_queries': expanded_queries[1:] if len(expanded_queries) > 1 else [],
            'results': final_results,
            'total_results': len(final_results),
            'processing_time_ms': processing_time,
            'cache_hit': cache_hit,
            'search_strategy': search_strategy
        }


# Global instance
query_service = QueryService()
