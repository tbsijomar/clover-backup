"""
Parser factory for document parsing
"""
from typing import Dict, Any, Optional
from pathlib import Path
from .base import BaseParser
from .docling_parser import DoclingParser, DOCLING_AVAILABLE
from .pdf_parser import PDFParser
from .docx_parser import DOCXParser
from .pptx_parser import PPTXParser
from .md_parser import MarkdownParser
import logging
from pypdf import PdfReader
from docx import Document
from pptx import Presentation

logger = logging.getLogger(__name__)


def get_page_count(file_path: str) -> int:
    """
    Get page/slide count for a document
    
    Args:
        file_path: Path to the document
        
    Returns:
        Number of pages/slides, or 0 if unable to determine
    """
    try:
        extension = Path(file_path).suffix.lower()
        
        if extension == ".pdf":
            reader = PdfReader(file_path)
            return len(reader.pages)
        
        elif extension == ".docx":
            # Estimate page count based on word count (approx. 250 words/page)
            doc = Document(file_path)
            word_count = sum(len(p.text.split()) for p in doc.paragraphs)
            return max(1, (word_count + 249) // 250)
            
        elif extension == ".pptx":
            prs = Presentation(file_path)
            return len(prs.slides)
            
    except Exception as e:
        logger.warning(f"Could not determine page count for {file_path}: {e}")
    
    return 0


class ParserFactory:
    """
    Factory for creating appropriate document parsers
    
    Prioritizes Docling for supported formats, with legacy parsers as fallback.
    Routes large documents to legacy parsers to avoid excessive memory usage with Docling.
    """
    
    def __init__(self, use_docling: bool = True):
        """
        Initialize parser factory
        
        Args:
            use_docling: Whether to use Docling as primary parser (default: True)
        """
        self.use_docling = use_docling and DOCLING_AVAILABLE
        
        # Legacy parsers (fallback)
        self.legacy_parsers = [
            MarkdownParser(),
            PDFParser(),
            DOCXParser(),
            PPTXParser(),
        ]
        
        if self.use_docling:
            logger.info("Using Docling as primary document parser")
        else:
            logger.info("Using legacy parsers (Docling not available or disabled)")
    
    def get_parser(self, file_path: str) -> Optional[BaseParser]:
        """
        Get appropriate parser for file, considering document size.
        
        Args:
            file_path: Path to file
            
        Returns:
            Parser instance or None if unsupported
        """
        file_extension = Path(file_path).suffix.lower()
        page_count = get_page_count(file_path)

        if page_count:
            logger.debug(f"Detected {page_count} pages for {file_path}")
        else:
            logger.debug(f"Unable to determine page count for {file_path}")

        if page_count > 10:
            logger.info(
                f"Document has {page_count} pages. "
                "Routing to legacy parser to conserve resources."
            )
            legacy_parser = self._get_legacy_parser(file_extension)
            if legacy_parser:
                return legacy_parser
            logger.warning(f"No legacy parser found for extension: {file_extension}")
            return None
        
        # Check if Docling should be used
        if self.use_docling and DoclingParser:
            # Create instance to check support
            docling_instance = DoclingParser()
            if docling_instance.supports(file_extension):
                logger.info(f"Using Docling parser for {file_extension}")
                return docling_instance
        
        # Fall back to legacy parsers
        legacy_parser = self._get_legacy_parser(file_extension)
        if legacy_parser:
            logger.info(f"Using legacy parser for {file_extension}")
            return legacy_parser
        
        logger.warning(f"No parser found for extension: {file_extension}")
        return None

    def _get_legacy_parser(self, file_extension: str) -> Optional[BaseParser]:
        """
        Return the first legacy parser that supports the given extension.
        """
        for parser in self.legacy_parsers:
            if parser.supports(file_extension):
                return parser
        return None
    
    def parse_document(
        self, 
        file_path: str,
        prefer_chunked: bool = False
    ) -> Dict[str, Any]:
        """
        Parse document using appropriate parser
        
        Args:
            file_path: Path to document
            prefer_chunked: If True and using Docling, return pre-chunked content
            
        Returns:
            Parsed document dict
        """
        parser = self.get_parser(file_path)
        
        if parser is None:
            return {
                "text": "",
                "metadata": {},
                "success": False,
                "error": f"Unsupported file type: {Path(file_path).suffix}"
            }
        
        # Use Docling's chunking if requested and available
        if prefer_chunked and hasattr(parser, 'parse_with_chunks'):
            logger.info("Using Docling's built-in chunking")
            return parser.parse_with_chunks(file_path)
        
        # Standard parsing
        return parser.parse(file_path)


# Create global parser factory instance
parser_factory = ParserFactory(use_docling=True)
