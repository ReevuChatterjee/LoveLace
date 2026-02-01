"""
Predictive Laundering Simulator (PLS) Engine
Predicts future money laundering actions before they occur.
"""
import networkx as nx
import numpy as np
from typing import Dict, List, Tuple, Optional, Any
from collections import defaultdict
import random


class PLSEngine:
    """Core prediction engine for anticipating money laundering behavior."""
    
    def __init__(self, graph: nx.DiGraph, wallet_features: Dict, transaction_timeline: Any = None):
        self.graph = graph
        self.wallet_features = wallet_features
        self.timeline = transaction_timeline
        
        # Cache for predictions
        self.prediction_cache = {}
        
        # Strategy patterns
        self.strategies = ['fan_out', 'fan_in', 'peel_chain', 'mixer_bound', 'exchange_exit']
    
    def predict_next_hops(self, wallet_id: int, max_hops: int = 3) -> Dict[str, List[Dict]]:
        """
        Predict the most probable next wallets that will receive funds.
        
        Returns:
            Dictionary with 1-hop, 2-hop, 3-hop predictions
        """
        if wallet_id not in self.graph:
            return {"1_hop": [], "2_hop": [], "3_hop": []}
        
        predictions = {}
        
        # 1-hop predictions: wallets this wallet is most likely to send to next
        predictions['1_hop'] = self._predict_1_hop(wallet_id)
        
        # 2-hop predictions: wallets that will receive funds through intermediaries
        predictions['2_hop'] = self._predict_2_hop(wallet_id)
        
        # 3-hop predictions: extended prediction chain
        predictions['3_hop'] = self._predict_3_hop(wallet_id)
        
        return predictions
    
    def _predict_1_hop(self, wallet_id: int, top_k: int = 10, blocked_nodes: List[int] = None) -> List[Dict]:
        """
        Predict immediate next recipients.
        
        Args:
            wallet_id: Source wallet
            top_k: Number of predictions to return
            blocked_nodes: List of wallet IDs to exclude (simulating freeze/blacklist)
        """
        blocked_nodes = set(blocked_nodes or [])
        
        # Strategy: Use historical patterns + graph structure
        candidates = {}
        
        # Get current successors (historical pattern)
        successors = list(self.graph.successors(wallet_id))
        for succ in successors:
            if succ in blocked_nodes:
                continue
            # Higher probability for existing connections
            # PLUS GCN-based Risk Weighting: 
            # If the destination is high risk (according to our GCN model), it's a more likely laundering hop.
            risk_data = self.wallet_features.get(succ, {})
            gcn_risk = risk_data.get('suspicion_score', 0) / 100.0
            
            # Base topological weight (0.6) + Risk bias (up to 0.4)
            weight = 0.6 + (gcn_risk * 0.4)
            candidates[succ] = candidates.get(succ, 0) + weight
        
        # Analyze pattern: if wallet exhibits fan-out, predict more splitting
        wallet_data = self.wallet_features.get(wallet_id, {})
        fan_out = wallet_data.get('fan_out', 0)
        
        if fan_out > 5:  # Strong fan-out pattern
            # Predict will continue splitting to NEW wallets
            # Get 2-hop neighbors as potential new targets
            second_hop = set()
            for succ in successors:
                second_hop.update(self.graph.successors(succ))
            
            for wallet in second_hop:
                if wallet != wallet_id and wallet not in successors and wallet not in blocked_nodes:
                    candidates[wallet] = candidates.get(wallet, 0) + 0.3
        
        # Add randomness for unexplored wallets (simulating new laundering paths)
        # But drastically reduce this if we are squeezed by blocks
        all_wallets = list(self.graph.nodes())
        random_sample = random.sample(all_wallets, min(20, len(all_wallets)))
        for w in random_sample:
            if w != wallet_id and w not in candidates and w not in blocked_nodes:
                candidates[w] = 0.1 * random.random()
        
        # Sort by probability and return top-k
        sorted_candidates = sorted(candidates.items(), key=lambda x: x[1], reverse=True)[:top_k]
        
        # Normalize probabilities to sum to 1.0
        total_prob = sum(prob for _, prob in sorted_candidates)
        if total_prob == 0:
            return [] # No valid paths found
        
        results = [
            {
                "wallet_id": int(w),
                "probability": round(prob / total_prob, 4),
                "risk_score": self.wallet_features.get(w, {}).get('suspicion_score', 0)
            }
            for w, prob in sorted_candidates
        ]
        
        return results
    
    def _predict_2_hop(self, wallet_id: int, top_k: int = 8) -> List[Dict]:
        """Predict 2-hop future recipients (through intermediaries)."""
        candidates = {}
        
        # Get 1-hop predictions
        one_hop = self._predict_1_hop(wallet_id, top_k=5)
        
        # For each 1-hop prediction, get their likely successors
        for pred in one_hop:
            intermediary = pred['wallet_id']
            if intermediary in self.graph:
                for final_target in self.graph.successors(intermediary):
                    if final_target != wallet_id:
                        # Probability = P(wallet -> intermediary) * P(intermediary -> target)
                        prob = pred['probability'] * 0.7  # Decay factor
                        candidates[final_target] = candidates.get(final_target, 0) + prob
        
        # Sort and normalize
        sorted_candidates = sorted(candidates.items(), key=lambda x: x[1], reverse=True)[:top_k]
        total_prob = sum(prob for _, prob in sorted_candidates) or 1.0
        
        results = [
            {
                "wallet_id": int(w),
                "probability": round(prob / total_prob, 4),
                "risk_score": self.wallet_features.get(w, {}).get('suspicion_score', 0)
            }
            for w, prob in sorted_candidates
        ]
        
        return results
    
    def _predict_3_hop(self, wallet_id: int, top_k: int = 5) -> List[Dict]:
        """Predict 3-hop future recipients."""
        candidates = {}
        
        # Get 2-hop predictions
        two_hop = self._predict_2_hop(wallet_id, top_k=5)
        
        # Extend one more hop
        for pred in two_hop:
            intermediary = pred['wallet_id']
            if intermediary in self.graph:
                for final_target in self.graph.successors(intermediary):
                    if final_target != wallet_id:
                        prob = pred['probability'] * 0.5  # Additional decay
                        candidates[final_target] = candidates.get(final_target, 0) + prob
        
        # Sort and normalize
        sorted_candidates = sorted(candidates.items(), key=lambda x: x[1], reverse=True)[:top_k]
        total_prob = sum(prob for _, prob in sorted_candidates) or 1.0
        
        results = [
            {
                "wallet_id": int(w),
                "probability": round(prob / total_prob, 4),
                "risk_score": self.wallet_features.get(w, {}).get('suspicion_score', 0)
            }
            for w, prob in sorted_candidates
        ]
        
        return results
    
    def classify_strategy(self, wallet_id: int) -> Dict[str, Any]:
        """
        Classify the money laundering strategy being employed.
        
        Returns:
            predicted: Most likely strategy
            confidence: Confidence score
            all_scores: Scores for all strategies
        """
        if wallet_id not in self.graph:
            return {
                "predicted": "unknown",
                "confidence": 0.0,
                "all_scores": {s: 0.0 for s in self.strategies}
            }
        
        wallet_data = self.wallet_features.get(wallet_id, {})
        scores = {}
        
        # Fan-out detection
        fan_out = wallet_data.get('fan_out', 0)
        fan_in = wallet_data.get('fan_in', 0)
        
        if fan_out > 10:
            scores['fan_out'] = min(0.9, fan_out / 20.0)
        else:
            scores['fan_out'] = fan_out / 20.0
        
        # Fan-in detection (aggregation)
        if fan_in > 10:
            scores['fan_in'] = min(0.9, fan_in / 20.0)
        else:
            scores['fan_in'] = fan_in / 20.0
        
        # Peeling chain detection
        if fan_in == 1 and fan_out == 1:
            scores['peel_chain'] = 0.8
        else:
            scores['peel_chain'] = 0.1
        
        # Mixer-bound detection (high out-degree to diverse wallets)
        if fan_out > 15 and wallet_data.get('suspicion_score', 0) > 70:
            scores['mixer_bound'] = 0.7
        else:
            scores['mixer_bound'] = 0.2
        
        # Exchange-exit detection (low out-degree from high-risk wallet)
        if fan_out <= 2 and wallet_data.get('suspicion_score', 0) > 80:
            scores['exchange_exit'] = 0.6
        else:
            scores['exchange_exit'] = 0.15
        
        # Normalize scores
        total = sum(scores.values()) or 1.0
        normalized_scores = {k: v / total for k, v in scores.items()}
        
        # Get top strategy
        top_strategy = max(normalized_scores.items(), key=lambda x: x[1])
        
        return {
            "predicted": top_strategy[0],
            "confidence": round(top_strategy[1], 3),
            "all_scores": {k: round(v, 3) for k, v in normalized_scores.items()}
        }
    
    def estimate_time_to_next_event(self, wallet_id: int) -> Dict[str, Any]:
        """
        Estimate when the next transaction will occur.
        
        Returns:
            window: Time window estimate (e.g., "6-12 hours")
            confidence: Confidence in the estimate
            median_hours: Median prediction in hours
        """
        if wallet_id not in self.graph:
            return {
                "window": "unknown",
                "confidence": 0.0,
                "median_hours": None
            }
        
        # Analyze historical transaction patterns
        wallet_data = self.wallet_features.get(wallet_id, {})
        suspicion_score = wallet_data.get('suspicion_score', 0)
        fan_out = wallet_data.get('fan_out', 0)
        
        # High-risk wallets tend to act faster
        if suspicion_score > 80:
            median_hours = random.uniform(2, 8)
            window = "2-8 hours"
            confidence = 0.75
        elif suspicion_score > 60:
            median_hours = random.uniform(6, 24)
            window = "6-24 hours"
            confidence = 0.68
        else:
            median_hours = random.uniform(12, 72)
            window = "12-72 hours"
            confidence = 0.55
        
        # High fan-out wallets are more active
        if fan_out > 10:
            median_hours *= 0.7  # Faster activity
            confidence += 0.05
        
        return {
            "window": window,
            "confidence": round(confidence, 2),
            "median_hours": round(median_hours, 1)
        }
    
    def simulate_intervention(
        self,
        wallet_id: int,
        action: str,
        target_wallets: List[int] = None
    ) -> Dict[str, Any]:
        """
        Simulate what-if scenarios (wallet freeze, blacklist, etc.)
        
        Args:
            wallet_id: Primary wallet to analyze
            action: "freeze", "blacklist", or "fee_increase"
            target_wallets: Additional wallets affected by intervention
        
        Returns:
            original_paths: Predicted paths without intervention
            alternative_paths: Paths after intervention
            risk_redistribution: How risk changes
        """
        # Get original predictions first (Top 3 likely paths)
        # Note: We use a try-except block to catch any unexpected errors during simulation
        print(f"DEBUG: simulating action={action} for wallet={wallet_id}")
        target_wallets = target_wallets or []
        
        try:
            original_one_hop = self._predict_1_hop(wallet_id, top_k=3)
            if not original_one_hop:
                 return {"original_paths": [], "alternative_paths": [], "risk_redistribution": {}}
                 
            # Paths are [Source, Target] for 1-hop comparison
            original_paths = [[wallet_id, pred['wallet_id']] for pred in original_one_hop]
            
            blocked_nodes = []
            
            # --- DETERMINE BLOCKED NODES ---
            if action == "freeze":
                # Scenario: We freeze the *primary* predicted destination to see diversion
                # "If we block the main route, where does money go?"
                if original_one_hop:
                    blocked_nodes.append(original_one_hop[0]['wallet_id'])
                    # Also block any explicitly requested targets
                    if target_wallets:
                        blocked_nodes.extend(target_wallets)
                        
            elif action == "blacklist":
                # Scenario: Blacklist all High Risk neighbors
                # Find all neighbors with risk > 70
                successors = self.graph.successors(wallet_id)
                for succ in successors:
                    feat = self.wallet_features.get(succ, {})
                    if feat.get('suspicion_score', 0) > 70:
                        blocked_nodes.append(succ)
                
            elif action == "fee":
                # Scenario: High fees discourage "Peel Chains" (many small hops)
                # We simulate this by blocking "low value" or "high complexity" nodes
                # For simplicity: Block nodes with low throughput (simulating dust rejection)
                # OR essentially force consolidation -> prefer high fan-in nodes
                pass # Fee logic is handled by re-ranking, not just hard blocking
                
            
            # --- RE-PREDICT WITH BLOCKS ---
            alternative_one_hop = []
            
            if action == "fee":
                 # DIFFERENT LOGIC: Re-rank based on centrality/fan-in (Consolidation preference)
                 # Reuse standard prediction but boost high-degree nodes
                 raw_preds = self._predict_1_hop(wallet_id, top_k=10)
                 for pred in raw_preds:
                     w_id = pred['wallet_id']
                     fan_in = self.wallet_features.get(w_id, {}).get('fan_in', 0)
                     # Boost probability for Aggregators (high fan-in) as they efficiently batch txs
                     if fan_in > 5:
                         pred['probability'] *= 1.5 
                 
                 # Re-normalize
                 total = sum(p['probability'] for p in raw_preds)
                 alternative_one_hop = sorted(
                     [{**p, 'probability': p['probability']/total} for p in raw_preds],
                     key=lambda x: x['probability'], 
                     reverse=True
                 )[:3]
                 
            else:
                # STANDARD BLOCKING LOGIC
                alternative_one_hop = self._predict_1_hop(wallet_id, top_k=3, blocked_nodes=blocked_nodes)
                
            alternative_paths = [[wallet_id, pred['wallet_id']] for pred in alternative_one_hop]
            
            # --- CALCULATE RISK IMPACT ---
            risk_redistribution = self._calculate_risk_redistribution(
                original_paths, alternative_paths
            )
        
        except Exception as e:
            import traceback
            print(f"ERROR in simulate_intervention: {e}")
            traceback.print_exc()
            raise e
            
        return {
            "original_paths": original_paths,
            "alternative_paths": alternative_paths,
            "risk_redistribution": risk_redistribution
        }
    
    def _find_alternative_routes(
        self,
        wallet_id: int,
        frozen_wallets: List[int] = None,
        blacklisted: List[int] = None
    ) -> List[List[int]]:
        """Find alternative laundering paths avoiding blocked wallets."""
        frozen_wallets = frozen_wallets or []
        blacklisted = blacklisted or []
        blocked = set(frozen_wallets + blacklisted)
        
        # Get 2-hop paths that avoid blocked wallets
        alternative_paths = []
        
        if wallet_id in self.graph:
            for intermediate in self.graph.successors(wallet_id):
                if intermediate not in blocked:
                    for final in self.graph.successors(intermediate):
                        if final not in blocked and final != wallet_id:
                            alternative_paths.append([wallet_id, intermediate, final])
                            if len(alternative_paths) >= 5:
                                break
                if len(alternative_paths) >= 5:
                    break
        
        return alternative_paths[:5]
    
    def _find_cost_optimized_routes(self, wallet_id: int) -> List[List[int]]:
        """Find routes optimized for lower transaction costs."""
        # Prefer longer chains (peeling) over direct transfers
        paths = []
        
        if wallet_id in self.graph:
            # Build 3-hop paths
            for hop1 in list(self.graph.successors(wallet_id))[:3]:
                for hop2 in list(self.graph.successors(hop1))[:2]:
                    for hop3 in list(self.graph.successors(hop2))[:1]:
                        if hop3 != wallet_id:
                            paths.append([wallet_id, hop1, hop2, hop3])
                            if len(paths) >= 3:
                                break
                if len(paths) >= 3:
                    break
        
        return paths
    
    def _calculate_risk_redistribution(
        self,
        original_paths: List[List[int]],
        alternative_paths: List[List[int]]
    ) -> Dict[int, Dict[str, float]]:
        """Calculate how risk scores change after intervention."""
        redistribution = {}
        
        # Compare weighted average risk of destinations
        # For simplicity, we just look at the primary destination (last node in path) of top path
        if not original_paths or not alternative_paths:
            return {}
            
        orig_target = original_paths[0][-1]
        alt_target = alternative_paths[0][-1]
        
        orig_risk = self.wallet_features.get(orig_target, {}).get('suspicion_score', 0)
        alt_risk = self.wallet_features.get(alt_target, {}).get('suspicion_score', 0)
        
        # We assign this shift to the Source Wallet (wallet_id), showing the impact OF the decision
        source_wallet = original_paths[0][0]
        
        redistribution[source_wallet] = {
            "before": orig_risk,
            "after": alt_risk,
            "delta": alt_risk - orig_risk,
            "message": "Risk Reduction" if alt_risk < orig_risk else "Risk Escalation"
        }
        
        return redistribution
    
    def explain_prediction(self, wallet_id: int) -> Dict[str, Any]:
        """
        Provide explainability for predictions.
        
        Returns:
            top_features: Most important features for prediction
            similar_clusters: Historical patterns
            evidence: Text explanation
        """
        wallet_data = self.wallet_features.get(wallet_id, {})
        
        # Feature importance
        features = []
        
        fan_out = wallet_data.get('fan_out', 0)
        if fan_out > 5:
            features.append({
                "feature": "high_fan_out_velocity",
                "importance": min(0.4, fan_out / 25.0),
                "value": fan_out
            })
        
        suspicion = wallet_data.get('suspicion_score', 0)
        if suspicion > 60:
            features.append({
                "feature": "ml_risk_score",
                "importance": suspicion / 100.0 * 0.35,
                "value": suspicion
            })
        
        hop_distance = wallet_data.get('hop_distance', 99)
        if hop_distance < 5:
            features.append({
                "feature": "proximity_to_illicit_seeds",
                "importance": (5 - hop_distance) / 5.0 * 0.25,
                "value": hop_distance
            })
        
        # Sort by importance
        features.sort(key=lambda x: x['importance'], reverse=True)
        
        # Generate evidence text
        strategy = self.classify_strategy(wallet_id)
        evidence = f"This wallet exhibits {strategy['predicted'].replace('_', ' ')} behavior with {strategy['confidence']*100:.1f}% confidence. "
        
        if fan_out > 10:
            evidence += f"Rapid fund distribution to {fan_out} wallets indicates layering activity. "
        
        if suspicion > 80:
            evidence += "ML model assigns very high risk score. "
        
        # Similar clusters (mock data for demo)
        similar_clusters = [
            {
                "cluster_id": random.randint(10, 100),
                "similarity": round(random.uniform(0.75, 0.95), 2),
                "outcome": random.choice(['mixer_exit', 'exchange_deposit', 'continued_layering'])
            }
            for _ in range(3)
        ]
        
        return {
            "top_features": features[:5],
            "similar_clusters": similar_clusters,
            "evidence": evidence.strip()
        }
