"""
Data loader service for SMURFING HUNTER.
Loads pre-computed ML outputs and builds the wallet network graph.
"""
import pickle
import torch
import pandas as pd
import networkx as nx
from pathlib import Path
from typing import Dict, List, Tuple, Any
import numpy as np
from datetime import datetime


class DataLoader:
    """Loads and manages all AML investigation data."""
    
    def __init__(self, models_path: str = "../models"):
        self.models_path = Path(models_path)
        self.graph = None
        self.wallet_features = {}
        self.transactions_df = None
        self.timeline_df = None
        self.consolidated_df = None
        self.node_mapping = None
        self.probs = None
        self.timesteps_df = None
        self.illicit_seeds = set()
        
    def load_all(self):
        """Load all pickle files and build the network graph."""
        print("🔄 Loading AML data...")
        
        # Load pickled data
        print("  ✓ Loading consolidated data...")
        with open(self.models_path / "consolidated_data.pkl", "rb") as f:
            self.consolidated_df = pickle.load(f)
        
        print("  ✓ Loading timeline data...")
        with open(self.models_path / "timeline_data.pkl", "rb") as f:
            self.timeline_df = pickle.load(f)
            
        print("  ✓ Loading node mapping...")
        with open(self.models_path / "node_mapping_all.pkl", "rb") as f:
            self.node_mapping = pickle.load(f)
            
        print("  ✓ Loading GCN probabilities...")
        self.probs = torch.load(self.models_path / "probs_all.pt", weights_only=False)
        
        print("  ✓ Loading timesteps...")
        with open(self.models_path / "timesteps_df.pkl", "rb") as f:
            self.timesteps_df = pickle.load(f)
        
        # Build graph and calculate features
        print("  ✓ Building transaction network graph...")
        self._build_graph()
        
        print("  ✓ Calculating wallet features...")
        self._calculate_wallet_features()
        
        print("  ✓ Detecting illicit seed wallets...")
        self._identify_illicit_seeds()
        
        print("  ✓ Calculating hop distances...")
        self._calculate_hop_distances()
        
        print("✅ Data loading complete!")
        print(f"   📊 Wallets: {len(self.wallet_features):,}")
        print(f"   💸 Transactions: {len(self.consolidated_df):,}")
        print(f"   🚨 Illicit seeds: {len(self.illicit_seeds)}")
        
    def _build_graph(self):
        """Build NetworkX directed graph from transaction data."""
        self.graph = nx.DiGraph()
        
        # Add all wallets as nodes
        reverse_mapping = {v: k for k, v in self.node_mapping.items()}
        wallet_ids = []
        for node_idx in range(len(self.node_mapping)):
            wallet_id = reverse_mapping.get(node_idx, node_idx)
            self.graph.add_node(wallet_id)
            wallet_ids.append(wallet_id)
        
        print(f"     Graph nodes: {self.graph.number_of_nodes():,}")
        
        # REAL TRANSACTIONS from elliptic_txs_edgelist.csv
        edge_path = self.models_path / "elliptic_txs_edgelist.csv"
        print(f"  📂 Looking for edgelist at: {edge_path.absolute()}")
        
        if edge_path.exists():
            print(f"  ✓ Loading REAL transactions from {edge_path.name}...")
            try:
                # Load edges
                edges_df = pd.read_csv(edge_path)
                print(f"     Loaded CSV with {len(edges_df):,} rows")
                
                # Check columns
                if 'txId1' in edges_df.columns and 'txId2' in edges_df.columns:
                    valid_nodes = set(self.graph.nodes())
                    print(f"     Valid nodes in graph: {len(valid_nodes):,}")
                    edge_count = 0
                    skipped_count = 0
                    
                    # Add edges (iterate efficiently)
                    for row in edges_df.itertuples():
                        u, v = row.txId1, row.txId2
                        if u in valid_nodes and v in valid_nodes:
                            self.graph.add_edge(u, v, amount=1000.0) # Placeholder amount
                            edge_count += 1
                        else:
                            skipped_count += 1
                            
                    print(f"     ✅ Graph edges added: {edge_count:,} (Real Transactions)")
                    if skipped_count > 0:
                        print(f"     ⚠️  Skipped {skipped_count:,} edges (nodes not in graph)")
                else:
                    print("ERROR: Edgelist missing txId1/txId2 columns.")
            except Exception as e:
                import traceback
                print(f"ERROR loading edges: {e}")
                traceback.print_exc()
        else:
            print(f"❌ Warning: Real edgelist not found at {edge_path.absolute()}!")
            print(f"     Please ensure elliptic_txs_edgelist.csv is in the models directory.")
            
        print(f"     📊 Total Edges in Graph: {self.graph.number_of_edges():,}")
        
    def _calculate_wallet_features(self):
        """Calculate per-wallet features from GCN outputs and transaction data."""
        reverse_mapping = {v: k for k, v in self.node_mapping.items()}
        
        for node_idx in range(len(self.probs)):
            wallet_id = reverse_mapping.get(node_idx, node_idx)
            
            # Get GCN probability (column 1 is suspicion probability)
            suspicion_prob = float(self.probs[node_idx][1].item())
            suspicion_score = suspicion_prob * 100  # Scale to 0-100
            
            # Get timestep
            timestep_row = self.timesteps_df[self.timesteps_df['txId'] == wallet_id]
            timestep = int(timestep_row['timestep'].values[0]) if len(timestep_row) > 0 else 0
            
            # Calculate fan-in and fan-out from graph
            fan_in = self.graph.in_degree(wallet_id) if wallet_id in self.graph else 0
            fan_out = self.graph.out_degree(wallet_id) if wallet_id in self.graph else 0
            
            # Classify role based on fan-in/fan-out
            role = self._classify_role(fan_in, fan_out)
            
            # Determine risk level
            if suspicion_score >= 70:
                risk_level = "High"
            elif suspicion_score >= 40:
                risk_level = "Medium"
            else:
                risk_level = "Low"
            
            self.wallet_features[wallet_id] = {
                "wallet_id": wallet_id,
                "suspicion_score": round(suspicion_score, 2),
                "risk_level": risk_level,
                "role": role,
                "fan_in": fan_in,
                "fan_out": fan_out,
                "timestep": timestep,
                "hop_distance": 0,  # Will calculate later
                "total_inflow": 0.0,  # Will calculate from transactions
                "total_outflow": 0.0,
                "centrality": 0.0,
                "is_illicit_seed": False,  # Will be set in _identify_illicit_seeds
            }
    
    def _classify_role(self, fan_in: int, fan_out: int) -> str:
        """Classify wallet role based on transaction patterns."""
        if fan_in == 0 and fan_out == 0:
            return "Isolated"
        
        ratio = fan_out / (fan_in + 1)  # Avoid division by zero
        
        if ratio > 3:
            return "Source"
        elif ratio < 0.33:
            return "Aggregator"
        else:
            return "Mule"
    
    def _identify_illicit_seeds(self):
        """Identify known illicit seed wallets (high suspicion score + early timestep)."""
        for wallet_id, features in self.wallet_features.items():
            # Consider wallets with >90 suspicion score as seeds
            if features["suspicion_score"] >= 90:
                self.illicit_seeds.add(wallet_id)
                # Mark in features
                features["is_illicit_seed"] = True
    
    def _calculate_hop_distances(self):
        """Calculate hop distance from illicit seeds using BFS."""
        if not self.illicit_seeds:
            return
            
        # Initialize distances with potential seeds
        queue = list(self.illicit_seeds)
        visited = set(self.illicit_seeds)
        
        # Set distance 0 for seeds
        for seed_id in self.illicit_seeds:
            if seed_id in self.wallet_features:
                 self.wallet_features[seed_id]["hop_distance"] = 0
        
        # BFS Level-by-level (Up to 5 hops for performance/relevance)
        distance = 0
        while queue:
            distance += 1
            if distance > 5: break 
            
            next_layer = []
            for node in queue:
                if node in self.graph:
                    # Check successors AND predecessors (Undirected association)
                    # We want to flag wallets that send TO illicit seeds OR receive FROM them
                    neighbors = set(self.graph.successors(node)) | set(self.graph.predecessors(node))
                    
                    for neighbor in neighbors:
                        if neighbor not in visited:
                            visited.add(neighbor)
                            next_layer.append(neighbor)
                            if neighbor in self.wallet_features:
                                self.wallet_features[neighbor]["hop_distance"] = distance
            queue = next_layer
    
    def get_wallet_features(self, wallet_id: int) -> Dict[str, Any]:
        """Get features for a specific wallet."""
        return self.wallet_features.get(wallet_id, None)
    
    def get_high_risk_wallets(self, min_score: float = 50.0, limit: int = 1000) -> List[Dict]:
        """Get list of high-risk wallets for visualization."""
        high_risk = [
            features for features in self.wallet_features.values()
            if features["suspicion_score"] >= min_score
        ]
        # Sort by suspicion score descending
        high_risk.sort(key=lambda x: x["suspicion_score"], reverse=True)
        return high_risk[:limit]
    
    def get_subgraph(self, wallet_id: int, max_hops: int = 2) -> Tuple[List, List]:
        """Extract subgraph around a wallet within max_hops."""
        if wallet_id not in self.graph:
            return [], []
        
        # Get neighbors within max_hops
        nodes_to_include = {wallet_id}
        current_layer = {wallet_id}
        
        for _ in range(max_hops):
            next_layer = set()
            for node in current_layer:
                # Add predecessors and successors
                next_layer.update(self.graph.predecessors(node))
                next_layer.update(self.graph.successors(node))
            nodes_to_include.update(next_layer)
            current_layer = next_layer
        
        # Build subgraph
        subgraph = self.graph.subgraph(nodes_to_include)
        
        # Convert to node/edge lists
        nodes = []
        for n in subgraph.nodes():
            features = self.wallet_features.get(n, {})
            nodes.append({
                "id": str(n),
                "wallet_id": n,
                "suspicion_score": features.get("suspicion_score", 0),
                "role": features.get("role", "Unknown"),
                "risk_level": features.get("risk_level", "Low"),
            })
        
        edges = []
        for source, target in subgraph.edges():
            edges.append({
                "source": str(source),
                "target": str(target),
                "amount": 1000.0,  # Placeholder
            })
        
        return nodes, edges
    
    def get_overview_metrics(self) -> Dict[str, Any]:
        """Calculate global overview metrics."""
        total_wallets = len(self.wallet_features)
        total_transactions = len(self.consolidated_df) if self.consolidated_df is not None else 0
        suspicious_wallets = sum(1 for f in self.wallet_features.values() if f["suspicion_score"] >= 50)
        
        # Calculate Average Hop Distance (exclude 0/seeds, only reachable nodes)
        hops = [f.get("hop_distance", 0) for f in self.wallet_features.values()]
        valid_hops = [h for h in hops if h > 0]
        avg_hop_distance = sum(valid_hops) / len(valid_hops) if valid_hops else 0.0
        
        # Calculate High Risk Paths (Edges between two High Risk nodes)
        high_risk_paths = 0
        if self.graph:
            # Sampling optimization if graph is huge: check subset or iterate all if manageable (600k edges is fine for python loop)
            # Actually 600k might be 0.5s. Acceptable.
            for u, v in self.graph.edges():
                u_feat = self.wallet_features.get(u, {})
                v_feat = self.wallet_features.get(v, {})
                if u_feat.get("suspicion_score", 0) >= 70 and v_feat.get("suspicion_score", 0) >= 70:
                    high_risk_paths += 1

        return {
            "total_wallets": total_wallets,
            "total_transactions": total_transactions,
            "illicit_seeds": len(self.illicit_seeds),
            "suspicious_wallets": suspicious_wallets,
            "high_risk_paths": high_risk_paths,
            "avg_hop_distance": round(avg_hop_distance, 2),
        }


# Global instance
data_loader = DataLoader()
