"""Pydantic schemas for system status."""
from pydantic import BaseModel
from typing import Dict


class SystemStatus(BaseModel):
    """System status information."""
    data_source_status: str
    graph_nodes: int
    graph_edges: int
    last_analysis_timestamp: str
    processing_latency_ms: float
    models_loaded: bool
