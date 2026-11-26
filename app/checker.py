import time

import httpx
from prometheus_client import Counter, Gauge
from sqlalchemy.orm import Session

from .models import Check, Target

CHECKS_TOTAL = Counter(
    "pulsewatch_checks_total", "Total number of checks executed", ["target", "result"]
)
CHECK_LATENCY = Gauge(
    "pulsewatch_check_latency_ms", "Latency of the last check in milliseconds", ["target"]
)
TARGET_UP = Gauge("pulsewatch_target_up", "1 if the last check succeeded, else 0", ["target"])


async def execute_check(
    target: Target, db: Session, client: httpx.AsyncClient | None = None
) -> Check:
    """Perform one HTTP check against a target and store the result."""
    started = time.perf_counter()
    status_code: int | None = None
    error: str | None = None
    ok = False

    try:
        if client is None:
            async with httpx.AsyncClient() as http:
                response = await http.get(
                    target.url, timeout=target.timeout_seconds, follow_redirects=True
                )
        else:
            response = await client.get(
                target.url, timeout=target.timeout_seconds, follow_redirects=True
            )
        status_code = response.status_code
        ok = status_code == target.expected_status
        if not ok:
            error = f"unexpected status {status_code} (expected {target.expected_status})"
    except Exception as exc:  # noqa: BLE001 - any network failure means the check failed
        error = f"{type(exc).__name__}: {exc}"[:300]

    latency_ms = round((time.perf_counter() - started) * 1000, 2)
    check = Check(
        target_id=target.id,
        status_code=status_code,
        latency_ms=latency_ms,
        ok=ok,
        error=error,
    )
    db.add(check)
    db.commit()
    db.refresh(check)

    CHECKS_TOTAL.labels(target=target.name, result="ok" if ok else "fail").inc()
    CHECK_LATENCY.labels(target=target.name).set(latency_ms)
    TARGET_UP.labels(target=target.name).set(1 if ok else 0)
    return check
