-- Oracle DDL: Claude Assistant Bot Platform
-- Run as application schema owner after creating user/tablespace

-- =============================================================================
-- ASSISTANT_PROFILES
-- =============================================================================
CREATE TABLE assistant_profiles (
    id              VARCHAR2(36) PRIMARY KEY,
    name            VARCHAR2(255) NOT NULL,
    personality     CLOB,
    coding_style    CLOB,
    response_tone   CLOB,
    restrictions    CLOB,
    allowed_tools   CLOB,
    expertise_domains CLOB,
    system_prompt   CLOB,
    created_at      TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL,
    updated_at      TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL,
    is_deleted      NUMBER(1) DEFAULT 0 NOT NULL,
    CONSTRAINT chk_ap_deleted CHECK (is_deleted IN (0, 1))
);

CREATE INDEX idx_ap_name ON assistant_profiles (name) WHERE is_deleted = 0;

-- =============================================================================
-- USERS
-- =============================================================================
CREATE TABLE users (
    id                  VARCHAR2(36) PRIMARY KEY,
    name                VARCHAR2(255) NOT NULL,
    email               VARCHAR2(320) NOT NULL,
    password_hash       VARCHAR2(255),
    role                VARCHAR2(32) DEFAULT 'user' NOT NULL,
    assistant_profile_id VARCHAR2(36),
    created_date        TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL,
    last_active         TIMESTAMP,
    is_deleted          NUMBER(1) DEFAULT 0 NOT NULL,
    CONSTRAINT fk_users_profile FOREIGN KEY (assistant_profile_id)
        REFERENCES assistant_profiles(id),
    CONSTRAINT chk_users_role CHECK (role IN ('admin', 'user', 'guest')),
    CONSTRAINT chk_users_deleted CHECK (is_deleted IN (0, 1))
);

CREATE UNIQUE INDEX idx_users_email_active ON users (email) WHERE is_deleted = 0;
CREATE INDEX idx_users_last_active ON users (last_active DESC);

-- =============================================================================
-- CONVERSATIONS
-- =============================================================================
CREATE TABLE conversations (
    id                  VARCHAR2(36) PRIMARY KEY,
    user_id             VARCHAR2(36) NOT NULL,
    title               VARCHAR2(500),
    assistant_profile_id VARCHAR2(36),
    session_id          VARCHAR2(64),
    created_at          TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL,
    updated_at          TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL,
    is_deleted          NUMBER(1) DEFAULT 0 NOT NULL,
    CONSTRAINT fk_conv_user FOREIGN KEY (user_id) REFERENCES users(id),
    CONSTRAINT fk_conv_profile FOREIGN KEY (assistant_profile_id)
        REFERENCES assistant_profiles(id),
    CONSTRAINT chk_conv_deleted CHECK (is_deleted IN (0, 1))
);

CREATE INDEX idx_conv_user_updated ON conversations (user_id, updated_at DESC);
CREATE INDEX idx_conv_session ON conversations (session_id);

-- =============================================================================
-- MESSAGES
-- =============================================================================
CREATE TABLE messages (
    id              VARCHAR2(36) PRIMARY KEY,
    conversation_id VARCHAR2(36) NOT NULL,
    role            VARCHAR2(32) NOT NULL,
    content         CLOB NOT NULL,
    token_count     NUMBER DEFAULT 0,
    execution_ms    NUMBER,
    metadata_json   CLOB,
    created_at      TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL,
    is_deleted      NUMBER(1) DEFAULT 0 NOT NULL,
    CONSTRAINT fk_msg_conv FOREIGN KEY (conversation_id) REFERENCES conversations(id),
    CONSTRAINT chk_msg_role CHECK (role IN ('user', 'assistant', 'system')),
    CONSTRAINT chk_msg_deleted CHECK (is_deleted IN (0, 1))
);

CREATE INDEX idx_msg_conv_created ON messages (conversation_id, created_at);

-- =============================================================================
-- CONTEXT_FILES
-- =============================================================================
CREATE TABLE context_files (
    id          VARCHAR2(36) PRIMARY KEY,
    owner_type  VARCHAR2(32) NOT NULL,
    owner_id    VARCHAR2(36) NOT NULL,
    file_type   VARCHAR2(64) NOT NULL,
    file_path   VARCHAR2(1024) NOT NULL,
    version     NUMBER DEFAULT 1 NOT NULL,
    checksum    VARCHAR2(64),
    created_at  TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL,
    is_deleted  NUMBER(1) DEFAULT 0 NOT NULL,
    CONSTRAINT chk_cf_owner CHECK (owner_type IN ('global', 'project', 'user', 'assistant')),
    CONSTRAINT chk_cf_deleted CHECK (is_deleted IN (0, 1))
);

CREATE INDEX idx_cf_owner ON context_files (owner_type, owner_id, file_type, version DESC);

-- =============================================================================
-- CONFIGURATIONS
-- =============================================================================
CREATE TABLE configurations (
    id              VARCHAR2(36) PRIMARY KEY,
    config_key      VARCHAR2(255) NOT NULL,
    value_encrypted CLOB NOT NULL,
    category        VARCHAR2(64) DEFAULT 'app',
    updated_at      TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL,
    CONSTRAINT uq_config_key UNIQUE (config_key)
);

-- =============================================================================
-- AUDIT_LOGS
-- =============================================================================
CREATE TABLE audit_logs (
    id          VARCHAR2(36) PRIMARY KEY,
    user_id     VARCHAR2(36),
    action      VARCHAR2(128) NOT NULL,
    details     CLOB,
    ip_address  VARCHAR2(45),
    created_at  TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL,
    CONSTRAINT fk_audit_user FOREIGN KEY (user_id) REFERENCES users(id)
);

CREATE INDEX idx_audit_created ON audit_logs (created_at DESC);

-- =============================================================================
-- CLAUDE_EXECUTIONS (observability)
-- =============================================================================
CREATE TABLE claude_executions (
    id              VARCHAR2(36) PRIMARY KEY,
    conversation_id VARCHAR2(36),
    message_id      VARCHAR2(36),
    execution_ms    NUMBER,
    exit_code       NUMBER,
    stderr_snippet  VARCHAR2(4000),
    token_usage     NUMBER,
    created_at      TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL,
    CONSTRAINT fk_exec_conv FOREIGN KEY (conversation_id) REFERENCES conversations(id)
);

CREATE INDEX idx_exec_created ON claude_executions (created_at DESC);

-- =============================================================================
-- SEED: default assistant profile (optional)
-- =============================================================================
-- INSERT INTO assistant_profiles (id, name, system_prompt) VALUES (...);
