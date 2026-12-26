from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any


@dataclass
class AuditEntry:
    index: int
    timestamp: str
    run_id: str
    event_type: str
    actor: str
    payload: dict[str, Any]
    prev_hash: str
    entry_hash: str


@dataclass
class HashChainedAuditLog:
    """Append-only SHA-256 hash-chained audit log detecting any tampering."""

    entries: list[AuditEntry] = field(default_factory=list)

    def append(
        self,
        *,
        run_id: str,
        event_type: str,
        actor: str,
        payload: dict[str, Any],
    ) -> AuditEntry:
        prev_hash = self.entries[-1].entry_hash if self.entries else "0" * 64
        ts = datetime.now(UTC).isoformat()
        idx = len(self.entries)
        raw = json.dumps(
            {
                "index": idx,
                "timestamp": ts,
                "run_id": run_id,
                "event_type": event_type,
                "actor": actor,
                "payload": payload,
                "prev_hash": prev_hash,
            },
            sort_keys=True,
        )
        digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
        entry = AuditEntry(
            index=idx,
            timestamp=ts,
            run_id=run_id,
            event_type=event_type,
            actor=actor,
            payload=payload,
            prev_hash=prev_hash,
            entry_hash=digest,
        )
        self.entries.append(entry)
        return entry

    def verify_chain(self) -> tuple[bool, int | None]:
        """Verify every link in the SHA-256 chain; return (valid, first_bad_index)."""
        expected_prev = "0" * 64
        for entry in self.entries:
            if entry.prev_hash != expected_prev:
                return False, entry.index
            raw = json.dumps(
                {
                    "index": entry.index,
                    "timestamp": entry.timestamp,
                    "run_id": entry.run_id,
                    "event_type": entry.event_type,
                    "actor": entry.actor,
                    "payload": entry.payload,
                    "prev_hash": entry.prev_hash,
                },
                sort_keys=True,
            )
            recomputed = hashlib.sha256(raw.encode("utf-8")).hexdigest()
            if recomputed != entry.entry_hash:
                return False, entry.index
            expected_prev = entry.entry_hash
        return True, None
