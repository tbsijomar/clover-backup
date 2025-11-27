```mermaid
erDiagram
    agent_executions {
        uuid id
        uuid conversation_id
        uuid message_id
    }

    api_keys {
        uuid id
        uuid created_by
    }

    audit_logs {
        uuid id
        uuid user_id
    }

    checkpoint_blobs {
        text thread_id
        text checkpoint_ns
    }

    checkpoint_writes {
        text thread_id
        text checkpoint_ns
    }

    checkpoints {
        text thread_id
        text checkpoint_ns
    }

    client_mappings {
        uuid id
    }

    conversations {
        uuid id
        uuid user_session_id
    }

    doc_ingest_jobs {
        uuid id
        uuid created_by
    }

    doc_ingestion_status {
        uuid id
    }

    episodic_memory {
        uuid id
        uuid conversation_id
    }

    memory_cache_tracking {
        text cache_key
    }

    messages {
        uuid id
        uuid conversation_id
    }

    recent_test_runs {
        uuid id
    }

    semantic_memory {
        uuid id
        uuid source_conversation_id
    }

    test_runs {
        uuid id
        uuid conversation_id
        uuid user_id
    }

    user_profiles {
        uuid id
        uuid user_session_id
    }

    user_sessions {
        uuid id
        text user_id
    }

    users {
        uuid id
    }

    %% Relationships

    users ||--o{ user_sessions : "has sessions"
    user_sessions ||--o{ conversations : "starts"
    conversations ||--o{ messages : "contains"
    conversations ||--o{ agent_executions : "executes"
    conversations ||--o{ episodic_memory : "episodic refs"
    conversations ||--o{ semantic_memory : "semantic refs"
    conversations ||--o{ test_runs : "test traces"

    users ||--o{ audit_logs : "creates logs"

    user_sessions ||--o{ user_profiles : "has profile"

    users ||--o{ api_keys : "owns API keys"

    conversations ||--o{ doc_ingest_jobs : "ingest jobs"

    conversations ||--o{ doc_ingestion_status : "ingest status"

    conversations ||--o{ recent_test_runs : "recent tests"

    conversations ||--o{ checkpoint_writes : "writes"
    conversations ||--o{ checkpoint_blobs : "blobs"
    conversations ||--o{ checkpoints : "checkpoints"

```
