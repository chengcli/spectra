"""Run-progress reporting helpers."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def utc_now_iso() -> str:
    """Return the current UTC time in ISO-8601 format."""
    return datetime.now(timezone.utc).isoformat()


@dataclass
class ProgressTracker:
    """Persist run progress to a JSON file."""

    path: Path
    payload: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def update(self, **fields: Any) -> None:
        """Merge fields into the payload and write them to disk."""
        self.payload.update(fields)
        self.payload["updated_at"] = utc_now_iso()
        self.path.write_text(json.dumps(self.payload, indent=2, sort_keys=True), encoding="utf-8")

    def start(self, output_path: Path) -> None:
        """Initialize the progress file for a new run."""
        self.update(
            status="running",
            output_path=str(output_path),
            started_at=utc_now_iso(),
            stage="starting",
            stage_progress=0.0,
        )

    def complete(self) -> None:
        """Mark the run as completed."""
        self.update(status="completed", stage="done", stage_progress=1.0, completed_at=utc_now_iso())

    def fail(self, message: str) -> None:
        """Mark the run as failed."""
        self.update(status="failed", error=message)


def read_progress(path: Path) -> dict[str, Any]:
    """Read a progress JSON file from disk."""
    return json.loads(path.read_text(encoding="utf-8"))
