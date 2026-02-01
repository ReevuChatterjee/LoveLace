
@router.get("/wallet/{wallet_id}")
async def get_wallet_details(wallet_id: int):
    """Get detailed intelligence for a specific wallet."""
    if wallet_id not in data_loader.wallet_features:
        raise HTTPException(status_code=404, detail="Wallet not found")
        
    features = data_loader.wallet_features[wallet_id]
    
    # Calculate network metrics
    fan_in = 0
    fan_out = 0
    if wallet_id in data_loader.graph:
        fan_in = data_loader.graph.in_degree(wallet_id)
        fan_out = data_loader.graph.out_degree(wallet_id)
    
    # Get neighbors sample (up to 5 in, 5 out)
    predecessors = []
    successors = []
    if wallet_id in data_loader.graph:
        try:
            for pred in list(data_loader.graph.predecessors(wallet_id))[:5]:
                pred_feat = data_loader.wallet_features.get(pred, {})
                predecessors.append({
                    "id": pred, 
                    "score": pred_feat.get("suspicion_score", 0),
                    "role": pred_feat.get("role", "unknown")
                })
            
            for succ in list(data_loader.graph.successors(wallet_id))[:5]:
                succ_feat = data_loader.wallet_features.get(succ, {})
                successors.append({
                    "id": succ,
                    "score": succ_feat.get("suspicion_score", 0),
                    "role": succ_feat.get("role", "unknown")
                })
        except:
            pass # Handle directed/undirected issues safely

    return {
        "id": wallet_id,
        "suspicion_score": features.get("suspicion_score", 0),
        "risk_level": features.get("risk_level", "UNKNOWN"),
        "role": features.get("role", "unknown"),
        "hop_distance": features.get("hop_distance"),
        "fan_in": fan_in,
        "fan_out": fan_out,
        "is_seed": features.get("is_illicit_seed", False),
        "predecessors": predecessors,
        "successors": successors
    }
