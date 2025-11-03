"""
PPTX parser using python-pptx
"""
from pptx import Presentation
from typing import Dict, Any
from .base import BaseParser
import logging

logger = logging.getLogger(__name__)


class PPTXParser(BaseParser):
    """Parse PPTX documents using python-pptx"""
    
    def supports(self, file_extension: str) -> bool:
        return file_extension.lower() == ".pptx"
    
    def parse(self, file_path: str) -> Dict[str, Any]:
        """
        Extract text from PPTX
        
        Args:
            file_path: Path to PPTX file
            
        Returns:
            Dictionary with extracted text and metadata
        """
        try:
            prs = Presentation(file_path)
            
            slide_texts = []
            
            for slide_num, slide in enumerate(prs.slides, start=1):
                slide_content = []
                
                # Extract text from all shapes
                for shape in slide.shapes:
                    if hasattr(shape, "text") and shape.text.strip():
                        slide_content.append(shape.text)
                    
                    # Extract text from tables
                    if hasattr(shape, "table"):
                        table = shape.table
                        for row in table.rows:
                            row_text = " | ".join(cell.text for cell in row.cells)
                            if row_text.strip():
                                slide_content.append(row_text)
                
                if slide_content:
                    slide_text = f"--- Slide {slide_num} ---\n" + "\n".join(slide_content)
                    slide_texts.append(slide_text)
            
            full_text = "\n\n".join(slide_texts)
            
            return {
                "text": full_text,
                "metadata": {
                    "slide_count": len(prs.slides),
                    "slides_with_text": len(slide_texts),
                    "total_chars": len(full_text)
                },
                "success": True,
                "error": None
            }
            
        except Exception as e:
            logger.error(f"Error parsing PPTX {file_path}: {e}")
            return {
                "text": "",
                "metadata": {},
                "success": False,
                "error": str(e)
            }
