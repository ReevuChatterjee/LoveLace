"""Overview router - global metrics."""
from fastapi import APIRouter, HTTPException
from schemas.analytics import OverviewMetrics
from services.data_loader import data_loader

router = APIRouter(prefix="/api/overview", tags=["overview"])


@router.get("", response_model=OverviewMetrics)
async def get_overview():
    """Get global overview metrics."""
    try:
        metrics = data_loader.get_overview_metrics()
        return OverviewMetrics(**metrics)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
