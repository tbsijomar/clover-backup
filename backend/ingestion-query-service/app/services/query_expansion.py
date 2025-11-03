"""
Query Expansion Service using GPT-4o-mini

Expands a single query into multiple variations to improve retrieval coverage.
"""
import logging
from typing import List
from openai import OpenAI
from tenacity import retry, stop_after_attempt, wait_exponential

from ..config import settings

logger = logging.getLogger(__name__)


class QueryExpansionService:
    """Service for expanding queries using GPT-4o-mini"""

    def __init__(self):
        """Initialize OpenAI client"""
        self.client = OpenAI(api_key=settings.OPENAI_API_KEY)
        self.model = settings.OPENAI_MODEL_METADATA  # gpt-4o-mini
        self.temperature = 0.3  # Slightly creative for variations

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    def expand_query(self, query: str, num_expansions: int = 2) -> List[str]:
        """
        Expand a query into multiple variations

        Args:
            query: Original search query
            num_expansions: Number of additional queries to generate (default: 2)

        Returns:
            List of expanded queries (including original)
        """
        logger.info(f"Expanding query: '{query}'")

        try:
            prompt = f"""You are a search query expert. Given a user's search query, generate {num_expansions} alternative queries that:
1. Capture the same intent but use different words or phrasing
2. Include relevant synonyms, related terms, or technical variations
3. Maintain the original query's specificity and context

Original query: "{query}"

Generate exactly {num_expansions} alternative queries. Return ONLY the queries, one per line, without numbering or explanation."""

            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a search query expansion expert. Generate alternative search queries that improve retrieval coverage."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=self.temperature,
                max_tokens=200
            )

            # Parse response
            expanded_text = response.choices[0].message.content.strip()
            expanded_queries = [q.strip() for q in expanded_text.split('\n') if q.strip()]

            # Ensure we have the right number of queries
            expanded_queries = expanded_queries[:num_expansions]

            # Always include original query first
            all_queries = [query] + expanded_queries

            logger.info(f"Expanded to {len(all_queries)} queries: {all_queries}")

            return all_queries

        except Exception as e:
            logger.error(f"Error expanding query: {e}", exc_info=True)
            # Fallback: return just the original query
            return [query]


# Global instance
query_expansion_service = QueryExpansionService()
