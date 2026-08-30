import asyncio
import json
import tempfile
from pathlib import Path

from modules.osint.base import OSINTModule, OSINTResult


class UsernameOSINT(OSINTModule):
    """Wraps the `sherlock` CLI to check username presence across platforms.

    Requires `sherlock-project` to be installed and on PATH.
    """

    def __init__(self):
        super().__init__("username_enum", rate_limit_per_min=15)

    async def run(self, target: str) -> OSINTResult:
        await self._throttle()
        with tempfile.TemporaryDirectory(prefix="sherlock_") as out_dir:
            proc = await asyncio.create_subprocess_exec(
                "sherlock",
                target,
                "--json",
                "--output",
                out_dir,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            await proc.wait()

            out_path = Path(out_dir) / f"{target}.json"
            try:
                data = json.loads(out_path.read_text())
            except (FileNotFoundError, json.JSONDecodeError):
                data = {}

        return OSINTResult(
            source="sherlock",
            target=target,
            data=data,
            confidence=0.85 if data else 0.3,
        )
