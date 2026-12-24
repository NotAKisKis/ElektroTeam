import os

import httpx
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import ValidationError

from app.services.auth import require_staff
from event_contract import StatisticsReport

router = APIRouter(tags=["statistics"])


@router.get(
    "/api/admin/statistics",
    response_model=StatisticsReport,
    dependencies=[Depends(require_staff)],
)
def get_statistics(response: Response):
    url = os.getenv("STATISTICS_URL", "http://127.0.0.1:8001")
    try:
        result = httpx.get(
            f"{url.rstrip('/')}/statistics", timeout=3.0, trust_env=False
        )
        result.raise_for_status()
        report = StatisticsReport.model_validate_json(result.content)
    except (httpx.HTTPError, ValidationError) as exc:
        raise HTTPException(503, "Statistics service unavailable") from exc
    response.headers["Cache-Control"] = "no-store"
    return report
