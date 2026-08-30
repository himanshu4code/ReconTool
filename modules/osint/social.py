import httpx

from modules.osint.base import OSINTModule, OSINTResult

# Public profile URL patterns. This is a passive existence check only —
# unauthenticated GET requests against public pages/APIs. No login, no
# authenticated session, no posting or messaging.
_PLATFORM_PATTERNS = {
    "github": "https://github.com/{u}",
    "gitlab": "https://gitlab.com/{u}",
    "reddit": "https://www.reddit.com/user/{u}/about.json",
    "hackernews": "https://hacker-news.firebaseio.com/v0/user/{u}.json",
    "keybase": "https://keybase.io/{u}",
}


class SocialOSINT(OSINTModule):
    """Checks which platforms have a public profile matching a username."""

    def __init__(self):
        super().__init__("social_footprint", rate_limit_per_min=30)

    async def run(self, target: str) -> OSINTResult:
        await self._throttle()
        found: dict[str, str] = {}
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
            for platform, pattern in _PLATFORM_PATTERNS.items():
                url = pattern.format(u=target)
                try:
                    resp = await client.get(
                        url, headers={"User-Agent": "profiler-toolkit-osint/1.0"}
                    )
                except httpx.HTTPError:
                    continue
                if resp.status_code == 200:
                    found[platform] = url

        return OSINTResult(
            source="social_footprint",
            target=target,
            data={"profiles_found": found},
            confidence=0.6 if found else 0.2,
        )
