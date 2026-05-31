"""Pydantic API models."""

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, EmailStr, Field


class DatabaseConfig(BaseModel):
    host: str = "localhost"
    port: int = 1521
    sid: str = ""  # Oracle instance SID (e.g. ORCL) — use SID or service_name
    service_name: str = "XEPDB1"  # PDB service name (e.g. XEPDB1)
    user: str = ""
    password: str = ""
    use_sqlite_dev: bool = True


class DatabaseValidateResponse(BaseModel):
    ok: bool
    message: str
    mode: str = "sqlite"
    tables_created: bool = False
    tables: list[str] = []
    database_path: str | None = None
    connection_display: str | None = None


class SetupValidateDatabaseRequest(BaseModel):
    database: DatabaseConfig


class SetupValidateClaudeRequest(BaseModel):
    claude_cli_path: str


class AdminAccount(BaseModel):
    name: str
    email: EmailStr
    password: str = Field(min_length=8)


class SetupCompleteRequest(BaseModel):
    database: DatabaseConfig
    claude_cli_path: str
    workspace_dir: str
    uploads_dir: str
    default_system_prompt: str
    default_assistant_behavior: str
    admin: AdminAccount


class SetupStatusResponse(BaseModel):
    setup_complete: bool
    app_name: str


class UserRegisterRequest(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    email: EmailStr


class UserResponse(BaseModel):
    id: str
    name: str
    email: str
    role: str
    assistant_profile_id: Optional[str] = None
    created_date: datetime
    last_active: Optional[datetime] = None

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class ConversationCreate(BaseModel):
    title: Optional[str] = "New Chat"
    assistant_profile_id: Optional[str] = None


class ConversationResponse(BaseModel):
    id: str
    user_id: str
    title: Optional[str]
    assistant_profile_id: Optional[str]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class MessageResponse(BaseModel):
    id: str
    conversation_id: str
    role: Literal["user", "assistant", "system"]
    content: str
    execution_ms: Optional[int] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ConversationDetailResponse(ConversationResponse):
    messages: list[MessageResponse] = []


class MessageCreateRequest(BaseModel):
    content: str = Field(min_length=1)


class AssistantProfileCreate(BaseModel):
    name: str
    personality: Optional[str] = None
    coding_style: Optional[str] = None
    response_tone: Optional[str] = None
    restrictions: Optional[str] = None
    system_prompt: Optional[str] = None


class AssistantProfileResponse(BaseModel):
    id: str
    name: str
    personality: Optional[str] = None
    system_prompt: Optional[str] = None

    model_config = {"from_attributes": True}


class HealthResponse(BaseModel):
    status: str
    database: str
    claude_cli: str
    setup_complete: bool
