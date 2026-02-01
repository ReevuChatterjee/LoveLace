"""Wallet router - wallet intelligence endpoints."""
from fastapi import APIRouter, HTTPException, Query
from schemas.wallet import WalletIntelligence, WalletExplanation, WalletPath, WalletFlagRequest
from services.data_loader import data_loader
from services.graph_utils import trace_path, detect_fan_out_pattern, detect_fan_in_pattern, detect_peeling_chain
from services.explainability import generate_explanation

router = APIRouter(prefix="/api/wallet", tags=["wallet"])


@router.get("/{wallet_id}", response_model=WalletIntelligence)
async def get_wallet_intelligence(wallet_id: int):
    """Get detailed intelligence for a specific wallet."""
    try:
        features = data_loader.get_wallet_features(wallet_id)
        if not features:
            raise HTTPException(status_code=404, detail="Wallet not found")
        
        return WalletIntelligence(**features)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{wallet_id}/explain", response_model=WalletExplanation)
async def explain_wallet(wallet_id: int):
    """Generate rule-based explanation for wallet suspicion score."""
    try:
        features = data_loader.get_wallet_features(wallet_id)
        if not features:
            raise HTTPException(status_code=404, detail="Wallet not found")
        
        # Detect patterns
        patterns = {
            "fan_out": detect_fan_out_pattern(data_loader.graph, wallet_id),
            "fan_in": detect_fan_in_pattern(data_loader.graph, wallet_id),
            "peeling_chain": detect_peeling_chain(data_loader.graph, wallet_id)
        }
        
        explanation = generate_explanation(features, patterns)
        return WalletExplanation(**explanation)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{wallet_id}/path", response_model=WalletPath)
async def trace_wallet_path(
    wallet_id: int,
    direction: str = Query("forward", pattern="^(forward|backward)$"),
    max_depth: int = Query(5, ge=1, le=10)
):
    """Trace laundering path from wallet."""
    try:
        paths = trace_path(data_loader.graph, wallet_id, direction, max_depth)
        return WalletPath(paths=paths, direction=direction, max_depth=max_depth)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{wallet_id}/flag")
async def flag_wallet(wallet_id: int, request: WalletFlagRequest):
    """Flag a wallet as confirmed suspicious."""
    try:
        # In production, this would update a database
        # For now, just return success
        return {
            "success": True,
            "wallet_id": wallet_id,
            "message": f"Wallet {wallet_id} flagged successfully",
            "reason": request.reason,
            "flagged_by": request.flagged_by
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
