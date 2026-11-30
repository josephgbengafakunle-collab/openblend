# Copyright (c) 2026 OpenBlend contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""In-memory job bookkeeping for generation requests."""

from __future__ import annotations

import threading
import time
import uuid
from dataclasses import dataclass, field
from typing import Any


@dataclass
class Job:
    id: str
    kind: str
    status: str = "queued"
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)
    request: dict[str, Any] = field(default_factory=dict)
    result: dict[str, Any] | None = None
    error: str | None = None

    def public(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "kind": self.kind,
            "status": self.status,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "result": self.result,
            "error": self.error,
        }


class JobStore:
    def __init__(self) -> None:
        self._jobs: dict[str, Job] = {}
        self._order: list[str] = []
        self._lock = threading.Lock()
        self._limit = 500

    def create(self, kind: str, request: dict[str, Any]) -> Job:
        with self._lock:
            job = Job(id=f"job_{uuid.uuid4().hex[:12]}", kind=kind, request=request)
            self._jobs[job.id] = job
            self._order.append(job.id)
            while len(self._order) > self._limit:
                stale = self._order.pop(0)
                self._jobs.pop(stale, None)
            return job

    def update(self, job: Job, **changes: Any) -> Job:
        with self._lock:
            for key, value in changes.items():
                setattr(job, key, value)
            job.updated_at = time.time()
            return job

    def get(self, job_id: str) -> Job | None:
        with self._lock:
            return self._jobs.get(job_id)

    def list(self, limit: int) -> list[Job]:
        with self._lock:
            ids = self._order[-limit:]
            return [self._jobs[i] for i in ids if i in self._jobs]
