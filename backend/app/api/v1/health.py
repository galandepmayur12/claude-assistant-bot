from fastapi import APIRouter

from app.core.config import get_settings
from app.models.schemas import HealthResponse
from app.providers.claude_cli import ClaudeCLIProvider

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
async def health():
    settings = get_settings()
    provider = ClaudeCLIProvider()
    cli_health = await provider.health_check()
    return HealthResponse(
        status="ok",
        database="configured",
        claude_cli="ok" if cli_health.healthy else cli_health.message,
        setup_complete=settings.setup_complete,
    )
