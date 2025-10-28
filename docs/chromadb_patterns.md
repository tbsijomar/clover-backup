# ChromaDB Patterns for Project Clover

## Core Architecture

ChromaDB is deployed as a client-server API service for Project Clover. All interactions happen via HTTP client connections to the ChromaDB server endpoint.

### Client Setup

```python
import chromadb
from chromadb.config import Settings

# Connect to ChromaDB server (not persistent client)
client = chromadb.HttpClient(
    host="your-chromadb-server.internal",
    port=8000,
    ssl=False,  # Set to True if using HTTPS
    headers={
        "X-API-Key": "your-api-key"  # If authentication enabled
    }
)

# Verify connection
heartbeat = client.heartbeat()  # Returns timestamp if healthy
print(f"ChromaDB connected: {heartbeat}ms")
```

### Configuration Best Practices

```python
# Client with timeout and retry configuration
from chromadb.config import Settings

settings = Settings(
    chroma_api_impl="chromadb.api.fastapi.FastAPI",
    chroma_server_host="chromadb-server.internal",
    chroma_server_http_port=8000,
    chroma_client_auth_provider="chromadb.auth.token.TokenAuthClientProvider",
    chroma_client_auth_credentials="your-token",
    anonymized_telemetry=False  # Disable telemetry for internal use
)

client = chromadb.Client(settings)
```

## Collection Management

### Collection Naming Convention

For Project Clover, use descriptive collection names with versioning:

```python
# Collection naming pattern: {domain}_{purpose}_v{version}
COLLECTION_NAMES = {
    "docs_main": "direc_docs_main_v1",
    "docs_peoplenavex": "direc_docs_pnx_v1",
    "docs_sap": "direc_docs_sap_v1",
    "code_snippets": "direc_code_snippets_v1"  # Future use
}
```

### Creating Collections

```python
from chromadb.utils import embedding_functions

def create_or_get_collection(
    client: chromadb.Client,
    name: str,
    embedding_function: str = "openai",
    metadata: dict | None = None
) -> chromadb.Collection:
    """Create or get existing collection with proper configuration
    
    Args:
        client: ChromaDB client instance
        name: Collection name
        embedding_function: "openai", "sentence-transformers", or "default"
        metadata: Collection-level metadata
    
    Returns:
        Collection instance
    """
    # Choose embedding function
    if embedding_function == "openai":
        embed_fn = embedding_functions.OpenAIEmbeddingFunction(
            api_key="your-openai-key",
            model_name="text-embedding-3-small"
        )
    elif embedding_function == "sentence-transformers":
        embed_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name="all-MiniLM-L6-v2"
        )
    else:
        embed_fn = embedding_functions.DefaultEmbeddingFunction()
    
    # Default metadata for Project Clover
    default_metadata = {
        "domain": "direc_internal",
        "created_by": "ingestion_service",
        "hnsw:space": "cosine",  # Distance metric
        "hnsw:construction_ef": 100,  # HNSW index quality
        "hnsw:M": 16  # HNSW index parameter
    }
    
    if metadata:
        default_metadata.update(metadata)
    
    # Get or create collection
    collection = client.get_or_create_collection(
        name=name,
        embedding_function=embed_fn,
        metadata=default_metadata
    )
    
    return collection
```

### Listing and Managing Collections

```python
# List all collections
collections = client.list_collections()
for col in collections:
    print(f"Collection: {col.name}")
    print(f"  Count: {col.count()}")
    print(f"  Metadata: {col.metadata}")

# Delete collection (use with caution!)
def delete_collection_safe(client: chromadb.Client, name: str) -> bool:
    """Safely delete collection with confirmation"""
    try:
        collection = client.get_collection(name)
        count = collection.count()
        
        # Require explicit confirmation for production
        print(f"WARNING: About to delete collection '{name}' with {count} documents")
        # In production, implement proper confirmation mechanism
        
        client.delete_collection(name)
        return True
    except Exception as e:
        print(f"Error deleting collection: {e}")
        return False
```

## Data Operations

### Document Metadata Schema

Standard metadata structure for Project Clover documents:

