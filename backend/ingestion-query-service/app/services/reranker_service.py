"""
JINA AI Reranking Service

Uses JINA AI's reranking model to reorder search results for improved relevance.
Based on jina_ai_ranking.md reference.
"""
import logging
from typing import List, Dict, Any
import requests
import os
from tenacity import retry, stop_after_attempt, wait_exponential

from ..config import settings

logger = logging.getLogger(__name__)


class RerankerService:
    """Service for reranking search results using JINA AI"""

    def __init__(self):
        """Initialize JINA AI reranker"""
        self.api_url = 'https://api.jina.ai/v1/rerank'
        self.api_key = settings.JINA_API_KEY
        self.model = "jina-reranker-v2-base-multilingual"
        self.headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {self.api_key}'
        }

        if not self.api_key:
            logger.warning("JINA_API_KEY not configured. Reranking will be skipped.")

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    def rerank(
        self,
        query: str,
        results: List[Dict[str, Any]],
        top_n: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Rerank search results using JINA AI

        Args:
            query: Search query
            results: List of search results to rerank
            top_n: Number of top results to return after reranking

        Returns:
            Reranked results with updated scores
        """
        if not self.api_key:
            logger.warning("JINA API key not configured, skipping reranking")
            return results[:top_n]

        if not results:
            logger.warning("No results to rerank")
            return []

        try:
            # Prepare documents for JINA API
            documents = [result.get('text', '') for result in results]

            # Build API request following jina_ai_ranking.md pattern
            data = {
                "model": self.model,
                "query": query,
                "top_n": min(top_n, len(documents)),
                "documents": documents,
                "return_documents": False
            }

            logger.info(f"Reranking {len(documents)} results with JINA AI (top_n={top_n})")

            # Make API request
            response = requests.post(
                self.api_url,
                headers=self.headers,
                json=data,
                timeout=30
            )

            response.raise_for_status()
            rerank_response = response.json()

            # Process response following the schema from jina_ai_ranking.md
            # Response schema:
            # {
            #   "model": "jina-reranker-v2-base-multilingual",
            #   "object": "list",
            #   "usage": {"total_tokens": 896},
            #   "results": [
            #     {"index": 0, "relevance_score": 0.87831426},
            #     {"index": 6, "relevance_score": 0.87747681},
            #     ...
            #   ]
            # }

            reranked_results = []
            for rerank_item in rerank_response.get('results', []):
                index = rerank_item.get('index')
                relevance_score = rerank_item.get('relevance_score')

                if index is not None and index < len(results):
                    result = results[index].copy()
                    result['score'] = float(relevance_score)
                    result['source'] = 'jina_reranked'
                    result['original_score'] = results[index].get('score', 0.0)
                    result['original_rank'] = index + 1
                    reranked_results.append(result)

            logger.info(
                f"Reranking complete: {len(reranked_results)} results. "
                f"Top score: {reranked_results[0]['score']:.4f}" if reranked_results else "No results"
            )

            return reranked_results

        except requests.exceptions.RequestException as e:
            logger.error(f"JINA AI API request failed: {e}", exc_info=True)
            # Fallback: return original results
            return results[:top_n]
        except Exception as e:
            logger.error(f"Error in reranking: {e}", exc_info=True)
            # Fallback: return original results
            return results[:top_n]


# Global instance
reranker_service = RerankerService()

if __name__ == "__main__":
    
    # Example Usage
    sample_query = "What is Project Clover?"
    
    sample_results = [
        """
        ## 🎯 What is Project Clover?

Project Clover is an **AI-powered assistant** accessible through **Lark messaging** that helps Functional Consultants and Developers:

✅ **Validate issues** against documentation instantly with enhanced OCR processing  
✅ **Search code** in GitHub repositories  
✅ **Generate and run tests** automatically  
✅ **Find past conversations** when needed  
✅ **Process complex documents** with 97% accuracy using DeepSeek-OCR

**Key Benefits:**
- ⏱️ **30% faster issue resolution**
- 🎯 **40% reduction in developer escalations**
- 📚 **Enhanced knowledge processing** with advanced OCR for scanned docs, tables, and charts
- 🤖 **Automated testing** saves hours of manual work
- 💰 **Cost-efficient OCR** powered by Modal.com GPU infrastructure

---

## 👥 Who Uses Project Clover?

### **Functional Consultants (FCs)**
- Chat with bot in Lark to ask questions
- Reference issues from Lark Base
- Get answers with documentation citations
- Escalate to developers when needed

### **Developers**
- Search code repositories via chat
- Generate test scripts automatically
- Review test results with visual reports
- Receive escalations from FCs with full context
        """,
""" 
### **Developers**
- Search code repositories via chat
- Generate test scripts automatically
- Review test results with visual reports
- Receive escalations from FCs with full context

### **Administrators**
- Manage system via separate web console
- Upload documentation for the bot
- Monitor system health
- Manage users and API keys

---

## 🏗️ How It Works (Visual Overview)
""",
""" 
### High-Level System Flow
""",
""" 
```
┌─────────────────────────────────────────────────────────┐
│                    USERS                                 │
│                                                          │
│  👤 FC (Lark) → Asks Questions                          │
│  👨‍💻 Developer (Lark) → Gets Code + Tests                │
│  👔 Admin (Web) → Manages System                        │
└─────────────────────────────────────────────────────────┘
                         ↓
┌─────────────────────────────────────────────────────────┐
│              LARK PLATFORM (Interface)                   │
│                                                          │
│  💬 Lark Bot → Chat interface                           │
│  📊 Lark Base → Issue tracking                          │
└─────────────────────────────────────────────────────────┘
                         ↓
┌─────────────────────────────────────────────────────────┐
│         PROJECT CLOVER (AI Brain)                       │
│                                                          │
│  🤖 Agent → Understands questions                       │
│  📚 Enhanced Documentation Search → Finds answers       │
│  💻 Code Search → Locates relevant code                 │
│  🧪 Test Generator → Creates & runs tests              │
│  🔍 DeepSeek-OCR → Processes complex documents          │
└─────────────────────────────────────────────────────────┘
                         ↓
┌─────────────────────────────────────────────────────────┐
""",
""" 
│  🧪 Test Generator → Creates & runs tests              │
│  🔍 DeepSeek-OCR → Processes complex documents          │
└─────────────────────────────────────────────────────────┘
                         ↓
┌─────────────────────────────────────────────────────────┐
│              DATA STORAGE & PROCESSING                   │
│                                                          │
│  📖 Documents → Enhanced with OCR processing             │
│  💬 Conversations → Saved for history                   │
│  🔐 API Keys → Secured in vault                         │
│  ⚡ Modal.com → GPU-powered OCR service                 │
└─────────────────────────────────────────────────────────┘
""",
""" 
## 📊 Real User Scenarios

### Scenario 1: FC Validates an Issue

```
1. FC types in Lark: "/issue ISSUE-1234"
   ↓
2. Bot fetches issue details from Lark Base
   ↓
3. FC asks: "How do I fix the GL mapping error?"
   ↓
4. Bot searches documentation and provides:
   • Step-by-step solution
   • Links to relevant docs
   • Configuration examples
   ↓
5. Issue resolved in 5 minutes (vs. 30 minutes before)
```

### Scenario 2: Developer Generates Test

```
1. Developer types: "Generate test for payroll posting"
   ↓
2. Bot searches:
   • Documentation for payroll process
   • Code for payroll validation
   ↓
3. Bot generates Playwright test script
   ↓
4. Developer clicks [▶️ Run Test] button
   ↓
5. Bot executes test and returns:
   • Pass/fail status
   • Screenshots
   • Detailed logs
   ↓
6. Test creation automated (vs. 2 hours manual work)
```
""",
""" 
### Scenario 3: Admin Uploads Complex Documentation

```
1. Admin logs into web console
   ↓
2. Uploads complex PDF with scanned tables and charts
   ↓
3. System processes document with DeepSeek-OCR:
   • Extracts text with 97% accuracy
   • Processes tables and charts structurally
   • Identifies formulas and diagrams
   • Splits into enhanced searchable chunks
   ↓
4. Document indexed with structured content in 2 minutes
   ↓
5. Bot can now answer questions about specific table data and chart information
```

---

## 🏗️ Enhanced System Architecture
""",
""" 
### Updated Working Directory Structure
""",
""" 
```bash
project_clover/
├─ backend/
│  ├─ admin-api/
│  ├─ agent-orchestrator/
│  ├─ ingestion-service/
│  └─ ocr-service/                 # 🆕 Modal OCR FastAPI + DeepSeek integration
│     ├─ app/
│     │  ├─ __init__.py
│     │  ├─ main.py                # FastAPI endpoints (/ocr, /result, /healthz)
│     │  ├─ modal_app.py           # Modal entrypoint & GPU function definitions
│     │  ├─ inference.py           # DeepSeek-OCR model load + inference logic
│     │  ├─ schemas.py             # Pydantic schemas
│     │  └─ utils.py               # PDF/image preprocessing
│     ├─ requirements.txt
│     ├─ Dockerfile
│     └─ README.md
│
├─ infrastructure/
│  ├─ kubernetes/
│  ├─ modal/                       # 🆕 Modal deployment configs
│  │  ├─ modal_config.json         # GPU type, env vars, cache refs
│  │  ├─ deploy_modal_ocr.py       # Deployment helper script
│  │  └─ volumes/                  # Optional: cached weights
│  └─ docker-compose.yml
│
├─ docs/
""",
""" 
│  │  ├─ deploy_modal_ocr.py       # Deployment helper script
│  │  └─ volumes/                  # Optional: cached weights
│  └─ docker-compose.yml
│
├─ docs/
│  ├─ ocr_service_arch.md          # 🆕 Architecture & integration doc
│  └─ ...
└─ ...
""",
"""
 ```

This introduces a **new modular OCR microservice** without disturbing other backend systems, ensuring clear separation of concerns and easier scalability.

---
""",
    ]

    # reranked = reranker_service.s