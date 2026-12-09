"""Property record retention decisions and the small Infrai REST client."""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from datetime import date
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


@dataclass(frozen=True)
class PropertyObject:
    kind: str
    object_key: str
    created_on: date
    retention_days: int


def should_expire(item: PropertyObject, today: date) -> bool:
    """Return whether an object has reached its privacy retention boundary."""
    return (today - item.created_on).days >= item.retention_days


class InfraiError(RuntimeError):
    def __init__(self, error: Any, status: int):
        super().__init__(str(error))
        self.error = error
        self.status = status


class InfraiClient:
    def __init__(self, base_url: str = "https://api.infrai.cc"):
        self.base_url = base_url.rstrip("/")
        self.key = os.environ["INFRAI_API_KEY"]

    def _call(self, method: str, path: str, body: dict[str, Any] | None = None) -> Any:
        payload = None if body is None else json.dumps(body).encode()
        for attempt in range(4):
            request = Request(
                self.base_url + path,
                data=payload,
                method=method,
                headers={"Authorization": "Bearer " + self.key, "Content-Type": "application/json"},
            )
            try:
                with urlopen(request, timeout=20) as response:
                    status = response.status
                    envelope = json.loads(response.read())
            except HTTPError as exc:
                status = exc.code
                envelope = json.loads(exc.read())
            except URLError as exc:
                raise InfraiError(str(exc.reason), 503) from exc
            if not envelope.get("ok"):
                if status == 429 and attempt < 3:
                    time.sleep(float(response.headers.get("Retry-After", 2**attempt)) if "response" in locals() else 2**attempt)
                    continue
                raise InfraiError(envelope.get("error"), status)
            return envelope.get("data")
        raise InfraiError("request retries exhausted", 429)

    def ensure_bucket(self, name: str) -> Any:
        return self.infrai.storage.bucket.create({"name": name})

    def configure_lifecycle(self, bucket: str, days: int) -> Any:
        return self.infrai.storage.bucket.set_lifecycle(bucket, {"rules": [{"prefix": "", "expire_days": days}]})

    def schedule_sweep(self, expression: str, task_url: str) -> Any:
        return self.infrai.cron.create({"cron_expr": expression, "task": task_url})

    class infrai:
        class storage:
            class bucket:
                @staticmethod
                def create(body: dict[str, Any]) -> Any:
                    return _active_call("POST", "/v1/storage/bucket/create", body)

                @staticmethod
                def set_lifecycle(bucket: str, body: dict[str, Any]) -> Any:
                    return _active_call("POST", f"/v1/storage/bucket/set_lifecycle/{bucket}", body)

        class cron:
            @staticmethod
            def create(body: dict[str, Any]) -> Any:
                return _active_call("POST", "/v1/cron/create", body)


_active_client: InfraiClient | None = None


def _active_call(method: str, path: str, body: dict[str, Any]) -> Any:
    global _active_client
    if _active_client is None:
        _active_client = InfraiClient()
    return _active_client._call(method, path, body)


def provision(bucket: str, days: int, sweep_url: str) -> dict[str, Any]:
    client = InfraiClient()
    client.ensure_bucket(bucket)
    lifecycle = client.configure_lifecycle(bucket, days)
    cron_job = client.schedule_sweep("0 3 * * *", sweep_url)
    return {"bucket": bucket, "lifecycle": lifecycle, "job_id": cron_job.get("job_id") if isinstance(cron_job, dict) else None}
