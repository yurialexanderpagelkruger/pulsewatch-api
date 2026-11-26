from fastapi import APIRouter, Depends, Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from ..security import require_api_key

router = APIRouter(tags=["metrics"])


@router.get("/metrics", dependencies=[Depends(require_api_key)], include_in_schema=False)
def metrics() -> Response:
    """Prometheus exposition endpoint."""
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)