```python
from typing import TypedDict

class DocumentMetadata(TypedDict):
    """Standard metadata schema for Project Clover"""
    source_filename: str  # Original file name
    source_uri: str  # Storage location (S3, local path)
    system: str  # PeopleNaveeX, SAP, Custom, etc.
    module: str  # Payroll, GL, AR, AP, etc.
    version: str  # Software version (e.g., 17.8.6.47)
    page: int | None  # Page number for PDFs
    section: str | None  # Section title if available
    chunk_index: int  # Sequential chunk number
    ingest_job_id: str  # UUID of ingestion job
    ingested_at: str  # ISO timestamp
    user_role: str | None  # "fc" or "developer" for access control
    tags: list[str]  # Additional searchable tags

# Example usage
metadata = DocumentMetadata(
    source_filename="Payroll_Config_v17.8.pdf",
    source_uri="s3://docs/payroll_config_v17.8.pdf",
    system="PeopleNaveeX",
    module="Payroll",
    version="17.8.6.47",
    page=42,
    section="Account Mapping Configuration",
    chunk_index=78,
    ingest_job_id="550e8400-e29b-41d4-a716-446655440000",
    ingested_at="2025-10-21T14:32:00Z",
    user_role="fc",
    tags=["configuration", "gl-mapping", "setup"]
)
```

### Adding Documents (Batch Operations)

```python
from typing import List
import uuid

def add_documents_batch(
    collection: chromadb.Collection,
    texts: List[str],
    metadatas: List[dict],
    batch_size: int = 100
) -> dict:
    """Add documents in batches for efficiency
    
    Args:
        collection: ChromaDB collection
        texts: List of document texts
        metadatas: List of metadata dicts (same length as texts)
        batch_size: Number of docs per batch
    
    Returns:
        Dict with success/failure counts
    """
    total = len(texts)
    success_count = 0
    failure_count = 0
    
    for i in range(0, total, batch_size):
        batch_texts = texts[i:i + batch_size]
        batch_metadatas = metadatas[i:i + batch_size]
        
        # Generate unique IDs
        batch_ids = [str(uuid.uuid4()) for _ in batch_texts]
        
        try:
            collection.add(
                ids=batch_ids,
                documents=batch_texts,
                metadatas=batch_metadatas
            )
            success_count += len(batch_texts)
            print(f"Added batch {i//batch_size + 1}: {len(batch_texts)} documents")
        except Exception as e:
            print(f"Error in batch {i//batch_size + 1}: {e}")
            failure_count += len(batch_texts)
    
    return {
        "total": total,
        "success": success_count,
        "failure": failure_count
    }
```

### Adding Documents with Pre-Computed Embeddings

```python
def add_documents_with_embeddings(
    collection: chromadb.Collection,
    texts: List[str],
    embeddings: List[List[float]],
    metadatas: List[dict]
) -> None:
    """Add documents with pre-computed embeddings
    
    Useful when using external embedding service or custom models
    
    Args:
        collection: ChromaDB collection
        texts: List of document texts
        embeddings: List of embedding vectors (same length as texts)
        metadatas: List of metadata dicts
    """
    ids = [str(uuid.uuid4()) for _ in texts]
    
    collection.add(
        ids=ids,
        documents=texts,
        embeddings=embeddings,
        metadatas=metadatas
    )
```

### Updating Documents

```python
def update_document_metadata(
    collection: chromadb.Collection,
    document_id: str,
    new_metadata: dict
) -> bool:
    """Update document metadata without re-embedding
    
    Args:
        collection: ChromaDB collection
        document_id: Document ID to update
        new_metadata: New metadata dict
    
    Returns:
        True if successful
    """
    try:
        collection.update(
            ids=[document_id],
            metadatas=[new_metadata]
        )
        return True
    except Exception as e:
        print(f"Error updating document {document_id}: {e}")
        return False

def update_document_text(
    collection: chromadb.Collection,
    document_id: str,
    new_text: str,
    new_metadata: dict | None = None
) -> bool:
    """Update document text and optionally metadata
    
    This will trigger re-embedding
    
    Args:
        collection: ChromaDB collection
        document_id: Document ID to update
        new_text: New document text
        new_metadata: Optional new metadata
    
    Returns:
        True if successful
    """
    try:
        update_args = {
            "ids": [document_id],
            "documents": [new_text]
        }
        if new_metadata:
            update_args["metadatas"] = [new_metadata]
        
        collection.update(**update_args)
        return True
    except Exception as e:
        print(f"Error updating document {document_id}: {e}")
        return False
```

