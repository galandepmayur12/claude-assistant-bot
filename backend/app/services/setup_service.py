"""Setup wizard — validate, initialize workspace, persist encrypted config."""

import os
from pathlib import Path

import yaml
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from app.core.config import get_settings
from app.core.database import Base, init_db
from app.core.security import generate_fernet_key, hash_password
from app.integrations.oracle import (
    build_oracle_dsn,
    create_oracle_tables,
    format_connection_display,
    test_oracle_connection,
)
from app.models.orm import AssistantProfileORM, ConfigurationORM, UserORM
from app.models.schemas import DatabaseConfig, DatabaseValidateResponse, SetupCompleteRequest
from app.providers.claude_cli import ClaudeCLIProvider
from app.services.workspace_service import WorkspaceService


class SetupService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def is_complete(self) -> bool:
        settings = get_settings()
        if settings.setup_complete:
            return True
        stmt = select(ConfigurationORM).where(ConfigurationORM.config_key == "setup_complete")
        result = await self.session.execute(stmt)
        row = result.scalar_one_or_none()
        return row is not None and decrypt_safe(row.value_encrypted) == "true"

    async def validate_database(self, db_config: DatabaseConfig) -> DatabaseValidateResponse:
        if db_config.use_sqlite_dev:
            return await self._validate_sqlite(db_config)

        if not db_config.user or not db_config.password:
            return DatabaseValidateResponse(
                ok=False,
                message="Oracle requires username and password",
                mode="oracle",
                connection_display=format_connection_display(
                    db_config.host,
                    db_config.port,
                    db_config.user or "(missing)",
                    db_config.service_name,
                    db_config.sid,
                ),
            )

        ok, msg = await test_oracle_connection(
            host=db_config.host,
            port=db_config.port,
            user=db_config.user,
            password=db_config.password,
            service_name=db_config.service_name,
            sid=db_config.sid,
        )
        if not ok:
            return DatabaseValidateResponse(
                ok=False,
                message=msg,
                mode="oracle",
                connection_display=format_connection_display(
                    db_config.host,
                    db_config.port,
                    db_config.user,
                    db_config.service_name,
                    db_config.sid,
                ),
            )

        dsn = build_oracle_dsn(
            db_config.host,
            db_config.port,
            db_config.user,
            db_config.password,
            db_config.service_name,
            db_config.sid,
        )
        created_ok, create_msg, tables = await create_oracle_tables(dsn)
        return DatabaseValidateResponse(
            ok=created_ok,
            message=f"{msg}. {create_msg}",
            mode="oracle",
            tables_created=created_ok,
            tables=tables,
            connection_display=format_connection_display(
                db_config.host,
                db_config.port,
                db_config.user,
                db_config.service_name,
                db_config.sid,
            ),
        )

    async def _validate_sqlite(self, db_config: DatabaseConfig) -> DatabaseValidateResponse:
        """SQLite: create local DB file and all tables automatically."""
        from app.models import orm  # noqa: F401

        data_dir = Path(__file__).resolve().parents[2] / "data"
        data_dir.mkdir(parents=True, exist_ok=True)
        db_path = data_dir / "app.db"
        url = f"sqlite+aiosqlite:///{db_path}"

        try:
            engine = create_async_engine(url, echo=False)
            async with engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)
            tables = sorted(Base.metadata.tables.keys())
            await engine.dispose()
            return DatabaseValidateResponse(
                ok=True,
                message=f"SQLite ready. Tables created automatically at {db_path}",
                mode="sqlite",
                tables_created=True,
                tables=tables,
                database_path=str(db_path.resolve()),
                connection_display=f"sqlite://{db_path.resolve()}",
            )
        except Exception as e:
            return DatabaseValidateResponse(
                ok=False,
                message=str(e),
                mode="sqlite",
                connection_display=format_connection_display(
                    db_config.host,
                    db_config.port,
                    "local",
                    db_config.service_name,
                    db_config.sid,
                ),
            )

    async def validate_claude(self, cli_path: str) -> tuple[bool, str]:
        provider = ClaudeCLIProvider(cli_path)
        health = await provider.health_check()
        return health.healthy, health.message + (f" ({health.version})" if health.version else "")

    async def complete(self, req: SetupCompleteRequest) -> dict:
        fernet_key = generate_fernet_key()
        workspace = Path(req.workspace_dir).resolve()
        uploads = Path(req.uploads_dir).resolve()

        WorkspaceService.ensure_structure(workspace, uploads)

        profile = AssistantProfileORM(
            name="Default Assistant",
            personality=req.default_assistant_behavior,
            system_prompt=req.default_system_prompt,
        )
        self.session.add(profile)
        await self.session.flush()

        admin = UserORM(
            name=req.admin.name,
            email=req.admin.email,
            password_hash=hash_password(req.admin.password),
            role="admin",
            assistant_profile_id=profile.id,
        )
        self.session.add(admin)

        from cryptography.fernet import Fernet

        fernet = Fernet(fernet_key.encode())

        def enc(s: str) -> str:
            return fernet.encrypt(s.encode()).decode()

        configs = {
            "setup_complete": "true",
            "claude_cli_path": req.claude_cli_path,
            "workspace_root": str(workspace),
            "uploads_dir": str(uploads),
            "db_host": req.database.host,
            "db_port": str(req.database.port),
            "db_sid": req.database.sid,
            "db_service_name": req.database.service_name,
            "db_user": req.database.user,
            "db_password": enc(req.database.password) if req.database.password else "",
            "db_mode": "sqlite" if req.database.use_sqlite_dev else "oracle",
        }
        for key, val in configs.items():
            self.session.add(
                ConfigurationORM(
                    config_key=key,
                    value_encrypted=enc(val) if key == "db_password" else val,
                    category="setup",
                )
            )

        await self.session.flush()
        database_url = await self._resolve_database_url(req.database)
        await self._write_config_files(req, workspace, fernet_key, database_url)
        await init_db()

        tables = sorted(Base.metadata.tables.keys())
        return {
            "workspace": str(workspace),
            "fernet_key": fernet_key,
            "admin_id": admin.id,
            "database_url_masked": _mask_url(database_url),
            "tables": tables,
            "tables_created": True,
        }

    async def _resolve_database_url(self, db: DatabaseConfig) -> str:
        if db.use_sqlite_dev:
            data_dir = Path(__file__).resolve().parents[2] / "data"
            data_dir.mkdir(parents=True, exist_ok=True)
            return f"sqlite+aiosqlite:///{data_dir / 'app.db'}"
        return build_oracle_dsn(
            db.host, db.port, db.user, db.password, db.service_name, db.sid
        )

    async def _write_config_files(
        self,
        req: SetupCompleteRequest,
        workspace: Path,
        fernet_key: str,
        database_url: str,
    ) -> None:
        root = Path(__file__).resolve().parents[2]
        project_root = root.parent
        config_dir = project_root / "config"
        config_dir.mkdir(parents=True, exist_ok=True)

        data = {
            "app": {"setup_complete": True, "env": "production"},
            "database": {
                "driver": "sqlite" if req.database.use_sqlite_dev else "oracle",
                "host": req.database.host,
                "port": req.database.port,
                "sid": req.database.sid,
                "service_name": req.database.service_name,
                "user": req.database.user,
            },
            "claude": {"cli_path": req.claude_cli_path},
            "workspace": {"root": str(workspace), "uploads": req.uploads_dir},
            "assistant": {
                "default_system_prompt": req.default_system_prompt,
                "default_behavior": req.default_assistant_behavior,
            },
        }
        with (config_dir / "config.yaml").open("w", encoding="utf-8") as f:
            yaml.dump(data, f, default_flow_style=False)

        for env_path in [project_root / ".env", root / ".env"]:
            env_lines = [
                "SETUP_COMPLETE=true",
                f"FERNET_KEY={fernet_key}",
                f"DATABASE_URL={database_url}",
                f"CLAUDE_CLI_PATH={req.claude_cli_path}",
                f"WORKSPACE_ROOT={workspace}",
                f"UPLOADS_DIR={req.uploads_dir}",
                f"JWT_SECRET={os.urandom(32).hex()}",
                f"DB_HOST={req.database.host}",
                f"DB_PORT={req.database.port}",
                f"DB_SID={req.database.sid}",
                f"DB_SERVICE_NAME={req.database.service_name}",
                f"DB_USER={req.database.user}",
                f"DB_MODE={'sqlite' if req.database.use_sqlite_dev else 'oracle'}",
            ]
            env_path.write_text("\n".join(env_lines) + "\n", encoding="utf-8")

        global_md = workspace / "global" / "global.md"
        if not global_md.exists():
            global_md.write_text(
                "# Global Context\n\nPlatform-wide assistant guidelines.\n",
                encoding="utf-8",
            )


def _mask_url(url: str) -> str:
    if "@" in url:
        pre, rest = url.split("@", 1)
        if ":" in pre:
            scheme_user = pre.rsplit(":", 1)[0]
            return f"{scheme_user}:***@{rest}"
    return url


def decrypt_safe(value: str) -> str:
    from app.core.security import decrypt_value, get_fernet

    if get_fernet():
        try:
            return decrypt_value(value)
        except Exception:
            return value
    return value
