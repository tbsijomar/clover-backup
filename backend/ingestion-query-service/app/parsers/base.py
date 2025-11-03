"""
Base parser interface
"""
from abc import ABC, abstractmethod
from typing import Dict, Any


class BaseParser(ABC):
    """Base class for document parsers"""
    
    @abstractmethod
    def parse(self, file_path: str) -> Dict[str, Any]:
        """
        Parse document and extract text content
        
        Args:
            file_path: Path to the document file
            
        Returns:
            Dictionary with:
                - text: Extracted text content
                - metadata: Basic metadata (page count, etc.)
                - success: Boolean indicating success
                - error: Error message if any
        """
        pass
    
    @abstractmethod
    def supports(self, file_extension: str) -> bool:
        """Check if parser supports the file extension"""
        pass
