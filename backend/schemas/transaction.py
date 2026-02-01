"""Pydantic schemas for transaction API responses."""
from pydantic import BaseModel
from typing import List, Optional


class Transaction(BaseModel):
    """Transaction details."""
    tx_id: int
    source_wallet: Optional[int] = None
    dest_wallet: Optional[int] = None
    amount: Optional[float] = None
    timestamp: Optional[int] = None
    timestep: int
    risk_score: float
    risk_accuracy: Optional[float] = None  # Confidence/accuracy of risk prediction
    pattern_tag: Optional[str] = None
    time_delay: Optional[float] = None
    fan_out_count: Optional[int] = None


class TransactionList(BaseModel):
    """Paginated transaction list."""
    transactions: List[Transaction]
    total: int
    page: int
    page_size: int
    has_more: bool
