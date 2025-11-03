"""
Embedding service using OpenAI text-embedding-3-large
"""
from typing import List
import logging
from openai import OpenAI
from tenacity import retry, stop_after_attempt, wait_exponential
from ..config import settings

logger = logging.getLogger(__name__)


class EmbeddingService:
    """Generate embeddings using OpenAI text-embedding-3-large"""
    
    def __init__(self):
        try:
            self.client = OpenAI(api_key=settings.OPENAI_API_KEY)
            self.model = settings.OPENAI_MODEL_EMBEDDING
            
            logger.info("EmbeddingService initialized successfully")
        except Exception as e:
            logger.error(f"Error initializing EmbeddingService: {e}")
            raise RuntimeError("Failed to initialize EmbeddingService") from e
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    def embed_text(self, text: str) -> List[float]:
        """
        Generate embedding for a single text
        
        Args:
            text: Text to embed
            
        Returns:
            Embedding vector (list of floats)
        """
        try:
            response = self.client.embeddings.create(
                model=self.model,
                input=text,
                encoding_format="float"
            )
            
            logger.info(f"Generated embedding of length {len(response.data[0].embedding)}")
            
            return response.data[0].embedding
            
        except Exception as e:
            logger.error(f"Error generating embedding: {e}")
            raise
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for multiple texts
        
        Args:
            texts: List of texts to embed
            
        Returns:
            List of embedding vectors
        """
        try:
            # OpenAI API supports batch embedding (up to 2048 inputs)
            # Split into smaller batches if needed
            batch_size = 100
            all_embeddings = []
            
            for i in range(0, len(texts), batch_size):
                batch = texts[i:i + batch_size]
                
                response = self.client.embeddings.create(
                    model=self.model,
                    input=batch,
                    encoding_format="float"
                )
                
                # Extract embeddings in order
                batch_embeddings = [item.embedding for item in response.data]
                all_embeddings.extend(batch_embeddings)
            
            return all_embeddings
            
        except Exception as e:
            logger.error(f"Error generating batch embeddings: {e}")
            raise


# Create global embedding service instance
embedding_service = EmbeddingService()

if __name__ == "__main__":
    # Test embedding service
    test_text = "This is a test sentence for embedding."
    embedding = embedding_service.embed_text(test_text)
    print(f"Embedding length: {len(embedding)}")
