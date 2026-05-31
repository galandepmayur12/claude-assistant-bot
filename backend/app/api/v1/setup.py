from fastapi import APIRouter, Depends

from app.api.deps import DbSession
from app.core.config import get_settings
from app.models.schemas import (
    DatabaseValidateResponse,
    SetupCompleteRequest,
    SetupStatusResponse,
    SetupValidateClaudeRequest,
    SetupValidateDatabaseRequest,
)
from app.services.setup_service import SetupService

router = APIRouter(prefix="/setup", tags=["setup"])


@router.get("/status", response_model=SetupStatusResponse)
async def setup_status(db: DbSession):
    service = SetupService(db)
    complete = await service.is_complete()
    settings = get_settings()
    return SetupStatusResponse(
        setup_complete=complete or settings.setup_complete,
        app_name=settings.app_name,
    )


@router.post("/validate-database", response_model=DatabaseValidateResponse)
async def validate_database(body: SetupValidateDatabaseRequest, db: DbSession):
    service = SetupService(db)
    return await service.validate_database(body.database)


@router.post("/validate-claude")
async def validate_claude(body: SetupValidateClaudeRequest):
    service = SetupService.__new__(SetupService)  # no session needed
    from app.providers.claude_cli import ClaudeCLIProvider

    provider = ClaudeCLIProvider(body.claude_cli_path)
    health = await provider.health_check()
    return {"ok": health.healthy, "message": health.message, "version": health.version}


@router.post("/complete")
async def complete_setup(body: SetupCompleteRequest, db: DbSession):
    service = SetupService(db)
    result = await service.complete(body)
    from app.core.security import create_access_token
    from app.models.schemas import TokenResponse, UserResponse

    token = create_access_token(result["admin_id"], {"role": "admin"})
    from app.repositories.user_repository import UserRepository

    admin = await UserRepository(db).get_by_id(result["admin_id"])
    return {
        "ok": True,
        "fernet_key": result["fernet_key"],
        "workspace": result["workspace"],
        "database_url_masked": result.get("database_url_masked"),
        "tables_created": result.get("tables_created", True),
        "tables": result.get("tables", []),
        "token": TokenResponse(
            access_token=token,
            user=UserResponse.model_validate(admin),
        ),
    }
