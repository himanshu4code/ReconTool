import asyncio
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass
class OSINTResult:
    source: str
    target: str
    data: dict[str, Any]
    timestamp: datetime = field(default_factory=datetime.utcnow)
    confidence: float = 1.0


class OSINTModule(ABC):
    """Base class for passive/semi-active OSINT collectors.

    Every module self-throttles via `_throttle()` before making outbound
    calls, so a bad target list can't hammer third-party services.
    """

    def __init__(self, name: str, rate_limit_per_min: int = 30):
        self.name = name
        self.rate_limit = rate_limit_per_min
        self._last_call = 0.0

    @abstractmethod
    async def run(self, target: str) -> OSINTResult: ...

    async def _throttle(self) -> None:
        elapsed = time.time() - self._last_call
        min_interval = 60.0 / self.rate_limit
        if elapsed < min_interval:
            await asyncio.sleep(min_interval - elapsed)
        self._last_call = time.time()
