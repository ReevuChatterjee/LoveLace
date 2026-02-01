"""Export router - data export endpoints."""
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse, JSONResponse
from services.data_loader import data_loader
import io
import json

router = APIRouter(prefix="/api/export", tags=["export"])


@router.get("/wallet/{wallet_id}")
async def export_wallet_report(wallet_id: int):
    """Export wallet investigation report as CSV."""
    try:
        features = data_loader.get_wallet_features(wallet_id)
        if not features:
            raise HTTPException(status_code=404, detail="Wallet not found")
        
        # Generate CSV
        csv_content = "Field,Value\n"
        csv_content += f"Wallet ID,{wallet_id}\n"
        csv_content += f"Suspicion Score,{features['suspicion_score']}\n"
        csv_content += f"Risk Level,{features['risk_level']}\n"
        csv_content += f"Role,{features['role']}\n"
        csv_content += f"Fan-In,{features['fan_in']}\n"
        csv_content += f"Fan-Out,{features['fan_out']}\n"
        csv_content += f"Hop Distance,{features['hop_distance']}\n"
        csv_content += f"Total Inflow,{features['total_inflow']}\n"
        csv_content += f"Total Outflow,{features['total_outflow']}\n"
        
        return StreamingResponse(
            io.StringIO(csv_content),
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename=wallet_{wallet_id}_report.csv"}
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/subgraph/{wallet_id}")
async def export_subgraph(wallet_id: int, max_hops: int = 2):
    """Export subgraph as JSON."""
    try:
        nodes, edges = data_loader.get_subgraph(wallet_id, max_hops)
        
        subgraph_data = {
            "center_wallet": wallet_id,
            "max_hops": max_hops,
            "nodes": nodes,
            "edges": edges
        }
        
        return JSONResponse(
            content=subgraph_data,
            headers={"Content-Disposition": f"attachment; filename=subgraph_{wallet_id}.json"}
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
