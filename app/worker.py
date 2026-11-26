"""Background worker: checks every enabled target on its own interval.

Run it next to the API:

    python -m app.worker

It is intentionally small: one process, one loop, no broker. For a single node
that is enough, and it keeps the operational surface tiny.
"""

import asyncio
import logging
import time

import httpx
from sqlalchemy import select

from .checker import execute_check
from .database import Base, SessionLocal, engine
from .models import Target

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("pulsewatch.worker")


async def tick(client: httpx.AsyncClient, last_run: dict[int, float]) -> None:
    now = time.monotonic()
    with SessionLocal() as db:
        targets = list(db.scalars(select(Target).where(Target.enabled.is_(True))))
        for target in targets:
            due_at = last_run.get(target.id, 0.0) + target.interval_seconds
            if now >= due_at:
                check = await execute_check(target, db, client=client)
                last_run[target.id] = now
                log.info(
                    "target=%s ok=%s status=%s latency_ms=%s",
                    target.name,
                    check.ok,
                    check.status_code,
                    check.latency_ms,
                )


async def main() -> None:
    Base.metadata.create_all(bind=engine)
    last_run: dict[int, float] = {}
    async with httpx.AsyncClient() as client:
        while True:
            try:
                await tick(client, last_run)
            except Exception:  # noqa: BLE001 - the worker must survive a bad cycle
                log.exception("worker cycle failed")
            await asyncio.sleep(5)


if __name__ == "__main__":
    asyncio.run(main())
