"""Pydantic schemas for wallet-related API responses."""
from pydantic import BaseModel
from typing import List, Optional, Dict, Any


class WalletIntelligence(BaseModel):
    """Full wallet intelligence details."""
    wallet_id: int
    suspicion_score: float
    risk_level: str
    role: str
    hop_distance: int
    total_inflow: float
    total_outflow: float
    fan_in: int
    fan_out: int
    timestep: int
    centrality: float


class FeatureContribution(BaseModel):
    """Individual feature contribution to suspicion score."""
    feature: str
    contribution: float
    value: str


class WalletExplanation(BaseModel):
    """Explainability response for a wallet."""
    explanation: str
    risk_level: str
    suspicion_score: float
    feature_contributions: List[FeatureContribution]
    detected_patterns: List[str]
    confidence: str


class WalletPath(BaseModel):
    """Laundering path trace."""
    paths: List[List[int]]
    direction: str
    max_depth: int


class WalletFlagRequest(BaseModel):
    """Request to flag a wallet."""
    reason: Optional[str] = None
    flagged_by: Optional[str] = "system"
