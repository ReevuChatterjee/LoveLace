"""
Rule-based explainability engine for wallet suspicion scores.
NO LLM-generated text - purely deterministic feature-based explanations.
"""
from typing import Dict, List, Any


def generate_explanation(wallet_features: Dict[str, Any], patterns: Dict[str, bool] = None) -> Dict[str, Any]:
    """
    Generate human-readable explanation for why a wallet is suspicious.
    
    Args:
        wallet_features: Dictionary of wallet features
        patterns: Dictionary of detected patterns (fan_out, fan_in, peeling_chain)
        
    Returns:
        Explanation dict with text and feature contributions
    """
    if patterns is None:
        patterns = {}
    
    suspicion_score = wallet_features.get("suspicion_score", 0)
    role = wallet_features.get("role", "Unknown")
    fan_in = wallet_features.get("fan_in", 0)
    fan_out = wallet_features.get("fan_out", 0)
    hop_distance = wallet_features.get("hop_distance", 0)
    risk_level = wallet_features.get("risk_level", "Low")
    
    # Build explanation text
    reasons = []
    feature_contributions = []
    
    # 1. Suspicion score contribution
    if suspicion_score >= 70:
        reasons.append(f"has a very high ML-predicted suspicion score of {suspicion_score:.1f}/100")
        feature_contributions.append({
            "feature": "ML Suspicion Score",
            "contribution": 35,
            "value": f"{suspicion_score:.1f}/100"
        })
    elif suspicion_score >= 40:
        reasons.append(f"has an elevated suspicion score of {suspicion_score:.1f}/100")
        feature_contributions.append({
            "feature": "ML Suspicion Score",
            "contribution": 25,
            "value": f"{suspicion_score:.1f}/100"
        })
    
    # 2. Proximity to illicit seeds
    if hop_distance > 0 and hop_distance <= 3:
        reasons.append(f"is only {hop_distance} hops away from a known illicit seed wallet")
        contribution = max(0, 30 - (hop_distance * 8))
        feature_contributions.append({
            "feature": "Proximity to Illicit Source",
            "contribution": contribution,
            "value": f"{hop_distance} hops"
        })
    
    # 3. Pattern-based reasoning
    if patterns.get("fan_out", False):
        reasons.append(f"exhibits rapid fan-out behavior, distributing funds to {fan_out} different wallets (typical money laundering splitting pattern)")
        feature_contributions.append({
            "feature": "Fan-Out Pattern",
            "contribution": 20,
            "value": f"{fan_out} recipients"
        })
    
    if patterns.get("fan_in", False):
        reasons.append(f"aggregates funds from {fan_in} different sources (typical collection point)")
        feature_contributions.append({
            "feature": "Fan-In Pattern",
            "contribution": 18,
            "value": f"{fan_in} sources"
        })
    
    if patterns.get("peeling_chain", False):
        reasons.append("participates in a peeling chain (sequential layering technique)")
        feature_contributions.append({
            "feature": "Peeling Chain Pattern",
            "contribution": 15,
            "value": "Detected"
        })
    
    # 4. Role-based reasoning
    if role == "Mule":
        reasons.append("acts as a potential mule wallet (balanced incoming and outgoing transactions)")
        feature_contributions.append({
            "feature": "Mule Behavior",
            "contribution": 12,
            "value": "Detected"
        })
    elif role == "Aggregator":
        reasons.append("functions as an aggregator (collecting funds from multiple sources)")
        feature_contributions.append({
            "feature": "Aggregator Role",
            "contribution": 15,
            "value": "Confirmed"
        })
    
    # 5. Transaction volume concerns
    total_connections = fan_in + fan_out
    if total_connections > 20:
        reasons.append(f"has an unusually high number of connections ({total_connections} total transactions)")
        feature_contributions.append({
            "feature": "High Transaction Volume",
            "contribution": 10,
            "value": f"{total_connections} connections"
        })
    
    # Construct final explanation text
    if not reasons:
        explanation_text = f"This wallet has a {risk_level.lower()} risk level with a suspicion score of {suspicion_score:.1f}/100. No significant laundering patterns detected."
    else:
        explanation_text = f"This wallet is flagged as {risk_level.upper()} RISK because it " + ", and ".join(reasons) + "."
    
    # Normalize contributions to sum to 100
    total_contrib = sum(f["contribution"] for f in feature_contributions)
    if total_contrib > 0:
        for f in feature_contributions:
            f["contribution"] = round((f["contribution"] / total_contrib) * 100, 1)
    
    return {
        "explanation": explanation_text,
        "risk_level": risk_level,
        "suspicion_score": suspicion_score,
        "feature_contributions": feature_contributions,
        "detected_patterns": [k for k, v in patterns.items() if v],
        "confidence": "High" if suspicion_score >= 70 else "Medium" if suspicion_score >= 40 else "Low"
    }


def get_pattern_descriptions() -> Dict[str, str]:
    """Return human-readable descriptions of laundering patterns."""
    return {
        "fan_out": "Rapid distribution of funds to multiple wallets (splitting/layering)",
        "fan_in": "Aggregation of funds from multiple sources (collection point)",
        "peeling_chain": "Sequential transfers with gradual amount reduction (peeling)",
        "cycle": "Circular transaction pattern (obfuscation technique)",
        "mixer_bound": "High-volume distribution to mixing services (obfuscation)",
        "exchange_exit": "Final destination wallets at exchanges (cash-out point)",
        "rapid_movement": "High-frequency transactions in short time window (structuring)"
    }

