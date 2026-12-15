from __future__ import annotations

import asyncio
import json
import logging
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


@dataclass(slots=True)
class InstitutionalArchive:
    storage_path: Path = field(
        default_factory=lambda: Path(__file__).resolve().parent.parent / "data" / "institutional_archive.json"
    )
    snapshot: dict[str, Any] = field(default_factory=dict)
    last_refresh: datetime | None = None
    _lock: asyncio.Lock = field(default_factory=asyncio.Lock, init=False, repr=False)

    async def refresh_once(self) -> dict[str, Any]:
        async with self._lock:
            self.storage_path.parent.mkdir(parents=True, exist_ok=True)
            payload = {
                "timestamp": datetime.now(tz=UTC).isoformat(),
                "fii_net": None,
                "dii_net": None,
                "pcr_archive": [],
                "notes": [
                    "Placeholder institutional archive. Wire your preferred NSE/FII/DII source here.",
                    "The file is kept so the dashboard has a stable historical analytics contract.",
                ],
            }
            self.snapshot = payload
            self.last_refresh = datetime.now(tz=UTC)
            self.storage_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
            return payload

    async def run_daily(self, interval_seconds: int = 24 * 60 * 60) -> None:
        while True:
            try:
                await self.refresh_once()
            except Exception as exc:  # pragma: no cover - background safety
                logger.exception("Institutional archive refresh failed: %s", exc)
            await asyncio.sleep(interval_seconds)

    def get_snapshot(self) -> dict[str, Any]:
        return self.snapshot


institutional_archive = InstitutionalArchive()

