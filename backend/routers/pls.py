"""
PLS (Predictive Laundering Simulator) API Router
Endpoints for predictive intelligence features
"""
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from services.data_loader import data_loader

router = APIRouter(prefix="/api/pls", tags=["pls"])


# Pydantic models for request/response
class PredictionResponse(BaseModel):
    predictions: Dict[str, List[Dict]]
    strategy: Dict[str, Any]
    time_to_next: Dict[str, Any]


class InterventionRequest(BaseModel):
    wallet_id: int
    action: str  # "freeze" | "blacklist" | "fee_increase"
    target_wallets: Optional[List[int]] = []


class InterventionResponse(BaseModel):
    original_paths: List[List[int]]
    alternative_paths: List[List[int]]
    risk_redistribution: Dict[int, Dict[str, Any]]


class ExplainResponse(BaseModel):
    top_features: List[Dict]
    similar_clusters: List[Dict]
    evidence: str


@router.get("/predict/{wallet_id}", response_model=PredictionResponse)
async def predict_next_hops(
    wallet_id: int,
    max_hops: int = Query(3, ge=1, le=3, description="Maximum hop distance (1-3)")
):
    """
    Predict future money laundering actions for a wallet.
    
    Returns:
        - Next-hop predictions (1, 2, 3 hops)
        - Strategy classification
        - Time-to-event estimation
    """
    try:
        # Ensure PLS engine exists
        if not hasattr(data_loader, 'pls_engine') or data_loader.pls_engine is None:
            # Initialize PLS engine on first use
            from services.pls_engine import PLSEngine
            data_loader.pls_engine = PLSEngine(
                graph=data_loader.graph,
                wallet_features=data_loader.wallet_features,
                transaction_timeline=data_loader.timeline_df
            )
        
        pls = data_loader.pls_engine
        
        # Get predictions
        predictions = pls.predict_next_hops(wallet_id, max_hops=max_hops)
        strategy = pls.classify_strategy(wallet_id)
        time_to_next = pls.estimate_time_to_next_event(wallet_id)
        
        return PredictionResponse(
            predictions=predictions,
            strategy=strategy,
            time_to_next=time_to_next
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Prediction failed: {str(e)}")


@router.post("/simulate", response_model=InterventionResponse)
async def simulate_intervention(request: InterventionRequest):
    """
    Simulate what-if intervention scenarios.
    
    Args:
        wallet_id: Target wallet
        action: freeze | blacklist | fee_increase
        target_wallets: Additional wallets to block/affect
    
    Returns:
        Original vs alternative paths and risk redistribution
    """
    try:
        # Initialize PLS if needed
        if not hasattr(data_loader, 'pls_engine') or data_loader.pls_engine is None:
            from services.pls_engine import PLSEngine
            data_loader.pls_engine = PLSEngine(
                graph=data_loader.graph,
                wallet_features=data_loader.wallet_features
            )
        
        pls = data_loader.pls_engine
        
        # Run simulation
        result = pls.simulate_intervention(
            wallet_id=request.wallet_id,
            action=request.action,
            target_wallets=request.target_wallets
        )
        
        return InterventionResponse(**result)
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Simulation failed: {str(e)}")


@router.get("/explain/{wallet_id}", response_model=ExplainResponse)
async def explain_prediction(wallet_id: int):
    """
    Explain why certain predictions were made.
    
    Returns:
        - Top contributing features
        - Similar historical clusters
        - Human-readable evidence
    """
    try:
        # Initialize PLS if needed
        if not hasattr(data_loader, 'pls_engine') or data_loader.pls_engine is None:
            from services.pls_engine import PLSEngine
            data_loader.pls_engine = PLSEngine(
                graph=data_loader.graph,
                wallet_features=data_loader.wallet_features
            )
        
        pls = data_loader.pls_engine
        
        # Get explanation
        explanation = pls.explain_prediction(wallet_id)
        
        return ExplainResponse(**explanation)
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Explanation failed: {str(e)}")


@router.get("/strategy/{wallet_id}")
async def get_strategy_only(wallet_id: int):
    """Quick endpoint to get just strategy classification."""
    try:
        if not hasattr(data_loader, 'pls_engine') or data_loader.pls_engine is None:
            from services.pls_engine import PLSEngine
            data_loader.pls_engine = PLSEngine(
                graph=data_loader.graph,
                wallet_features=data_loader.wallet_features
            )
        
        pls = data_loader.pls_engine
        strategy = pls.classify_strategy(wallet_id)
        
        return strategy
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
