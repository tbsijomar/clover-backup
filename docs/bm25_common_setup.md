# Common BM25 Setup Instructions utilizing LangChain

## Prerequisites
- Ensure you have Python installed (version 3.7 or higher).
- Install necessary libraries:
  ```bash
  pip install langchain rank_bm25 nltk tiktoken
  ```
- Download NLTK data (if nltk will be used as tokenizer):
  ```python
    import nltk
    nltk.download('punkt_tab')
  ```
- Initialize tiktoken (if tiktoken will be used as tokenizer):
  ```python
    import tiktoken
    tiktoken_tokenizer = tiktoken.get_encoding("cl100k_base")
  ```

## BM25 Setup Steps

1. **Import Required Libraries**:
   ```python
   from langchain_community.retrievers import BM25Retriever
   from langchain_core.documents import Document
   from nltk.tokenize import word_tokenize
   import nltk
   ```

2. **Prepare Your Documents**:
    ```python

    retriever = BM25Retriever.from_documents(
        [
            Document(page_content="foo"),
            Document(page_content="bar"),
            Document(page_content="world"),
            Document(page_content="hello"),
            Document(page_content="foo bar"),
        ],
        k=2,
        preprocess_func= tiktoken_tokenizer if tiktoken_tokenizer else word_tokenize
    )
    ```

3. **Retrieve Relevant Documents**:
    ```python
    query = "hello world"
    documents = retriever.invoke(query)
    ```