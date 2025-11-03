"""
Docling-based universal document parser
"""
from typing import Dict, Any, List
from pathlib import Path
import logging
import tiktoken
import gc

try:
    from langchain_docling import DoclingLoader
    from langchain_docling.loader import ExportType
    from docling.chunking import HybridChunker
    from docling_core.transforms.chunker.tokenizer.openai import OpenAITokenizer
    DOCLING_AVAILABLE = True
except ImportError:
    DOCLING_AVAILABLE = False
    logger = logging.getLogger(__name__)
    logger.warning("Docling not available. Install with: pip install langchain-docling docling")

from .base import BaseParser

logger = logging.getLogger(__name__)


class DoclingParser(BaseParser):
    """
    Universal document parser using Docling
    
    Supports: PDF, DOCX, PPTX, HTML and more
    Advanced features: Layout analysis, table recognition, rich metadata
    """
    
    def __init__(self):
        if not DOCLING_AVAILABLE:
            raise RuntimeError(
                "Docling is not installed. Install with: pip install langchain-docling docling"
            )
        self.supported_extensions = {".pdf", ".docx", ".pptx", ".html", ".htm"}
        
        # Use tiktoken for the tokenizer in chunking
        self.tokenizer = OpenAITokenizer(
            tokenizer=tiktoken.get_encoding("cl100k_base"),
            max_tokens=1024
        )
    
    def supports(self, file_extension: str) -> bool:
        return file_extension.lower() in self.supported_extensions
    
    def parse(self, file_path: str) -> Dict[str, Any]:
        """
        Extract text and rich metadata from document using Docling
        
        Args:
            file_path: Path to document file
            
        Returns:
            Dictionary with extracted text and metadata
        """
        try:
            # Initialize Docling loader
            loader = DoclingLoader(
                file_path=file_path,
                export_type=ExportType.MARKDOWN,  # Export as markdown for better structure
                chunker=HybridChunker(tokenizer=self.tokenizer),
                
            )
            
            # Load document
            documents = loader.load()
            
            if not documents:
                logger.warning(f"No documents extracted by Docling from {file_path}")
                return {
                    "text": "",
                    "metadata": {},
                    "success": False,
                    "error": "No content extracted from document"
                }
            
            # Combine all document pages/sections
            full_text = "\n\n".join([doc.page_content for doc in documents])
            
            print(f"\n\nFull text: \n\n{full_text}\n\n")
            
            # Extract rich metadata from first document
            first_doc_metadata = documents[0].metadata if documents else {}
            
            # Build metadata structure
            metadata = {
                "page_count": len(documents),
                "total_chars": len(full_text),
                "docling_metadata": first_doc_metadata,
                "has_tables": self._check_for_tables(first_doc_metadata),
                "has_figures": self._check_for_figures(first_doc_metadata),
                "headings": self._extract_headings(first_doc_metadata)
            }
            
            logger.info(
                f"Docling parsed {Path(file_path).name}: "
                f"{len(documents)} sections, {len(full_text)} chars"
            )
            
            return {
                "text": full_text,
                "metadata": metadata,
                "documents": documents,  # Keep original documents for advanced use
                "success": True,
                "error": None
            }
            
        except Exception as e:
            logger.error(f"Error parsing with Docling {file_path}: {e}")
            return {
                "text": "",
                "metadata": {},
                "success": False,
                "error": str(e)
            }
        finally:
            # Clean up to free memory
            gc.collect()
    
    def parse_with_chunks(
        self, 
        file_path: str,
        tokenizer_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    ) -> Dict[str, Any]:
        """
        Parse document and return pre-chunked content using Docling's chunker
        
        Args:
            file_path: Path to document
            tokenizer_model: Model ID for the tokenizer
            
        Returns:
            Dictionary with chunks and metadata
        """
        try:
            # Initialize Docling loader with chunker
            loader = DoclingLoader(
                file_path=file_path,
                export_type=ExportType.MARKDOWN,  # Use chunking mode
                chunker=HybridChunker(tokenizer=tokenizer_model),
                allow_external_plugins=True
            )
            
            # Load chunked documents
            chunks = loader.load()
            
            # Extract text from each chunk
            chunk_texts = [chunk.page_content for chunk in chunks]
            chunk_metadatas = [chunk.metadata for chunk in chunks]
            
            logger.info(
                f"Docling chunked {Path(file_path).name}: {len(chunks)} chunks"
            )
            
            return {
                "text": "",  # Not needed in chunk mode
                "chunks": chunk_texts,
                "chunk_metadatas": chunk_metadatas,
                "metadata": {
                    "chunk_count": len(chunks),
                    "chunking_method": "docling_hybrid"
                },
                "success": True,
                "error": None
            }
            
        except Exception as e:
            logger.error(f"Error chunking with Docling {file_path}: {e}")
            return {
                "text": "",
                "chunks": [],
                "chunk_metadatas": [],
                "metadata": {},
                "success": False,
                "error": str(e)
            }
    
    def _check_for_tables(self, metadata: dict) -> bool:
        """Check if document contains tables"""
        # Check Docling metadata for table information
        if "dl_meta" in metadata:
            dl_meta = metadata["dl_meta"]
            if isinstance(dl_meta, dict) and "doc_items" in dl_meta:
                for item in dl_meta["doc_items"]:
                    if item.get("label") == "table":
                        return True
        return False
    
    def _check_for_figures(self, metadata: dict) -> bool:
        """Check if document contains figures"""
        if "dl_meta" in metadata:
            dl_meta = metadata["dl_meta"]
            if isinstance(dl_meta, dict) and "doc_items" in dl_meta:
                for item in dl_meta["doc_items"]:
                    if item.get("label") in ["figure", "picture"]:
                        return True
        return False
    
    def _extract_headings(self, metadata: dict) -> List[str]:
        """Extract document headings/sections"""
        headings = []
        if "dl_meta" in metadata:
            dl_meta = metadata["dl_meta"]
            if isinstance(dl_meta, dict) and "headings" in dl_meta:
                headings = dl_meta["headings"]
        return headings


# Check if Docling is available and create instance
if DOCLING_AVAILABLE:
    docling_parser = DoclingParser()
else:
    docling_parser = None


if __name__ == "__main__":
    # Simple test of DoclingParser
    if DOCLING_AVAILABLE:
        test_file = Path(__file__).parent / "sample_documents" / "[Claude] Prompt Engineering (2025).pdf"  # Replace with actual test file path
        parser = DoclingParser()
        result = parser.parse(test_file)
        if result["success"]:
            logger.info(f"Parsed text length: {len(result['text'])}")
            
            # Write content to a file for inspection
            with open("docling_parsed_output_claude.md", "w", encoding="utf-8") as f:
                f.write("# Parsed Document Content\n\n")
                f.write(result["text"])
                f.write("\n\n---\n\n")
                f.write("Metadata:\n")
                f.write(str(result["metadata"]))
        else:
            logger.error(f"Parsing failed: {result['error']}")
    else:
        logger.error("Docling is not available for testing.")