### Deleting Documents

```python
def delete_documents_by_ids(
    collection: chromadb.Collection,
    document_ids: List[str]
) -> dict:
    """Delete documents by IDs
    
    Args:
        collection: ChromaDB collection
        document_ids: List of document IDs to delete
    
    Returns:
        Dict with success/failure info
    """
    try:
        collection.delete(ids=document_ids)
        return {
            "success": True,
            "deleted_count": len(document_ids)
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }

def delete_documents_by_filter(
    collection: chromadb.Collection,
    where_filter: dict
) -> dict:
    """Delete documents matching metadata filter
    
    Args:
        collection: ChromaDB collection
        where_filter: Metadata filter
    
    Returns:
        Dict with success/failure info
    """
    try:
        # First, get documents matching filter to count them
        results = collection.get(where=where_filter)
        count = len(results["ids"])
        
        # Delete by filter
        collection.delete(where=where_filter)
        
        return {
            "success": True,
            "deleted_count": count
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }

# Example: Delete all documents from a specific ingestion job
def rollback_ingestion_job(
    collection: chromadb.Collection,
    job_id: str
) -> dict:
    """Rollback all documents from an ingestion job"""
    return delete_documents_by_filter(
        collection,
        where_filter={"ingest_job_id": job_id}
    )
```

## Querying Patterns

### Basic Query

```python
def query_documents(
    collection: chromadb.Collection,
    query_text: str,
    n_results: int = 5,
    where_filter: dict | None = None
) -> dict:
    """Basic document query
    
    Args:
        collection: ChromaDB collection
        query_text: Search query
        n_results: Number of results to return
        where_filter: Optional metadata filter
    
    Returns:
        Query results dict
    """
    results = collection.query(
        query_texts=[query_text],
        n_results=n_results,
        where=where_filter,
        include=["documents", "metadatas", "distances"]
    )
    
    return results
```

### Query with Distance Threshold

```python
def query_with_threshold(
    collection: chromadb.Collection,
    query_text: str,
    n_results: int = 10,
    distance_threshold: float = 0.5,
    where_filter: dict | None = None
) -> List[dict]:
    """Query with distance/similarity threshold
    
    Args:
        collection: ChromaDB collection
        query_text: Search query
        n_results: Max results to retrieve
        distance_threshold: Maximum distance (lower = more similar)
        where_filter: Optional metadata filter
    
    Returns:
        List of filtered results
    """
    results = collection.query(
        query_texts=[query_text],
        n_results=n_results,
        where=where_filter,
        include=["documents", "metadatas", "distances"]
    )
    
    # Filter by distance threshold
    filtered_results = []
    for i, distance in enumerate(results["distances"][0]):
        if distance <= distance_threshold:
            filtered_results.append({
                "id": results["ids"][0][i],
                "document": results["documents"][0][i],
                "metadata": results["metadatas"][0][i],
                "distance": distance,
                "score": 1 - distance  # Convert distance to similarity score
            })
    
    return filtered_results
```

### Query with Re-Ranking

```python
from typing import Callable

def query_with_reranking(
    collection: chromadb.Collection,
    query_text: str,
    n_results: int = 20,
    rerank_top_k: int = 5,
    reranker_fn: Callable = None
) -> List[dict]:
    """Query with two-stage retrieval: embedding search + reranking
    
    Args:
        collection: ChromaDB collection
        query_text: Search query
        n_results: Initial retrieval count
        rerank_top_k: Final result count after reranking
        reranker_fn: Optional reranker function (e.g., cross-encoder)
    
    Returns:
        Reranked results
    """
    # Stage 1: Embedding-based retrieval
    results = collection.query(
        query_texts=[query_text],
        n_results=n_results,
        include=["documents", "metadatas", "distances"]
    )
    
    candidates = [
        {
            "id": results["ids"][0][i],
            "document": results["documents"][0][i],
            "metadata": results["metadatas"][0][i],
            "distance": results["distances"][0][i]
        }
        for i in range(len(results["ids"][0]))
    ]
    
    # Stage 2: Reranking (if reranker provided)
    if reranker_fn:
        reranked = reranker_fn(query_text, candidates)
        return reranked[:rerank_top_k]
    
    # Fallback: return top-k from embedding search
    return candidates[:rerank_top_k]
```

