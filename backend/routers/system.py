"""System router - system status endpoints."""
from fastapi import APIRouter, HTTPException
from schemas.system import SystemStatus
from services.data_loader import data_loader
from datetime import datetime

router = APIRouter(prefix="/api/system", tags=["system"])


@router.get("/status", response_model=SystemStatus)
async def get_system_status():
    """Get system status information."""
    try:
        return SystemStatus(
            data_source_status="online",
            graph_nodes=data_loader.graph.number_of_nodes() if data_loader.graph else 0,
            graph_edges=data_loader.graph.number_of_edges() if data_loader.graph else 0,
            last_analysis_timestamp=datetime.now().isoformat(),
            processing_latency_ms=12.5,
            models_loaded=data_loader.probs is not None
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
