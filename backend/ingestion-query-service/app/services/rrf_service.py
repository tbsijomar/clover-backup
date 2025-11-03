"""
Reciprocal Rank Fusion (RRF) Service

Combines results from multiple search strategies (dense and sparse) using RRF algorithm.
RRF is effective for merging ranked lists from different retrieval systems.

Formula: RRF_score(d) = sum(1 / (k + rank(d))) for all lists containing document d
where k is a constant (typically 60)
"""
import logging
from typing import List, Dict, Any
from collections import defaultdict

logger = logging.getLogger(__name__)


class RRFService:
    """Service for combining search results using Reciprocal Rank Fusion"""

    def __init__(self, k: int = 60):
        """
        Initialize RRF service

        Args:
            k: RRF constant (default: 60, recommended range: 60-100)
        """
        self.k = k

    def fuse_results(
        self,
        dense_results: List[Dict[str, Any]],
        sparse_results: List[Dict[str, Any]],
        dense_weight: float = 0.5,
        sparse_weight: float = 0.5
    ) -> List[Dict[str, Any]]:
        """
        Fuse dense and sparse search results using RRF

        Args:
            dense_results: Results from dense (vector) search
            sparse_results: Results from sparse (BM25) search
            dense_weight: Weight for dense results (0-1)
            sparse_weight: Weight for sparse results (0-1)

        Returns:
            Fused and re-ranked results
        """
        logger.info(
            f"Fusing {len(dense_results)} dense + {len(sparse_results)} sparse results"
        )

        # Track documents and their RRF scores
        doc_scores = defaultdict(float)
        doc_data = {}  # Store full document data

        # Process dense results
        for rank, result in enumerate(dense_results, start=1):
            doc_id = result['id']
            rrf_score = dense_weight / (self.k + rank)
            doc_scores[doc_id] += rrf_score

            # Store document data (use first occurrence)
            if doc_id not in doc_data:
                doc_data[doc_id] = result.copy()
                doc_data[doc_id]['dense_rank'] = rank
                doc_data[doc_id]['dense_score'] = result.get('score', 0.0)

        # Process sparse results
        for rank, result in enumerate(sparse_results, start=1):
            doc_id = result['id']
            rrf_score = sparse_weight / (self.k + rank)
            doc_scores[doc_id] += rrf_score

            # Store or update document data
            if doc_id not in doc_data:
                doc_data[doc_id] = result.copy()
                doc_data[doc_id]['sparse_rank'] = rank
                doc_data[doc_id]['sparse_score'] = result.get('score', 0.0)
            else:
                doc_data[doc_id]['sparse_rank'] = rank
                doc_data[doc_id]['sparse_score'] = result.get('score', 0.0)

        # Create fused results
        fused_results = []
        for doc_id, rrf_score in doc_scores.items():
            result = doc_data[doc_id].copy()
            result['score'] = rrf_score
            result['source'] = 'rrf_fused'

            # Add rank information
            result['rrf_details'] = {
                'dense_rank': result.pop('dense_rank', None),
                'sparse_rank': result.pop('sparse_rank', None),
                'dense_score': result.pop('dense_score', None),
                'sparse_score': result.pop('sparse_score', None),
                'rrf_score': rrf_score
            }

            fused_results.append(result)

        # Sort by RRF score (descending)
        fused_results.sort(key=lambda x: x['score'], reverse=True)

        logger.info(
            f"RRF fusion complete: {len(fused_results)} unique documents. "
            f"Top score: {fused_results[0]['score']:.4f}" if fused_results else "No results"
        )

        return fused_results

    def fuse_multiple_lists(
        self,
        result_lists: List[List[Dict[str, Any]]],
        weights: List[float] = None
    ) -> List[Dict[str, Any]]:
        """
        Fuse multiple result lists using RRF

        Args:
            result_lists: List of result lists to fuse
            weights: Optional weights for each list (must sum to 1.0)

        Returns:
            Fused and re-ranked results
        """
        if not result_lists:
            return []

        # Default to equal weights
        if weights is None:
            weights = [1.0 / len(result_lists)] * len(result_lists)

        # Validate weights
        if len(weights) != len(result_lists):
            raise ValueError("Number of weights must match number of result lists")

        if abs(sum(weights) - 1.0) > 0.01:
            raise ValueError("Weights must sum to 1.0")

        logger.info(f"Fusing {len(result_lists)} result lists with weights {weights}")

        # Track documents and their RRF scores
        doc_scores = defaultdict(float)
        doc_data = {}

        # Process each result list
        for list_idx, (results, weight) in enumerate(zip(result_lists, weights)):
            for rank, result in enumerate(results, start=1):
                doc_id = result['id']
                rrf_score = weight / (self.k + rank)
                doc_scores[doc_id] += rrf_score

                # Store document data (use first occurrence)
                if doc_id not in doc_data:
                    doc_data[doc_id] = result.copy()

        # Create fused results
        fused_results = []
        for doc_id, rrf_score in doc_scores.items():
            result = doc_data[doc_id].copy()
            result['score'] = rrf_score
            result['source'] = 'rrf_fused_multi'
            fused_results.append(result)

        # Sort by RRF score (descending)
        fused_results.sort(key=lambda x: x['score'], reverse=True)

        logger.info(f"Multi-list RRF fusion complete: {len(fused_results)} unique documents")

        return fused_results


# Global instance
rrf_service = RRFService(k=60)
