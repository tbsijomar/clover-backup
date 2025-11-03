"""
Markdown document parser
"""
from typing import Dict, Any
from pathlib import Path
import logging

from .base import BaseParser

logger = logging.getLogger(__name__)


class MarkdownParser(BaseParser):
    """
    Parser for Markdown (.md) files
    
    Reads markdown content as-is for direct processing by chunking service.
    The RecursiveCharacterTextSplitter is configured to handle markdown natively
    with proper separators and structure preservation.
    """
    
    def __init__(self):
        self.supported_extensions = {".md", ".markdown"}
    
    def supports(self, file_extension: str) -> bool:
        return file_extension.lower() in self.supported_extensions
    
    def parse(self, file_path: str) -> Dict[str, Any]:
        """
        Read markdown file content directly without any processing.
        The chunking service will handle markdown structure preservation.
        
        Args:
            file_path: Path to markdown file
            
        Returns:
            Dictionary with raw markdown text and minimal metadata
        """
        try:
            # Read markdown file as-is - no processing needed
            with open(file_path, 'r', encoding='utf-8') as f:
                text = f.read()
            
            # Minimal metadata - let chunking service handle structure
            metadata = {
                "char_count": len(text),
                "format": "markdown"
            }
            
            logger.info(
                f"Loaded markdown {Path(file_path).name}: {len(text)} chars "
                "(will be chunked by RecursiveCharacterTextSplitter with markdown-aware separators)"
            )
            
            return {
                "text": text,
                "metadata": metadata,
                "success": True,
                "error": None
            }
            
        except Exception as e:
            logger.error(f"Error reading markdown {file_path}: {e}")
            return {
                "text": "",
                "metadata": {},
                "success": False,
                "error": str(e)
            }
