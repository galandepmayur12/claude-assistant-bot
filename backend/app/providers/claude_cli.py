"""Claude CLI subprocess provider — secure, no shell, stream stdout."""

import asyncio
import time
from collections.abc import AsyncIterator
from pathlib import Path

from app.core.config import get_settings
from app.core.logging import get_logger
from app.core.security import sanitize_cli_argument
from app.providers.base import ExecutionOptions, LLMProvider, ProviderHealth

logger = get_logger(__name__)

# Active processes keyed by session_id for cancellation
_active_processes: dict[str, asyncio.subprocess.Process] = {}


class ClaudeCLIProvider(LLMProvider):
    def __init__(self, cli_path: str | None = None):
        settings = get_settings()
        self.cli_path = Path(cli_path or settings.claude_cli_path)
        self.timeout = settings.claude_timeout_seconds

    async def health_check(self) -> ProviderHealth:
        if not self._resolve_cli().exists() and self.cli_path.name == self.cli_path.as_posix():
            # May be on PATH
            try:
                proc = await asyncio.create_subprocess_exec(
                    self.cli_path.as_posix(),
                    "--version",
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                )
                stdout, _ = await asyncio.wait_for(proc.communicate(), timeout=15)
                if proc.returncode == 0:
                    return ProviderHealth(
                        healthy=True,
                        message="Claude CLI available",
                        version=stdout.decode().strip()[:200],
                    )
                return ProviderHealth(healthy=False, message=f"Exit code {proc.returncode}")
            except FileNotFoundError:
                return ProviderHealth(healthy=False, message="Claude CLI not found on PATH")
            except asyncio.TimeoutError:
                return ProviderHealth(healthy=False, message="Claude CLI version check timed out")
            except Exception as e:
                return ProviderHealth(healthy=False, message=str(e))

        cli = self._resolve_cli()
        if not cli.exists():
            return ProviderHealth(healthy=False, message=f"CLI not found: {cli}")
        try:
            proc = await asyncio.create_subprocess_exec(
                str(cli),
                "--version",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, _ = await asyncio.wait_for(proc.communicate(), timeout=15)
            if proc.returncode == 0:
                return ProviderHealth(
                    healthy=True,
                    message="OK",
                    version=stdout.decode().strip()[:200],
                )
            return ProviderHealth(healthy=False, message=f"Exit {proc.returncode}")
        except Exception as e:
            return ProviderHealth(healthy=False, message=str(e))

    def _resolve_cli(self) -> Path:
        return self.cli_path

    async def execute_stream(
        self, prompt: str, options: ExecutionOptions
    ) -> AsyncIterator[str]:
        settings = get_settings()
        session_dir = settings.workspace_path / "temp" / options.session_id
        session_dir.mkdir(parents=True, exist_ok=True)
        prompt_file = session_dir / "prompt.txt"
        safe_prompt = sanitize_cli_argument(prompt)
        prompt_file.write_text(safe_prompt, encoding="utf-8")

        cli = self._resolve_cli()
        executable = str(cli) if cli.exists() else self.cli_path.as_posix()

        # Never use shell=True; pass prompt via --print with stdin/file pattern
        # Claude CLI: claude --print reads from argument (bounded size)
        max_chars = 180_000
        cmd = [executable, "--print", safe_prompt[:max_chars]]

        logger.info("Claude CLI exec session=%s conv=%s", options.session_id, options.conversation_id)
        start = time.perf_counter()

        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd=str(session_dir),
        )
        _active_processes[options.session_id] = proc

        try:
            assert proc.stdout is not None
            while True:
                line = await asyncio.wait_for(proc.stdout.readline(), timeout=self.timeout)
                if not line:
                    break
                text = line.decode("utf-8", errors="replace")
                # Simulate token streaming: yield line or chunks
                for i in range(0, len(text), 8):
                    yield text[i : i + 8]
                    await asyncio.sleep(0)  # cooperative yield

            await proc.wait()
            elapsed_ms = int((time.perf_counter() - start) * 1000)
            logger.info(
                "Claude CLI done session=%s exit=%s ms=%s",
                options.session_id,
                proc.returncode,
                elapsed_ms,
            )
            if proc.returncode != 0 and proc.stderr:
                err = (await proc.stderr.read()).decode("utf-8", errors="replace")[:500]
                logger.warning("Claude stderr: %s", err)
                yield f"\n[Error: Claude CLI exited with code {proc.returncode}]"
        except asyncio.TimeoutError:
            await cancel_execution(options.session_id)
            yield "\n[Error: Claude CLI execution timed out]"
        finally:
            _active_processes.pop(options.session_id, None)


async def cancel_execution(session_id: str) -> bool:
    proc = _active_processes.get(session_id)
    if proc and proc.returncode is None:
        proc.terminate()
        try:
            await asyncio.wait_for(proc.wait(), timeout=5)
        except asyncio.TimeoutError:
            proc.kill()
        return True
    return False
