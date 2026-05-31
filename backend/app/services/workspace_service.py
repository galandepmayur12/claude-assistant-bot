"""Workspace directory management."""

from pathlib import Path


class WorkspaceService:
    SUBDIRS = ["users", "projects", "contexts", "temp", "logs", "global", "uploads"]

    @staticmethod
    def ensure_structure(workspace_root: Path, uploads_dir: Path | None = None) -> None:
        for name in WorkspaceService.SUBDIRS:
            (workspace_root / name).mkdir(parents=True, exist_ok=True)
        if uploads_dir:
            uploads_dir.mkdir(parents=True, exist_ok=True)
        global_md = workspace_root / "global" / "global.md"
        if not global_md.exists():
            global_md.write_text("# Global Context\n", encoding="utf-8")

    @staticmethod
    def user_context_dir(workspace: Path, user_id: str) -> Path:
        d = workspace / "users" / user_id
        d.mkdir(parents=True, exist_ok=True)
        return d
