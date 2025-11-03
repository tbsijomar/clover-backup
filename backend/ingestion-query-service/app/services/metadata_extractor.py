"""
Metadata extraction service using GPT-4o-mini
"""
from typing import Dict, Any, Optional
import json
import logging
from pathlib import Path
# from langchain_openai import ChatOpenAI
from langchain.chat_models import init_chat_model
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableSerializable
from typing import Union
from tenacity import retry, stop_after_attempt, wait_exponential

from app.config import settings
from app.services.utils import load_prompts
from app.services.data_model import MetaDataAgentOutput

logger = logging.getLogger(__name__)


class MetadataExtractor:
    """Extract structured metadata from document chunks using GPT-4o-mini"""
    
    def __init__(self):
        
        try:
            self.client = init_chat_model(
                model=f"openai:{settings.OPENAI_MODEL_METADATA}",
                api_key=settings.OPENAI_API_KEY,
                temperature=settings.OPENAI_TEMPERATURE
            )
            
            self.prompts_file_path = Path(__file__).parent / "prompts.yaml" or "app/services/prompts.yaml"
            
            # Build and cache the agent once during initialization
            self._agent = None
            
            logger.info("MetadataExtractor initialized successfully")
            
        except Exception as e:
            logger.error(f"Error initializing MetadataExtractor: {e}")
            raise RuntimeError("Failed to initialize MetadataExtractor") from e
    
    def _get_agent(self) -> RunnableSerializable:
        """
        Get the cached metadata extractor agent, building it if necessary.
        This ensures the agent is built only once and reused for all chunks.
        """
        if self._agent is None:
            self._agent = self._build_metadata_extractor_agent()
            logger.info("Metadata extractor agent cached for reuse")
        return self._agent
    
    def _build_prompt(self) -> str:
        """Build prompt for metadata extraction"""
        prompts = load_prompts(file_path=self.prompts_file_path).get("metadata_extractor_agent_prompt", "")
        
        return prompts
    
    def _build_metadata_extractor_agent(self) -> RunnableSerializable:
        
        try:
            # Load system prompt
            metadata_agent_system_prompt = self._build_prompt()
            
            # Build prompt template
            metadata_agent_prompt = ChatPromptTemplate.from_messages(
                [
                    ("system", metadata_agent_system_prompt)
                ]
            )
            
            # Create the metadata extractor agent
            metadata_extractor_agent = self.client
            
            # Bind Agent with the Data Model for Structured Output
            metadata_extractor_agent_with_structured_output = metadata_extractor_agent.with_structured_output(MetaDataAgentOutput)
            
            # Chain the prompt with the agent
            metadata_extractor_agent = metadata_agent_prompt | metadata_extractor_agent_with_structured_output
            
            logger.info("Metadata extractor agent built successfully")
            
            return metadata_extractor_agent
        
        except Exception as e:
            logger.error(f"Error building metadata extractor agent: {e}")
            raise RuntimeError("Failed to build metadata extractor agent") from e
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    def extract(
        self, 
        chunk_text: str, 
        chunk_index: int
    ) -> Dict[str, Any]:
        """
        Extract metadata from a document chunk
        
        Args:
            chunk_text: The text content of the chunk
            filepath: Original filename
            chunk_index: Index of the chunk
            
        Returns:
            Dictionary with extracted metadata
        """
        try:
            # Get the cached metadata extractor agent
            metadata_extractor_agent = self._get_agent()
            
            # Invoke the agent with the chunk text
            response: MetadataExtractor = metadata_extractor_agent.invoke(input={"$chunk": chunk_text})
            
            # Parse the response to dictionary
            metadata = response.model_dump()
            
            logger.info(f"Extracted metadata for chunk {chunk_index}: {metadata}")
            
            # Validate required fields
            required_fields = ["system", "module", "version", "topics", "chunk_type"]
            for field in required_fields:
                if field not in metadata:
                    metadata[field] = "Unknown" if field != "topics" else []
            
            # Add chunk index
            metadata["chunk_index"] = chunk_index
            
            return {
                "success": True,
                "metadata": metadata,
                "error": None
            }
            
        except Exception as e:
            logger.error(f"Error extracting metadata for chunk {chunk_index}: {e}")
            
            # Return default metadata on failure
            return {
                "success": False,
                "metadata": {
                    "system": "Unknown",
                    "module": "Unknown",
                    "version": "Unknown",
                    "topics": [],
                    "chunk_type": "text",
                    "chunk_index": chunk_index
                },
                "error": str(e)
            }
    
    def extract_batch(
        self, 
        chunks: list[str], 
    ) -> list[Dict[str, Any]]:
        """
        Extract metadata for multiple chunks
        
        Args:
            chunks: List of text chunks
            filename: Original filename
            
        Returns:
            List of metadata dictionaries
        """
        results = []
        
        for i, chunk in enumerate(chunks):
            result = self.extract(chunk_text=chunk, chunk_index=i)
            results.append(result["metadata"])
        
        return results


# Create global extractor instance
metadata_extractor = MetadataExtractor()

if __name__ == "__main__":
    
    # Sample Chunks with text, code blocks, formula, and tables
    sample_chunks = [
        "This is a sample text chunk discussing payroll processing in PeopleNaveeX version 17.8.6.47.",
        "```python\ndef calculate_payroll(employees):\n    for emp in employees:\n        emp.paycheck = emp.salary - emp.deductions\n```",
        "The formula for calculating employee contributions is: Contributions = Salary * Contribution Rate.",
        "| Employee ID | Name       | Salary  |\n|-------------|------------|---------|\n| 101         | John Doe   | 50000   |\n| 102         | Jane Smith | 60000   |"
    ]
    
    # Extract metadata for sample chunks
    extracted_metadata = metadata_extractor.extract_batch(chunks=sample_chunks)
    for i, metadata in enumerate(extracted_metadata):
        print(f"Chunk {i} Metadata: {json.dumps(metadata, indent=2)}")
