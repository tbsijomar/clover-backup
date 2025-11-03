"""
Text chunking service using LangChain RecursiveCharacterTextSplitter
"""
from typing import List, Optional
import logging
import tiktoken
from langchain_text_splitters import RecursiveCharacterTextSplitter, Language
from ..config import settings

logger = logging.getLogger(__name__)


class ChunkingService:
    """Chunk documents using RecursiveCharacterTextSplitter with code-aware splitting"""
    
    def __init__(self):
        try:
            # Initialize tokenizer for token counting
            self.tokenizer = tiktoken.encoding_for_model("gpt-4")
            
            # Create default splitter with token-based length function
            self.splitter = RecursiveCharacterTextSplitter(
                chunk_size=settings.CHUNK_SIZE,
                chunk_overlap=settings.CHUNK_OVERLAP,
                separators=settings.CHUNK_SEPARATORS,
                length_function=self._count_tokens,
                keep_separator=True
            )
            
            # Cache for language-specific splitters
            self._language_splitters = {}
            
        except Exception as e:
            logger.error(f"Error initializing ChunkingService: {e}")
            raise RuntimeError("Failed to initialize ChunkingService") from e
        
    
    def _count_tokens(self, text: str) -> int:
        """Count tokens in text"""
        
        token_count = len(self.tokenizer.encode(text))
        
        logger.debug(f"Token count: {token_count} for text of length {len(text)}")
        
        return token_count
    
    def _get_language_splitter(self, language: Language) -> RecursiveCharacterTextSplitter:
        """
        Get or create a language-specific splitter
        
        Args:
            language: Programming language for code-aware splitting
            
        Returns:
            RecursiveCharacterTextSplitter configured for the language
        """
        if language not in self._language_splitters:
            self._language_splitters[language] = RecursiveCharacterTextSplitter.from_language(
                language=language,
                chunk_size=settings.CHUNK_SIZE,
                chunk_overlap=settings.CHUNK_OVERLAP,
                length_function=self._count_tokens,
                keep_separator=True
            )
            logger.info(f"Created language-specific splitter for {language.value}")
        
        return self._language_splitters[language]
    
    def detect_code_language(self, text: str) -> Optional[Language]:
        """
        Detect programming language from code blocks or file context
        
        Args:
            text: Text that may contain code
            
        Returns:
            Language enum if detected, None otherwise
        """
        # Check for common code block markers
        language_markers = {
            '```python': Language.PYTHON,
            '```js': Language.JS,
            '```javascript': Language.JS,
            '```ts': Language.TS,
            '```typescript': Language.TS,
            '```java': Language.JAVA,
            '```csharp': Language.CSHARP,
            '```c#': Language.CSHARP,
            '```cpp': Language.CPP,
            '```c++': Language.CPP,
            '```go': Language.GO,
            '```rust': Language.RUST,
            '```php': Language.PHP,
            '```ruby': Language.RUBY,
            '```sql': Language.SOL,
            '```html': Language.HTML,
            '```css': Language.HTML,
            '```powershell': Language.POWERSHELL,
            '```ps1': Language.POWERSHELL,
        }
        
        text_lower = text.lower()
        for marker, lang in language_markers.items():
            if marker in text_lower:
                logger.info(f"Detected code language: {lang.value}")
                return lang
        
        return None
    
    def chunk_text(self, text: str, language: Optional[Language] = None) -> List[str]:
        """
        Chunk text into smaller pieces with optional code-aware splitting
        
        Args:
            text: Full text to chunk
            language: Optional programming language for code-aware chunking
            
        Returns:
            List of text chunks
        """
        try:
            # Auto-detect language if not provided
            if language is None:
                language = self.detect_code_language(text)
            
            # Use language-specific splitter if language detected
            if language is not None:
                splitter = self._get_language_splitter(language)
                logger.info(f"Using code-aware chunking for {language.value}")
            else:
                splitter = self.splitter
            
            chunks = splitter.split_text(text)
            
            logger.info(
                f"Chunked text into {len(chunks)} chunks. "
                f"Original tokens: {self._count_tokens(text)}"
                f"{f' (Language: {language.value})' if language else ''}"
            )
            
            return chunks
            
        except Exception as e:
            logger.error(f"Error chunking text: {e}")
            raise
    
    def chunk_with_metadata(
        self, 
        text: str, 
        base_metadata: dict = None,
        language: Optional[Language] = None
    ) -> List[dict]:
        """
        Chunk text and attach base metadata to each chunk
        
        Args:
            text: Full text to chunk
            base_metadata: Base metadata to attach to all chunks
            language: Optional programming language for code-aware chunking
            
        Returns:
            List of dictionaries with 'text' and 'metadata'
        """
        chunks = self.chunk_text(text, language=language)
        
        result = []
        for i, chunk in enumerate(chunks):
            chunk_data = {
                "text": chunk,
                "metadata": {
                    **(base_metadata or {}),
                    "chunk_index": i,
                    "token_count": self._count_tokens(chunk),
                    "has_code": language is not None,
                    "code_language": language.value if language else None
                }
            }
            result.append(chunk_data)
        
        return result


# Create global chunking service instance
chunking_service = ChunkingService()
