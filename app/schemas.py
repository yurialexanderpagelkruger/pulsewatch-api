from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class TargetCreate(BaseModel):
    name: str = Field(min_length=2, max_length=80, examples=["api-status"])
    url: HttpUrl = Field(examples=["https://example.com/health"])
    interval_seconds: int = Field(default=60, ge=10, le=86400)
    timeout_seconds: float = Field(default=5.0, gt=0, le=60)
    expected_status: int = Field(default=200, ge=100, le=599)
    enabled: bool = True


class TargetUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=80)
    url: HttpUrl | None = None
    interval_seconds: int | None = Field(default=None, ge=10, le=86400)
    timeout_seconds: float | None = Field(default=None, gt=0, le=60)
    expected_status: int | None = Field(default=None, ge=100, le=599)
    enabled: bool | None = None


class TargetOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    url: str
    interval_seconds: int
    timeout_seconds: float
    expected_status: int
    enabled: bool
    created_at: datetime


class CheckOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    target_id: int
    status_code: int | None
    latency_ms: float
    ok: bool
    error: str | None
    checked_at: datetime


class UptimeOut(BaseModel):
    target_id: int
    checks: int
    ok_count: int
    uptime_percentage: float
    avg_latency_ms: float


class HealthOut(BaseModel):
    status: str
    version: str
    targets: int