### Get Documents by IDs

```python
def get_documents_by_ids(
    collection: chromadb.Collection,
    document_ids: List[str]
) -> dict:
    """Retrieve documents by IDs
    
    Args:
        collection: ChromaDB collection
        document_ids: List of document IDs
    
    Returns:
        Documents dict
    """
    results = collection.get(
        ids=document_ids,
        include=["documents", "metadatas"]
    )
    
    return results
```

## Metadata Filtering

### Filter Operators

ChromaDB supports rich metadata filtering with various operators:

```python
# Equality
where_filter = {"system": "PeopleNaveeX"}

# Inequality
where_filter = {"system": {"$ne": "SAP"}}

# Greater than / Less than
where_filter = {"page": {"$gt": 10}}
where_filter = {"page": {"$gte": 10, "$lte": 50}}

# In list
where_filter = {"module": {"$in": ["Payroll", "GL", "AP"]}}

# Not in list
where_filter = {"module": {"$nin": ["HR", "Recruitment"]}}
```

### Logical Operators

```python
# AND (multiple conditions)
where_filter = {
    "$and": [
        {"system": "PeopleNaveeX"},
        {"module": "Payroll"},
        {"version": {"$gte": "17.8.0"}}
    ]
}

# OR
where_filter = {
    "$or": [
        {"system": "PeopleNaveeX"},
        {"system": "SAP"}
    ]
}

# Complex nested logic
where_filter = {
    "$and": [
        {"system": "PeopleNaveeX"},
        {
            "$or": [
                {"module": "Payroll"},
                {"module": "GL"}
            ]
        },
        {"tags": {"$in": ["configuration"]}}
    ]
}
```

### Project Clover Specific Filters

```python
def query_by_system_module(
    collection: chromadb.Collection,
    query_text: str,
    system: str,
    module: str | None = None,
    user_role: str | None = None,
    n_results: int = 5
) -> List[dict]:
    """Query with system/module filtering for Project Clover
    
    Args:
        collection: ChromaDB collection
        query_text: Search query
        system: System name (PeopleNaveeX, SAP, etc.)
        module: Optional module filter
        user_role: Optional user role filter (fc/developer)
        n_results: Number of results
    
    Returns:
        Filtered query results
    """
    # Build filter
    where_conditions = [{"system": system}]
    
    if module:
        where_conditions.append({"module": module})
    
    if user_role:
        where_conditions.append({
            "$or": [
                {"user_role": user_role},
                {"user_role": {"$exists": False}}  # No role restriction
            ]
        })
    
    where_filter = {"$and": where_conditions} if len(where_conditions) > 1 else where_conditions[0]
    
    results = collection.query(
        query_texts=[query_text],
        n_results=n_results,
        where=where_filter,
        include=["documents", "metadatas", "distances"]
    )
    
    return results

def query_recent_documents(
    collection: chromadb.Collection,
    query_text: str,
    days_ago: int = 30,
    n_results: int = 5
) -> List[dict]:
    """Query documents ingested in recent days
    
    Args:
        collection: ChromaDB collection
        query_text: Search query
        days_ago: Filter documents ingested within this many days
        n_results: Number of results
    
    Returns:
        Recent documents matching query
    """
    from datetime import datetime, timedelta
    
    cutoff_date = (datetime.utcnow() - timedelta(days=days_ago)).isoformat()
    
    where_filter = {
        "ingested_at": {"$gte": cutoff_date}
    }
    
    results = collection.query(
        query_texts=[query_text],
        n_results=n_results,
        where=where_filter,
        include=["documents", "metadatas", "distances"]
    )
    
    return results
```

## Embedding Strategies

### Using OpenAI Embeddings

```python
from chromadb.utils import embedding_functions

def setup_openai_embeddings(api_key: str, model: str = "text-embedding-3-small"):
    """Configure OpenAI embedding function
    
    Recommended models:
    - text-embedding-3-small: Fast, cost-effective (1536 dimensions)
    - text-embedding-3-large: Higher quality (3072 dimensions)
    - text-embedding-ada-002: Legacy model (1536 dimensions)
    """
    return embedding_functions.OpenAIEmbeddingFunction(
        api_key=api_key,
        model_name=model
    )
```

