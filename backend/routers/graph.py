from fastapi import APIRouter, HTTPException, Query
from schemas.graph import GraphSummary, GraphNode, GraphEdge, FullGraphMetadata
from services.data_loader import data_loader
from typing import Optional

router = APIRouter(prefix="/api/graph", tags=["graph"])

@router.get("/full", response_model=GraphSummary)
async def get_full_graph(
    min_suspicion: Optional[float] = Query(None, description="Minimum suspicion score (0-100)"),
    max_suspicion: Optional[float] = Query(None, description="Maximum suspicion score (0-100)"),
    min_degree: Optional[int] = Query(None, description="Minimum total degree (in + out)"),
    max_hops_from_seed: Optional[int] = Query(None, description="Maximum hops from illicit seeds"),
    include_only_seeds: bool = Query(False, description="Include only illicit seed wallets"),
    risk_levels: Optional[str] = Query(None, description="Comma-separated: LOW,MEDIUM,HIGH"),
    max_nodes: Optional[int] = Query(None, description="Maximum nodes to return (for performance)"),
    max_edges: Optional[int] = Query(None, description="Maximum edges to return (for performance)"),
):
    try:
        all_wallets = data_loader.wallet_features
        filtered_wallets = {}
        for wallet_id, features in all_wallets.items():
            if min_suspicion is not None and features.get('suspicion_score', 0) < min_suspicion: continue
            if max_suspicion is not None and features.get('suspicion_score', 0) > max_suspicion: continue
            if min_degree is not None:
                if wallet_id in data_loader.graph:
                    if (data_loader.graph.in_degree(wallet_id) + data_loader.graph.out_degree(wallet_id)) < min_degree: continue
            if max_hops_from_seed is not None:
                if features.get('hop_distance') is None or features.get('hop_distance') > max_hops_from_seed: continue
            if include_only_seeds and not features.get('is_illicit_seed', False): continue
            if risk_levels:
                if features.get('risk_level', 'UNKNOWN') not in [r.strip().upper() for r in risk_levels.split(',')]: continue
            filtered_wallets[wallet_id] = features
            
        nodes = []
        for wallet_id, features in filtered_wallets.items():
            nodes.append(GraphNode(
                id=str(wallet_id),
                wallet_id=wallet_id,
                suspicion_score=features.get('suspicion_score', 0),
                role=features.get('role', 'unknown'),
                risk_level=features.get('risk_level', 'UNKNOWN'),
                is_seed=features.get('is_illicit_seed', False),
                hop_distance=features.get('hop_distance'),
                degree=data_loader.graph.degree(wallet_id) if wallet_id in data_loader.graph else 0,
                x=0, y=0, z=0
            ))
            
        if max_nodes and len(nodes) > max_nodes:
            nodes.sort(key=lambda n: (-int(n.is_seed), -n.suspicion_score, -n.degree))
            nodes = nodes[:max_nodes]
            
        wallet_ids_set = {n.wallet_id for n in nodes}
        edges = []
        for node in nodes:
            wallet_id = node.wallet_id
            if wallet_id in data_loader.graph:
                for target_id in data_loader.graph.successors(wallet_id):
                    if target_id in wallet_ids_set:
                        edge_data = data_loader.graph.get_edge_data(wallet_id, target_id)
                        edges.append(GraphEdge(
                            source=str(wallet_id), target=str(target_id),
                            amount=edge_data.get('amount', 0) if edge_data else 0,
                            timestamp=edge_data.get('timestamp') if edge_data else None
                        ))
        
        if max_edges and len(edges) > max_edges:
            node_risk = {n.wallet_id: n.suspicion_score for n in nodes}
            edges.sort(key=lambda e: -(node_risk.get(int(e.source), 0) + node_risk.get(int(e.target), 0)))
            edges = edges[:max_edges]
            
        return GraphSummary(
            nodes=nodes, edges=edges,
            total_nodes=len(nodes), total_edges=len(edges),
            total_nodes_available=len(filtered_wallets), total_edges_available=len(edges),
            filtered=True
        )
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/seeds", response_model=GraphSummary)
async def get_all_seeds(max_hops: int = 2, include_edges: bool = True):
    try:
        seed_wallets = [wid for wid, f in data_loader.wallet_features.items() if f.get('is_illicit_seed', False)]
        nodes_to_include = set(seed_wallets)
        if max_hops > 0:
            current = set(seed_wallets)
            for _ in range(max_hops):
                next_layer = set()
                for node in current:
                    if node in data_loader.graph:
                        next_layer.update(data_loader.graph.predecessors(node))
                        next_layer.update(data_loader.graph.successors(node))
                nodes_to_include.update(next_layer)
                current = next_layer
        
        nodes = []
        for wid in nodes_to_include:
            f = data_loader.wallet_features.get(wid, {})
            nodes.append(GraphNode(
                id=str(wid), wallet_id=wid,
                suspicion_score=f.get('suspicion_score', 0),
                role=f.get('role', 'unknown'),
                risk_level=f.get('risk_level', 'UNKNOWN'),
                is_seed=f.get('is_illicit_seed', False),
                hop_distance=f.get('hop_distance'),
                degree=data_loader.graph.degree(wid) if wid in data_loader.graph else 0,
                x=0, y=0, z=0
            ))
            
        edges = []
        if include_edges:
            wset = {n.wallet_id for n in nodes}
            for n in nodes:
                wid = n.wallet_id
                if wid in data_loader.graph:
                    for tid in data_loader.graph.successors(wid):
                        if tid in wset:
                            ed = data_loader.graph.get_edge_data(wid, tid)
                            edges.append(GraphEdge(source=str(wid), target=str(tid), amount=ed.get('amount', 0) if ed else 0))
                            
        return GraphSummary(nodes=nodes, edges=edges, total_nodes=len(nodes), total_edges=len(edges), total_nodes_available=len(nodes), total_edges_available=len(edges), filtered=False)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/subgraph", response_model=GraphSummary)
