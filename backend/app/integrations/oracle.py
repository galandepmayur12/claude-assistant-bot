"""Oracle Database integration layer — connection helpers for production."""

from urllib.parse import quote_plus

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


def build_oracle_dsn(
    host: str,
    port: int,
    user: str,
    password: str,
    service_name: str = "",
    sid: str = "",
) -> str:
    """Build SQLAlchemy async URL for oracledb thin mode (service_name or SID)."""
    safe_pass = quote_plus(password)
    base = f"oracle+oracledb://{user}:{safe_pass}@{host}:{port}/"
    if sid.strip():
        return f"{base}?sid={quote_plus(sid.strip())}"
    svc = service_name.strip() or "XEPDB1"
    return f"{base}?service_name={quote_plus(svc)}"


def format_connection_display(
    host: str,
    port: int,
    user: str,
    service_name: str = "",
    sid: str = "",
) -> str:
    ident = f"sid={sid}" if sid.strip() else f"service={service_name or 'XEPDB1'}"
    return f"{user}@{host}:{port} ({ident})"


async def test_oracle_connection(
    host: str,
    port: int,
    user: str,
    password: str,
    service_name: str = "",
    sid: str = "",
) -> tuple[bool, str]:
    try:
        import oracledb

        kwargs: dict = {
            "user": user,
            "password": password,
            "host": host,
            "port": port,
        }
        if sid.strip():
            kwargs["sid"] = sid.strip()
        else:
            kwargs["service_name"] = (service_name or "XEPDB1").strip()

        conn = oracledb.connect(**kwargs)
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM DUAL")
            cur.fetchone()
        conn.close()
        display = format_connection_display(host, port, user, service_name, sid)
        return True, f"Oracle connection successful — {display}"
    except ImportError:
        return False, "oracledb package not installed"
    except Exception as e:
        logger.exception("Oracle connection failed")
        return False, str(e)


async def create_oracle_tables(database_url: str) -> tuple[bool, str, list[str]]:
    """Create application tables on Oracle via SQLAlchemy metadata."""
    from sqlalchemy.ext.asyncio import create_async_engine

    from app.core.database import Base
    from app.models import orm  # noqa: F401

    try:
        engine = create_async_engine(database_url, echo=False)
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        tables = sorted(Base.metadata.tables.keys())
        await engine.dispose()
        return True, f"Created {len(tables)} tables on Oracle", tables
    except Exception as e:
        logger.exception("Oracle table creation failed")
        return False, str(e), []


def get_effective_database_url() -> str:
    settings = get_settings()
    return settings.database_url