### Using Sentence Transformers (Local)

```python
def setup_sentence_transformer_embeddings(model_name: str = "all-MiniLM-L6-v2"):
    """Configure Sentence Transformers embedding function
    
    Recommended models:
    - all-MiniLM-L6-v2: Fast, good quality (384 dimensions)
    - all-mpnet-base-v2: Higher quality (768 dimensions)
    - multi-qa-mpnet-base-dot-v1: Optimized for Q&A
    """
    return embedding_functions.SentenceTransformerEmbeddingFunction(
        model_name=model_name
    )
```

### Multimodal Embeddings (Images + Text)

```python
def setup_multimodal_embeddings(api_key: str):
    """Configure multimodal embedding function for images and text
    
    Useful for processing documents with diagrams, screenshots, etc.
    """
    # Use CLIP model via OpenAI or HuggingFace
    return embedding_functions.OpenCLIPEmbeddingFunction(
        api_key=api_key,
        model_name="ViT-B-32"
    )

def add_multimodal_documents(
    collection: chromadb.Collection,
    texts: List[str],
    image_uris: List[str],
    metadatas: List[dict]
):
    """Add documents with both text and images
    
    Args:
        collection: ChromaDB collection with multimodal embeddings
        texts: List of text descriptions
        image_uris: List of image URIs (local paths or URLs)
        metadatas: List of metadata dicts
    """
    ids = [str(uuid.uuid4()) for _ in texts]
    
    collection.add(
        ids=ids,
        documents=texts,
        uris=image_uris,  # ChromaDB will fetch and embed images
        metadatas=metadatas
    )
```

## Error Handling

### Connection Errors

```python
from chromadb.errors import ChromaError
import time

def connect_with_retry(
    host: str,
    port: int = 8000,
    max_retries: int = 3,
    retry_delay: int = 2
) -> chromadb.HttpClient:
    """Connect to ChromaDB with retry logic
    
    Args:
        host: ChromaDB server host
        port: ChromaDB server port
        max_retries: Maximum retry attempts
        retry_delay: Delay between retries (seconds)
    
    Returns:
        Connected ChromaDB client
    
    Raises:
        Exception if connection fails after retries
    """
    for attempt in range(max_retries):
        try:
            client = chromadb.HttpClient(host=host, port=port)
            client.heartbeat()  # Test connection
            return client
        except Exception as e:
            print(f"Connection attempt {attempt + 1} failed: {e}")
            if attempt < max_retries - 1:
                time.sleep(retry_delay)
            else:
                raise Exception(f"Failed to connect after {max_retries} attempts")
```

### Query Error Handling

```python
def safe_query(
    collection: chromadb.Collection,
    query_text: str,
    n_results: int = 5,
    fallback_value: list = None
) -> dict:
    """Query with error handling and fallback
    
    Args:
        collection: ChromaDB collection
        query_text: Search query
        n_results: Number of results
        fallback_value: Value to return on error
    
    Returns:
        Query results or fallback value
    """
    try:
        results = collection.query(
            query_texts=[query_text],
            n_results=n_results,
            include=["documents", "metadatas", "distances"]
        )
        return results
    except ChromaError as e:
        print(f"ChromaDB error: {e}")
        return fallback_value or {"ids": [[]], "documents": [[]], "metadatas": [[]]}
    except Exception as e:
        print(f"Unexpected error during query: {e}")
        return fallback_value or {"ids": [[]], "documents": [[]], "metadatas": [[]]}
```

### Batch Operation Error Handling

```python
def add_documents_with_error_tracking(
    collection: chromadb.Collection,
    texts: List[str],
    metadatas: List[dict],
    batch_size: int = 100
) -> dict:
    """Add documents with detailed error tracking
    
    Returns dict with success/failure details and failed items
    """
    total = len(texts)
    success_count = 0
    failed_items = []
    
    for i in range(0, total, batch_size):
        batch_texts = texts[i:i + batch_size]
        batch_metadatas = metadatas[i:i + batch_size]
        batch_ids = [str(uuid.uuid4()) for _ in batch_texts]
        
        try:
            collection.add(
                ids=batch_ids,
                documents=batch_texts,
                metadatas=batch_metadatas
            )
            success_count += len(batch_texts)
        except Exception as e:
            print(f"Batch {i//batch_size + 1} failed: {e}")
            # Track failed items for retry
            for j, text in enumerate(batch_texts):
                failed_items.append({
                    "index": i + j,
                    "text": text,
                    "metadata": batch_metadatas[j],
                    "error": str(e)
                })
    
    return {
        "total": total,
        "success": success_count,
        "failure": len(failed_items),
        "failed_items": failed_items
    }
```