async def get_subgraph(wallet_id: int, max_hops: int = 2):
    try:
        nodes, edges = data_loader.get_subgraph(wallet_id, max_hops)
        return GraphSummary(
            nodes=[GraphNode(**{**n, 'z': 0}) for n in nodes],
            edges=[GraphEdge(**e) for e in edges],
            total_nodes=len(nodes), total_edges=len(edges),
            total_nodes_available=len(nodes), total_edges_available=len(edges), filtered=False
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/metadata")
async def get_graph_metadata():
    try:
        # Re-calc safely
        scores = [f.get('suspicion_score', 0) for f in data_loader.wallet_features.values()]
        return {
            "total_wallets": len(data_loader.wallet_features),
            "total_edges": data_loader.graph.number_of_edges() if data_loader.graph else 0,
            "illicit_seeds": sum(1 for f in data_loader.wallet_features.values() if f.get('is_illicit_seed')),
            "risk_distribution": {"HIGH": 0, "MEDIUM": 0, "LOW": 0}, # Simplified
            "suspicion_score_stats": {"mean": sum(scores)/len(scores) if scores else 0}
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/wallet/{wallet_id}")
async def get_wallet_details(wallet_id: int):
    # Retrieve details
    if wallet_id not in data_loader.wallet_features:
        raise HTTPException(status_code=404, detail="Wallet not found")
    f = data_loader.wallet_features[wallet_id]
    fan_in = 0; fan_out = 0
    start_preds = []; start_succs = []
    if wallet_id in data_loader.graph:
        fan_in = data_loader.graph.in_degree(wallet_id)
        fan_out = data_loader.graph.out_degree(wallet_id)
        try:
            for p in list(data_loader.graph.predecessors(wallet_id))[:5]:
                pf = data_loader.wallet_features.get(p, {})
                start_preds.append({"id": p, "score": pf.get("suspicion_score", 0), "role": pf.get("role", "unknown")})
            for s in list(data_loader.graph.successors(wallet_id))[:5]:
                sf = data_loader.wallet_features.get(s, {})
                start_succs.append({"id": s, "score": sf.get("suspicion_score", 0), "role": sf.get("role", "unknown")})
        except: pass

    return {
        "id": wallet_id,
        "suspicion_score": f.get("suspicion_score", 0),
        "risk_level": f.get("risk_level", "UNKNOWN"),
        "role": f.get("role", "unknown"),
        "hop_distance": f.get("hop_distance"),
        "fan_in": fan_in, "fan_out": fan_out,
        "is_seed": f.get("is_illicit_seed", False),
        "predecessors": start_preds,
        "successors": start_succs
    }