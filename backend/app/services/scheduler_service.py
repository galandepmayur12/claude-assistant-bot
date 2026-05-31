"""APScheduler jobs — Phase 4 automation."""

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)
scheduler = AsyncIOScheduler()


def register_jobs() -> None:
    settings = get_settings()

    @scheduler.scheduled_job("cron", hour=2, minute=0, id="cleanup_temp")
    async def cleanup_temp() -> None:
        import shutil
        from datetime import datetime, timedelta

        temp = settings.workspace_path / "temp"
        if not temp.exists():
            return
        cutoff = datetime.now().timestamp() - (24 * 3600)
        for p in temp.iterdir():
            if p.is_dir() and p.stat().st_mtime < cutoff:
                shutil.rmtree(p, ignore_errors=True)
                logger.info("Removed temp session %s", p.name)

    logger.info("Scheduler jobs registered (cleanup_temp daily 2 AM)")


def start_scheduler() -> None:
    if not scheduler.running:
        register_jobs()
        scheduler.start()