## Performance Optimization

### Batch Size Tuning

```python
def optimal_batch_size(
    collection: chromadb.Collection,
    sample_texts: List[str],
    test_sizes: List[int] = [10, 50, 100, 200, 500]
) -> int:
    """Determine optimal batch size for your dataset
    
    Args:
        collection: ChromaDB collection
        sample_texts: Sample documents for testing
        test_sizes: Batch sizes to test
    
    Returns:
        Optimal batch size
    """
    import time
    
    results = {}
    
    for batch_size in test_sizes:
        start_time = time.time()
        
        for i in range(0, len(sample_texts), batch_size):
            batch = sample_texts[i:i + batch_size]
            ids = [str(uuid.uuid4()) for _ in batch]
            metadatas = [{"test": True} for _ in batch]
            
            collection.add(ids=ids, documents=batch, metadatas=metadatas)
        
        elapsed = time.time() - start_time
        results[batch_size] = elapsed
        
        # Clean up test data
        collection.delete(where={"test": True})
    
    # Return batch size with lowest time
    optimal = min(results, key=results.get)
    print(f"Optimal batch size: {optimal} ({results[optimal]:.2f}s)")
    return optimal
```

### Query Caching

```python
from functools import lru_cache
import hashlib

def create_query_hash(query_text: str, where_filter: dict | None = None) -> str:
    """Create hash for caching query results"""
    cache_key = f"{query_text}:{str(where_filter)}"
    return hashlib.md5(cache_key.encode()).hexdigest()

@lru_cache(maxsize=128)
def cached_query(
    collection_name: str,
    query_text: str,
    n_results: int = 5,
    where_filter_str: str | None = None
) -> dict:
    """Cached query (use for frequently repeated queries)
    
    Note: Convert where_filter to string for caching
    """
    # Reconstruct filter from string
    where_filter = eval(where_filter_str) if where_filter_str else None
    
    collection = client.get_collection(collection_name)
    results = collection.query(
        query_texts=[query_text],
        n_results=n_results,
        where=where_filter,
        include=["documents", "metadatas", "distances"]
    )
    
    return results
```

### Pre-Filtering vs Post-Filtering

```python
def compare_filtering_strategies(
    collection: chromadb.Collection,
    query_text: str,
    metadata_filter: dict,
    n_results: int = 10
):
    """Compare pre-filtering (where) vs post-filtering performance
    
    Pre-filtering: Filter in ChromaDB query
    Post-filtering: Retrieve more results, filter in Python
    """
    import time
    
    # Strategy 1: Pre-filtering (recommended for selective filters)
    start = time.time()
    pre_filtered = collection.query(
        query_texts=[query_text],
        n_results=n_results,
        where=metadata_filter,
        include=["documents", "metadatas", "distances"]
    )
    pre_time = time.time() - start
    
    # Strategy 2: Post-filtering (useful when filter is not very selective)
    start = time.time()
    all_results = collection.query(
        query_texts=[query_text],
        n_results=n_results * 5,  # Retrieve more to compensate
        include=["documents", "metadatas", "distances"]
    )
    # Filter in Python
    post_filtered = {
        "ids": [[]],
        "documents": [[]],
        "metadatas": [[]],
        "distances": [[]]
    }
    for i, metadata in enumerate(all_results["metadatas"][0]):
        if all(metadata.get(k) == v for k, v in metadata_filter.items()):
            post_filtered["ids"][0].append(all_results["ids"][0][i])
            post_filtered["documents"][0].append(all_results["documents"][0][i])
            post_filtered["metadatas"][0].append(metadata)
            post_filtered["distances"][0].append(all_results["distances"][0][i])
            if len(post_filtered["ids"][0]) >= n_results:
                break
    post_time = time.time() - start
    
    print(f"Pre-filtering: {pre_time:.4f}s")
    print(f"Post-filtering: {post_time:.4f}s")
    
    return pre_filtered, post_filtered
```

