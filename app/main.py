from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import __version__
from .database import Base, engine, get_db
from .models import Target
from .routers import metrics, targets
from .schemas import HealthOut


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="PulseWatch API",
    description=(
        "Uptime and latency monitoring API. Register HTTP targets, run checks on demand "
        "or from the worker, and read uptime and latency history."
    ),
    version=__version__,
    lifespan=lifespan,
)

app.include_router(targets.router)
app.include_router(metrics.router)


@app.get("/health", response_model=HealthOut, tags=["health"])
def health(db: Session = Depends(get_db)) -> HealthOut:
    total = db.scalar(select(func.count(Target.id))) or 0
    return HealthOut(status="ok", version=__version__, targets=int(total))
