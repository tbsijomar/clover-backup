"""
DOCX parser using python-docx
"""
from docx import Document
from typing import Dict, Any
from .base import BaseParser
import logging

logger = logging.getLogger(__name__)


class DOCXParser(BaseParser):
    """Parse DOCX documents using python-docx"""
    
    def supports(self, file_extension: str) -> bool:
        return file_extension.lower() == ".docx"
    
    def parse(self, file_path: str) -> Dict[str, Any]:
        """
        Extract text from DOCX
        
        Args:
            file_path: Path to DOCX file
            
        Returns:
            Dictionary with extracted text and metadata
        """
        try:
            doc = Document(file_path)
            
            # Extract text from paragraphs
            paragraphs = []
            for para in doc.paragraphs:
                if para.text.strip():
                    paragraphs.append(para.text)
            
            # Extract text from tables
            table_texts = []
            for table in doc.tables:
                for row in table.rows:
                    row_text = " | ".join(cell.text for cell in row.cells)
                    if row_text.strip():
                        table_texts.append(row_text)
            
            # Combine all text
            full_text = "\n\n".join(paragraphs)
            if table_texts:
                full_text += "\n\n--- Tables ---\n\n" + "\n".join(table_texts)
            
            return {
                "text": full_text,
                "metadata": {
                    "paragraph_count": len(paragraphs),
                    "table_count": len(doc.tables),
                    "total_chars": len(full_text)
                },
                "success": True,
                "error": None
            }
            
        except Exception as e:
            logger.error(f"Error parsing DOCX {file_path}: {e}")
            return {
                "text": "",
                "metadata": {},
                "success": False,
                "error": str(e)
            }