## Monitoring & Maintenance

### Collection Statistics

```python
def get_collection_stats(collection: chromadb.Collection) -> dict:
    """Get comprehensive collection statistics"""
    stats = {
        "name": collection.name,
        "count": collection.count(),
        "metadata": collection.metadata
    }
    
    # Sample documents to analyze
    sample = collection.peek(limit=100)
    
    # Analyze metadata fields
    metadata_keys = set()
    for meta in sample["metadatas"]:
        metadata_keys.update(meta.keys())
    
    stats["metadata_fields"] = list(metadata_keys)
    
    return stats

def print_all_collections_stats(client: chromadb.Client):
    """Print stats for all collections"""
    collections = client.list_collections()
    
    print(f"\n{'='*60}")
    print("CHROMADB COLLECTIONS OVERVIEW")
    print(f"{'='*60}\n")
    
    for col in collections:
        stats = get_collection_stats(col)
        print(f"Collection: {stats['name']}")
        print(f"  Documents: {stats['count']:,}")
        print(f"  Metadata Fields: {', '.join(stats['metadata_fields'])}")
        print(f"  Config: {stats['metadata']}\n")
```

### Health Checks

```python
def health_check(client: chromadb.Client) -> dict:
    """Perform health check on ChromaDB service
    
    Returns:
        Health status dict
    """
    try:
        # Test connection
        heartbeat = client.heartbeat()
        
        # Test collection access
        collections = client.list_collections()
        
        return {
            "status": "healthy",
            "heartbeat_ms": heartbeat,
            "collections_count": len(collections),
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat()
        }
```

## Best Practices for Project Clover

### 1. Document Chunking

```python
def chunk_document(
    text: str,
    chunk_size: int = 500,
    overlap: int = 50,
    base_metadata: dict = None
) -> tuple[List[str], List[dict]]:
    """Chunk document with overlap for Project Clover
    
    Args:
        text: Full document text
        chunk_size: Target tokens per chunk
        overlap: Overlap tokens between chunks
        base_metadata: Base metadata to include in all chunks
    
    Returns:
        Tuple of (chunk_texts, chunk_metadatas)
    """
    # Approximate tokenization (1 token ≈ 4 chars)
    char_chunk_size = chunk_size * 4
    char_overlap = overlap * 4
    
    chunks = []
    metadatas = []
    
    for i in range(0, len(text), char_chunk_size - char_overlap):
        chunk = text[i:i + char_chunk_size]
        chunks.append(chunk)
        
        # Add chunk index to metadata
        chunk_metadata = base_metadata.copy() if base_metadata else {}
        chunk_metadata["chunk_index"] = len(chunks) - 1
        chunk_metadata["chunk_start_char"] = i
        chunk_metadata["chunk_end_char"] = min(i + char_chunk_size, len(text))
        
        metadatas.append(chunk_metadata)
    
    return chunks, metadatas
```

### 2. Access Control by User Role

```python
def query_with_role_filter(
    collection: chromadb.Collection,
    query_text: str,
    user_role: str,
    n_results: int = 5
) -> dict:
    """Query with role-based access control
    
    Documents without user_role metadata are accessible to all
    """
    where_filter = {
        "$or": [
            {"user_role": user_role},
            {"user_role": {"$exists": False}}  # No role restriction
        ]
    }
    
    results = collection.query(
        query_texts=[query_text],
        n_results=n_results,
        where=where_filter,
        include=["documents", "metadatas", "distances"]
    )
    
    return results
```

### 3. Deduplication

```python
def add_documents_with_deduplication(
    collection: chromadb.Collection,
    texts: List[str],
    metadatas: List[dict],
    dedup_field: str = "source_filename"
) -> dict:
    """Add documents with deduplication check
    
    Prevents duplicate ingestion based on metadata field
    """
    # Get existing documents with same dedup field
    existing_values = set()
    for metadata in metadatas:
        value = metadata.get(dedup_field)
        if value:
            try:
                existing = collection.get(where={dedup_field: value})
                if existing["ids"]:
                    existing_values.add(value)
            except:
                pass
    
    # Filter out duplicates
    new_texts = []
    new_metadatas = []
    skipped = 0
    
    for text, metadata in zip(texts, metadatas):
        value = metadata.get(dedup_field)
        if value not in existing_values:
            new_texts.append(text)
            new_metadatas.append(metadata)
        else:
            skipped += 1
    
    # Add new documents
    if new_texts:
        ids = [str(uuid.uuid4()) for _ in new_texts]
        collection.add(ids=ids, documents=new_texts, metadatas=new_metadatas)
    
    return {
        "added": len(new_texts),
        "skipped": skipped,
        "total": len(texts)
    }
```

