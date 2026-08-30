import asyncio

import dns.resolver
import whois

from modules.osint.base import OSINTModule, OSINTResult

_RECORD_TYPES = ["A", "MX", "TXT", "NS", "CNAME"]


class DomainOSINT(OSINTModule):
    """WHOIS + DNS enumeration for a domain."""

    def __init__(self):
        super().__init__("domain_enum", rate_limit_per_min=20)

    async def run(self, target: str) -> OSINTResult:
        await self._throttle()
        loop = asyncio.get_event_loop()
        w = await loop.run_in_executor(None, whois.whois, target)

        resolver = dns.resolver.Resolver()
        records: dict[str, list[str]] = {}
        for rtype in _RECORD_TYPES:
            try:
                answers = await loop.run_in_executor(
                    None, resolver.resolve, target, rtype
                )
                records[rtype] = [str(r) for r in answers]
            except Exception:
                records[rtype] = []

        return OSINTResult(
            source="domain_whois_dns",
            target=target,
            data={
                "whois": {
                    "registrar": w.get("registrar"),
                    "creation_date": str(w.get("creation_date")),
                    "name_servers": w.get("name_servers"),
                },
                "dns": records,
            },
            confidence=0.9,
        )
