"""
PDF parser using PyMuPDF (fitz)
"""
from langchain_pymupdf4llm import PyMuPDF4LLMLoader
from langchain_community.document_loaders.parsers import LLMImageBlobParser
from langchain_openai import ChatOpenAI
from typing import Dict, Any
from .base import BaseParser
import logging
from app.config import settings
import re

logger = logging.getLogger(__name__)


class PDFParser(BaseParser):
    """Parse PDF documents using PyMuPDF"""
    
    def supports(self, file_extension: str) -> bool:
        return file_extension.lower() == ".pdf"
    
    def clean_output(self, text: str) -> str:
        
        # Normalize multiple newlines
        text = re.sub(r'\n{3,}', '\n\n', text)

        # Remove excessive spaces within lines
        text = re.sub(r'[ \t]+', ' ', text)

        # Strip leading/trailing whitespace
        text = text.strip()
        
        return text
        
    
    def parse(self, file_path: str) -> Dict[str, Any]:
        """
        Extract text from PDF using PyMuPDF
        
        Args:
            file_path: Path to PDF file
            
        Returns:
            Dictionary with extracted text and metadata
        """
        try:
            loader = PyMuPDF4LLMLoader(
                file_path=file_path,
                
                mode="page",
                extract_images=True,
                table_strategy="lines",
                images_parser=LLMImageBlobParser(
                    model=ChatOpenAI(model="gpt-4o-mini", max_tokens=1024, api_key=settings.OPENAI_API_KEY)
                )
            )
            
            docs = loader.load()
            
            # Extract text from all pages
            text_parts = []
            page_metadata = {}
            
            for page_num, page in enumerate(docs, start=1):
                # Extract text (no OCR, just embedded text)
                page_text = page.page_content
                
                if page_text.strip():
                    text_parts.append(page_text)
                    page_metadata["page_num"] =  page_num
                    page_metadata["char_count"] = len(page_text)
                    
                    for key, value in page.metadata.items():
                        if value is not None or value != "":
                            page_metadata[key] = value
            
            full_text = self.clean_output("\n\n".join(text_parts))
            
            logger.info(
                f"PDF parsed {file_path}: {len(docs)} pages, "
                f"{len(full_text)} chars extracted"
            )
            
            return {
                "text": full_text,
                "metadata": {
                    "page_count": len(docs),
                    "pages_with_text": len(page_metadata),
                    "total_chars": len(full_text),
                    "page_details": page_metadata
                },
                "success": True,
                "error": None
            }
            
        except Exception as e:
            logger.error(f"Error parsing PDF {file_path}: {e}")
            return {
                "text": "",
                "metadata": {},
                "success": False,
                "error": str(e)
            }

if __name__ == "__main__":
    from pathlib import Path
    parser = PDFParser()
    test_file = Path(__file__).parent / "sample_documents" / "[OpenAI] Practical Guide to Building Agents.pdf"  # Replace with actual test file path
    result = parser.parse(test_file)
    
    if result["success"]:
        print(f"Extracted Text Length: {len(result['text'])}")
        print(f"Metadata: {result['metadata']}")
        
        with open("pdf_parsed_output_claude.md", "w", encoding="utf-8") as f:
            f.write("# Parsed PDF Document Content\n\n")
            f.write(result["text"])
            f.write("\n\n---\n\n")
            f.write("Metadata:\n")
            f.write(str(result["metadata"]))
            

