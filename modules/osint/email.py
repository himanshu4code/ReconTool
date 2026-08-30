import asyncio

from modules.osint.base import OSINTModule, OSINTResult


class EmailOSINT(OSINTModule):
    """Wraps the `holehe` CLI to check which platforms an email is registered on.

    Requires `holehe` to be installed and on PATH.
    """

    def __init__(self):
        super().__init__("email_enum", rate_limit_per_min=10)

    async def run(self, target: str) -> OSINTResult:
        await self._throttle()
        proc = await asyncio.create_subprocess_exec(
            "holehe",
            target,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, _ = await proc.communicate()
        output = stdout.decode("utf-8", errors="replace")

        platforms = [
            line.replace("[+]", "").strip()
            for line in output.splitlines()
            if "[+]" in line
        ]

        return OSINTResult(
            source="holehe",
            target=target,
            data={"registered_platforms": platforms},
            confidence=0.7,
        )
