"""
Graph analysis utilities for wallet network investigation.
"""
import networkx as nx
from typing import List, Dict, Any, Optional, Tuple


def extract_subgraph(graph: nx.DiGraph, wallet_id: int, max_hops: int = 2) -> nx.DiGraph:
    """
    Extract subgraph around a specific wallet within max_hops.
    
    Args:
        graph: Full transaction network
        wallet_id: Center wallet
        max_hops: Maximum distance from center
        
    Returns:
        Subgraph as NetworkX DiGraph
    """
    if wallet_id not in graph:
        return nx.DiGraph()
    
    nodes_to_include = {wallet_id}
    current_layer = {wallet_id}
    
    for hop in range(max_hops):
        next_layer = set()
        for node in current_layer:
            # Add incoming and outgoing neighbors
            next_layer.update(graph.predecessors(node))
            next_layer.update(graph.successors(node))
        nodes_to_include.update(next_layer)
        current_layer = next_layer
        
        if not next_layer:  # No more neighbors
            break
    
    return graph.subgraph(nodes_to_include).copy()


def trace_path(graph: nx.DiGraph, start_wallet: int, direction: str = "forward", max_depth: int = 5) -> List[List[int]]:
    """
    Trace laundering paths from a wallet.
    
    Args:
        graph: Transaction network
        start_wallet: Starting wallet
        direction: "forward" (following money) or "backward" (tracing source)
        max_depth: Maximum path length
        
    Returns:
        List of paths (each path is a list of wallet IDs)
    """
    if start_wallet not in graph:
        return []
    
    paths = []
    
    def dfs(current: int, path: List[int], depth: int):
        if depth >= max_depth:
            paths.append(path.copy())
            return
        
        neighbors = list(graph.successors(current)) if direction == "forward" else list(graph.predecessors(current))
        
        if not neighbors:
            paths.append(path.copy())
            return
        
        for neighbor in neighbors[:3]:  # Limit branching
            if neighbor not in path:  # Avoid cycles
                path.append(neighbor)
                dfs(neighbor, path, depth + 1)
                path.pop()
    
    dfs(start_wallet, [start_wallet], 0)
    return paths[:10]  # Return top 10 paths


def detect_fan_out_pattern(graph: nx.DiGraph, wallet_id: int, threshold: int = 5) -> bool:
    """Detect if wallet exhibits fan-out pattern (splitting behavior)."""
    if wallet_id not in graph:
        return False
    
    out_degree = graph.out_degree(wallet_id)
    in_degree = graph.in_degree(wallet_id)
    
    return out_degree >= threshold and out_degree > in_degree * 2


def detect_fan_in_pattern(graph: nx.DiGraph, wallet_id: int, threshold: int = 5) -> bool:
    """Detect if wallet exhibits fan-in pattern (aggregation behavior)."""
    if wallet_id not in graph:
        return False
    
    out_degree = graph.out_degree(wallet_id)
    in_degree = graph.in_degree(wallet_id)
    
    return in_degree >= threshold and in_degree > out_degree * 2


def detect_peeling_chain(graph: nx.DiGraph, wallet_id: int) -> bool:
    """
    Detect peeling chain pattern (sequential transfers with small amounts retained).
    Simplified version based on graph structure.
    """
    if wallet_id not in graph:
        return False
    
    # Check if this is part of a long chain (high betweenness, single in/out)
    in_deg = graph.in_degree(wallet_id)
    out_deg = graph.out_degree(wallet_id)
    
    return in_deg == 1 and out_deg == 1


def detect_cycle(graph: nx.DiGraph, wallet_id: int, max_cycle_length: int = 10) -> bool:
    """
    Detect if wallet is part of a cycle (circular transaction pattern).
    
    Args:
        graph: Transaction network
        wallet_id: Wallet to check
        max_cycle_length: Maximum cycle length to search for
        
    Returns:
        True if wallet is part of a cycle, False otherwise
    """
    if wallet_id not in graph:
        return False
    
    # Use DFS to detect cycles starting from this wallet
    visited = set()
    rec_stack = set()
    
    def dfs(node: int, depth: int) -> bool:
        if depth > max_cycle_length:
            return False
        
        visited.add(node)
        rec_stack.add(node)
        
        for successor in graph.successors(node):
            if successor == wallet_id and depth > 0:
                # Found a cycle back to the original wallet
                return True
            if successor not in visited:
                if dfs(successor, depth + 1):
                    return True
            elif successor in rec_stack:
                # Found a cycle (not necessarily including wallet_id)
                continue
        
        rec_stack.remove(node)
        return False
    
    return dfs(wallet_id, 0)


def detect_mixer_bound(graph: nx.DiGraph, wallet_id: int, threshold: int = 15) -> bool:
    """
    Detect if wallet is likely sending to a mixer (high out-degree to diverse wallets).
    
    Args:
        graph: Transaction network
        wallet_id: Wallet to check
        threshold: Minimum out-degree to consider mixer-bound
        
    Returns:
        True if wallet exhibits mixer-bound pattern
    """
    if wallet_id not in graph:
        return False
    
    out_degree = graph.out_degree(wallet_id)
    
    # High fan-out to many diverse wallets (typical mixer pattern)
    return out_degree >= threshold


def detect_exchange_exit(graph: nx.DiGraph, wallet_id: int) -> bool:
    """
    Detect if wallet is likely an exchange exit (low out-degree, typically final destination).
    
    Args:
        graph: Transaction network
        wallet_id: Wallet to check
        
    Returns:
        True if wallet exhibits exchange exit pattern
    """
    if wallet_id not in graph:
        return False
    
    out_degree = graph.out_degree(wallet_id)
    in_degree = graph.in_degree(wallet_id)
    
    # Exchange exits typically have low or zero outgoing transactions
    # but may have incoming transactions
    return out_degree <= 2 and in_degree >= 1


def calculate_shortest_path_to_seeds(graph: nx.DiGraph, wallet_id: int, seed_wallets: set) -> Optional[int]:
    """
    Calculate shortest path distance from wallet to any known illicit seed.
    
    Returns:
        Minimum hop distance to any seed, or None if unreachable
    """
    if wallet_id not in graph:
        return None
    
    min_distance = float('inf')
    
    for seed in seed_wallets:
        if seed in graph:
            try:
                # Try both directions
                if nx.has_path(graph, seed, wallet_id):
                    dist = nx.shortest_path_length(graph, seed, wallet_id)
                    min_distance = min(min_distance, dist)
                elif nx.has_path(graph, wallet_id, seed):
                    dist = nx.shortest_path_length(graph, wallet_id, seed)
                    min_distance = min(min_distance, dist)
            except nx.NetworkXNoPath:
                continue
    
    return min_distance if min_distance != float('inf') else None


def get_high_centrality_wallets(graph: nx.DiGraph, top_n: int = 100) -> List[Tuple[int, float]]:
    """
    Calculate betweenness centrality to find key intermediary wallets.
    
    Returns:
        List of (wallet_id, centrality_score) tuples
    """
    # Sample for performance on large graphs
    if graph.number_of_nodes() > 1000:
        sample_size = min(1000, graph.number_of_nodes())
        centrality = nx.betweenness_centrality(graph, k=sample_size)
    else:
        centrality = nx.betweenness_centrality(graph)
    
    # Sort by centrality
    sorted_wallets = sorted(centrality.items(), key=lambda x: x[1], reverse=True)
    return sorted_wallets[:top_n]
