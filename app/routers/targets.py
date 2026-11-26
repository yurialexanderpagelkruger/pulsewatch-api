from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import case, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..checker import execute_check
from ..database import get_db
from ..models import Check, Target
from ..schemas import CheckOut, TargetCreate, TargetOut, TargetUpdate, UptimeOut
from ..security import require_api_key

router = APIRouter(prefix="/targets", tags=["targets"], dependencies=[Depends(require_api_key)])


def _get_target(db: Session, target_id: int) -> Target:
    target = db.get(Target, target_id)
    if target is None:
        raise HTTPException(status_code=404, detail="Target not found")
    return target


@router.post("", response_model=TargetOut, status_code=status.HTTP_201_CREATED)
def create_target(payload: TargetCreate, db: Session = Depends(get_db)) -> Target:
    target = Target(**payload.model_dump(mode="json"))
    db.add(target)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="A target with that name already exists")
    db.refresh(target)
    return target


@router.get("", response_model=list[TargetOut])
def list_targets(
    enabled: bool | None = Query(default=None), db: Session = Depends(get_db)
) -> list[Target]:
    stmt = select(Target).order_by(Target.id)
    if enabled is not None:
        stmt = stmt.where(Target.enabled == enabled)
    return list(db.scalars(stmt))


@router.get("/{target_id}", response_model=TargetOut)
def get_target(target_id: int, db: Session = Depends(get_db)) -> Target:
    return _get_target(db, target_id)


@router.patch("/{target_id}", response_model=TargetOut)
def update_target(
    target_id: int, payload: TargetUpdate, db: Session = Depends(get_db)
) -> Target:
    target = _get_target(db, target_id)
    for field, value in payload.model_dump(exclude_unset=True, mode="json").items():
        setattr(target, field, value)
    db.commit()
    db.refresh(target)
    return target


@router.delete("/{target_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_target(target_id: int, db: Session = Depends(get_db)) -> None:
    target = _get_target(db, target_id)
    db.delete(target)
    db.commit()


@router.post("/{target_id}/check", response_model=CheckOut)
async def run_check(target_id: int, db: Session = Depends(get_db)) -> Check:
    target = _get_target(db, target_id)
    return await execute_check(target, db)


@router.get("/{target_id}/checks", response_model=list[CheckOut])
def list_checks(
    target_id: int,
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> list[Check]:
    _get_target(db, target_id)
    stmt = (
        select(Check)
        .where(Check.target_id == target_id)
        .order_by(Check.checked_at.desc())
        .limit(limit)
    )
    return list(db.scalars(stmt))


@router.get("/{target_id}/uptime", response_model=UptimeOut)
def get_uptime(target_id: int, db: Session = Depends(get_db)) -> UptimeOut:
    _get_target(db, target_id)
    total, ok_count, avg_latency = db.execute(
        select(
            func.count(Check.id),
            func.sum(case((Check.ok.is_(True), 1), else_=0)),
            func.avg(Check.latency_ms),
        ).where(Check.target_id == target_id)
    ).one()
    total = int(total or 0)
    ok_count = int(ok_count or 0)
    return UptimeOut(
        target_id=target_id,
        checks=total,
        ok_count=ok_count,
        uptime_percentage=round((ok_count / total) * 100, 2) if total else 0.0,
        avg_latency_ms=round(float(avg_latency or 0.0), 2),
    )
