"""Pydantic schemas for analytics API responses."""
from pydantic import BaseModel
from typing import List, Dict, Any


class PatternDetection(BaseModel):
    """Detected laundering pattern."""
    pattern_name: str
    description: str
    confidence: float
    wallet_count: int


class TopWallet(BaseModel):
    """Top wallet in a category."""
    wallet_id: int
    suspicion_score: float
    role: str
    metric_value: float


class PatternAnalytics(BaseModel):
    """Pattern detection analytics."""
    detected_patterns: List[PatternDetection]
    top_aggregators: List[TopWallet]
    top_mules: List[TopWallet]
    max_laundering_depth: int


class TimeSeriesPoint(BaseModel):
    """Single point in time series."""
    timestamp: int
    value: float
    label: str = ""


class TimeSeriesData(BaseModel):
    """Time series analytics data."""
    transaction_volume: List[TimeSeriesPoint]
    risk_evolution: List[TimeSeriesPoint]
    burst_events: List[TimeSeriesPoint]


class OverviewMetrics(BaseModel):
    """Global overview metrics."""
    total_wallets: int
    total_transactions: int
    illicit_seeds: int
    suspicious_wallets: int
    high_risk_paths: int
    avg_hop_distance: float
