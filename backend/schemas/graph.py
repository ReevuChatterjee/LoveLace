"""Pydantic schemas for graph-related API responses."""
from pydantic import BaseModel
from typing import List, Optional


class GraphNode(BaseModel):
    """Graph node representing a wallet."""
    id: str
    wallet_id: int
    suspicion_score: float
    role: str
    risk_level: str
    is_seed: bool = False
    hop_distance: Optional[int] = None
    degree: int = 0
    x: Optional[float] = None
    y: Optional[float] = None
    z: Optional[float] = None  # 3D coordinate


class GraphEdge(BaseModel):
    """Graph edge representing a transaction."""
    source: str
    target: str
    amount: float
    timestamp: Optional[int] = None
    risk_score: Optional[float] = None


class GraphSummary(BaseModel):
    """Full graph or subgraph response."""
    nodes: List[GraphNode]
    edges: List[GraphEdge]
    total_nodes: int
    total_edges: int
    total_nodes_available: int = 0  # Total before max_nodes limit
    total_edges_available: int = 0  # Total before max_edges limit
    filtered: bool = False


class FullGraphMetadata(BaseModel):
    """Metadata about the full graph."""
    total_wallets: int
    total_edges: int
    illicit_seeds: int
    risk_distribution: dict
    suspicion_score_stats: dict