### 4. Response Formatting for Lark

```python
def format_results_for_lark(results: dict, include_sources: bool = True) -> str:
    """Format ChromaDB results for Lark message
    
    Args:
        results: ChromaDB query results
        include_sources: Whether to include source citations
    
    Returns:
        Formatted string for Lark message
    """
    if not results["documents"][0]:
        return "No relevant documentation found."
    
    formatted = "Based on the documentation:\n\n"
    
    for i, (doc, meta, distance) in enumerate(zip(
        results["documents"][0],
        results["metadatas"][0],
        results["distances"][0]
    )):
        # Calculate similarity score
        score = 1 - distance
        
        # Add document snippet
        snippet = doc[:200] + "..." if len(doc) > 200 else doc
        formatted += f"{i+1}. {snippet}\n"
        
        # Add source citation
        if include_sources:
            source = f"📄 Source: {meta.get('source_filename', 'Unknown')}"
            if meta.get('page'):
                source += f" (p. {meta['page']})"
            source += f" | Relevance: {score:.0%}\n"
            formatted += source
        
        formatted += "\n"
    
    return formatted
```

### 5. Hybrid Search (Coming Soon)

```python
# Note: ChromaDB 0.5.0+ will support hybrid search natively
# For now, implement manually by combining dense + BM25

def hybrid_search(
    collection: chromadb.Collection,
    query_text: str,
    n_results: int = 10,
    alpha: float = 0.7  # Weight for dense search (1-alpha for BM25)
) -> List[dict]:
    """Hybrid search combining dense embeddings and BM25
    
    Alpha = 0.7 means 70% weight on embeddings, 30% on keyword match
    """
    # Dense search
    dense_results = collection.query(
        query_texts=[query_text],
        n_results=n_results * 2,  # Get more for fusion
        include=["documents", "metadatas", "distances"]
    )
    
    # For now, return dense results
    # TODO: Implement BM25 when ChromaDB adds native support
    # or integrate external BM25 library
    
    return dense_results
```

### 6. Validation

```python
def validate_metadata(metadata: dict) -> bool:
    """Validate metadata against Project Clover schema
    
    Required fields:
    - source_filename
    - system
    - module
    - ingest_job_id
    - ingested_at
    """
    required_fields = [
        "source_filename",
        "system", 
        "module",
        "ingest_job_id",
        "ingested_at"
    ]
    
    for field in required_fields:
        if field not in metadata:
            print(f"Missing required field: {field}")
            return False
    
    # Validate system values
    valid_systems = ["PeopleNaveeX", "SAP", "Custom", "General"]
    if metadata["system"] not in valid_systems:
        print(f"Invalid system: {metadata['system']}")
        return False
    
    return True
```

## Summary Checklist

When implementing ChromaDB for Project Clover:

- âœ… Use `HttpClient` to connect to your ChromaDB server
- âœ… Use descriptive collection names with versioning
- âœ… Follow the standard metadata schema (DocumentMetadata)
- âœ… Batch operations for efficiency (batch_size = 100-500)
- âœ… Implement proper error handling and retries
- âœ… Use metadata filters for system/module/role scoping
- âœ… Apply distance thresholds to filter low-quality results
- âœ… Chunk documents with overlap (500 tokens, 50 overlap)
- âœ… Validate metadata before insertion
- âœ… Implement deduplication checks
- âœ… Format results appropriately for Lark messages
- âœ… Monitor collection statistics regularly
- âœ… Cache frequent queries when possible
- âœ… Test batch sizes for optimal performance

## References

- ChromaDB Documentation: https://docs.trychroma.com/
- Project Clover SRS: Section 10 (Data Models)
- Embedding Models: OpenAI text-embedding-3-small recommended