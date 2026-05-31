# Entity-Relationship Diagram

```mermaid
erDiagram
    USERS ||--o| ASSISTANT_PROFILES : "has profile"
    USERS ||--o{ CONVERSATIONS : owns
    CONVERSATIONS ||--o{ MESSAGES : contains
    ASSISTANT_PROFILES ||--o{ CONTEXT_FILES : has
    USERS ||--o{ AUDIT_LOGS : generates
    CONFIGURATIONS ||--|| USERS : "managed by admin"

    USERS {
        VARCHAR2 id PK
        VARCHAR2 name
        VARCHAR2 email UK
        TIMESTAMP created_date
        TIMESTAMP last_active
        VARCHAR2 role
        VARCHAR2 assistant_profile_id FK
        NUMBER is_deleted
    }

    ASSISTANT_PROFILES {
        VARCHAR2 id PK
        VARCHAR2 name
        CLOB personality
        CLOB coding_style
        CLOB response_tone
        CLOB restrictions
        CLOB allowed_tools
        CLOB expertise_domains
        TIMESTAMP created_at
        TIMESTAMP updated_at
        NUMBER is_deleted
    }

    CONVERSATIONS {
        VARCHAR2 id PK
        VARCHAR2 user_id FK
        VARCHAR2 title
        VARCHAR2 assistant_profile_id FK
        TIMESTAMP created_at
        TIMESTAMP updated_at
        NUMBER is_deleted
    }

    MESSAGES {
        VARCHAR2 id PK
        VARCHAR2 conversation_id FK
        VARCHAR2 role
        CLOB content
        NUMBER token_count
        NUMBER execution_ms
        TIMESTAMP created_at
        NUMBER is_deleted
    }

    CONTEXT_FILES {
        VARCHAR2 id PK
        VARCHAR2 owner_type
        VARCHAR2 owner_id
        VARCHAR2 file_type
        VARCHAR2 file_path
        NUMBER version
        TIMESTAMP created_at
        NUMBER is_deleted
    }

    CONFIGURATIONS {
        VARCHAR2 id PK
        VARCHAR2 key UK
        CLOB value_encrypted
        VARCHAR2 category
        TIMESTAMP updated_at
    }

    AUDIT_LOGS {
        VARCHAR2 id PK
        VARCHAR2 user_id FK
        VARCHAR2 action
        CLOB details
        VARCHAR2 ip_address
        TIMESTAMP created_at
    }

    CLAUDE_EXECUTIONS {
        VARCHAR2 id PK
        VARCHAR2 conversation_id FK
        VARCHAR2 message_id FK
        NUMBER execution_ms
        NUMBER exit_code
        CLOB stderr_snippet
        TIMESTAMP created_at
    }
```

## Indexes (summary)

- `USERS(email)` — unique where `is_deleted = 0`
- `MESSAGES(conversation_id, created_at)`
- `CONVERSATIONS(user_id, updated_at DESC)`
- `AUDIT_LOGS(created_at DESC)`
- `CONTEXT_FILES(owner_type, owner_id, file_type, version DESC)`
