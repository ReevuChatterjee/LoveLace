"""Analytics router - pattern detection and time series."""
from fastapi import APIRouter, HTTPException
from schemas.analytics import PatternAnalytics, TimeSeriesData, PatternDetection, TopWallet, TimeSeriesPoint
from services.data_loader import data_loader
from services.explainability import get_pattern_descriptions

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("/patterns", response_model=PatternAnalytics)
async def get_pattern_analytics():
    """Get pattern detection analytics."""
    try:
        # Detect patterns across wallets
        pattern_counts = {
            "fan_out": 0,
            "fan_in": 0,
            "peeling_chain": 0,
            "cycle": 0,
            "mixer_bound": 0,
            "exchange_exit": 0
        }
        
        # Count patterns in high-risk wallets
        high_risk = data_loader.get_high_risk_wallets(min_score=60, limit=1000)
        
        from services.graph_utils import (
            detect_fan_out_pattern, 
            detect_fan_in_pattern, 
            detect_peeling_chain, 
            detect_cycle,
            detect_mixer_bound,
            detect_exchange_exit
        )
        
        for wallet in high_risk:
            wid = wallet["wallet_id"]
            if detect_fan_out_pattern(data_loader.graph, wid):
                pattern_counts["fan_out"] += 1
            if detect_fan_in_pattern(data_loader.graph, wid):
                pattern_counts["fan_in"] += 1
            if detect_peeling_chain(data_loader.graph, wid):
                pattern_counts["peeling_chain"] += 1
            if detect_cycle(data_loader.graph, wid):
                pattern_counts["cycle"] += 1
            if detect_mixer_bound(data_loader.graph, wid):
                pattern_counts["mixer_bound"] += 1
            if detect_exchange_exit(data_loader.graph, wid):
                pattern_counts["exchange_exit"] += 1
        
        # Build pattern detections
        descriptions = get_pattern_descriptions()
        detected_patterns = []
        
        for pattern_name, count in pattern_counts.items():
            if count > 0:
                detected_patterns.append(PatternDetection(
                    pattern_name=pattern_name,
                    description=descriptions.get(pattern_name, "Unknown pattern"),
                    confidence=min(95.0, 60.0 + (count / 10)),
                    wallet_count=count
                ))
        
        # Get top aggregators and mules
        top_aggregators = []
        top_mules = []
        
        for wallet in high_risk[:20]:
            if wallet["role"] == "Aggregator":
                top_aggregators.append(TopWallet(
                    wallet_id=wallet["wallet_id"],
                    suspicion_score=wallet["suspicion_score"],
                    role=wallet["role"],
                    metric_value=float(wallet["fan_in"])
                ))
            elif wallet["role"] == "Mule":
                top_mules.append(TopWallet(
                    wallet_id=wallet["wallet_id"],
                    suspicion_score=wallet["suspicion_score"],
                    role=wallet["role"],
                    metric_value=float(wallet["fan_in"] + wallet["fan_out"])
                ))
        
        return PatternAnalytics(
            detected_patterns=detected_patterns,
            top_aggregators=top_aggregators[:10],
            top_mules=top_mules[:10],
            max_laundering_depth=8  # Placeholder
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/time", response_model=TimeSeriesData)
async def get_time_series():
    """Get time series analytics."""
    try:
        # Aggregate transactions by timestep
        if data_loader.timeline_df is not None:
            timeline = data_loader.timeline_df.groupby('timestep').agg({
                'risk_score': 'mean',
                'txId': 'count'
            }).reset_index()
            
            transaction_volume = [
                TimeSeriesPoint(
                    timestamp=int(row['timestep']),
                    value=float(row['txId']),
                    label=f"Timestep {int(row['timestep'])}"
                )
                for _, row in timeline.head(50).iterrows()
            ]
            
            risk_evolution = [
                TimeSeriesPoint(
                    timestamp=int(row['timestep']),
                    value=float(row['risk_score']),
                    label=f"Avg Risk"
                )
                for _, row in timeline.head(50).iterrows()
            ]
            
            # Detect burst events (high transaction count)
            burst_threshold = timeline['txId'].mean() + timeline['txId'].std()
            bursts = timeline[timeline['txId'] > burst_threshold]
            
            burst_events = [
                TimeSeriesPoint(
                    timestamp=int(row['timestep']),
                    value=float(row['txId']),
                    label="Burst"
                )
                for _, row in bursts.head(20).iterrows()
            ]
        else:
            transaction_volume = []
            risk_evolution = []
            burst_events = []
        
        return TimeSeriesData(
            transaction_volume=transaction_volume,
            risk_evolution=risk_evolution,
            burst_events=burst_events
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
