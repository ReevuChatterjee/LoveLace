"""Transactions router - transaction listing."""
from fastapi import APIRouter, HTTPException, Query
from schemas.transaction import TransactionList, Transaction
from services.data_loader import data_loader

router = APIRouter(prefix="/api/transactions", tags=["transactions"])


@router.get("", response_model=TransactionList)
async def get_transactions(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=500),
    wallet_id: int = Query(None, description="Filter by wallet ID"),
    min_risk: float = Query(0.0, description="Minimum risk score")
):
    """Get paginated transaction list with filters."""
    try:
        df = data_loader.consolidated_df.copy()
        
        # Apply filters
        if wallet_id is not None:
            df = df[df['txId'] == wallet_id]
        
        if min_risk > 0:
            df = df[df['risk_score'] >= min_risk]
        
        # Sort by risk score descending
        df = df.sort_values('risk_score', ascending=False)
        
        total = len(df)
        start_idx = (page - 1) * page_size
        end_idx = start_idx + page_size
        
        page_df = df.iloc[start_idx:end_idx]
        
        transactions = []
        for _, row in page_df.iterrows():
            # Determine pattern tag based on features
            pattern_tag = None
            if row.get('fan_out_count', 0) > 5:
                pattern_tag = "fan_out"
            elif row.get('peeling_score', 0) > 0.5:
                pattern_tag = "peeling"
            
            # Use risk_score as accuracy (it's already 0-1, convert to 0-100%)
            risk_accuracy = float(row['risk_score']) * 100
            
            transactions.append(Transaction(
                tx_id=int(row['txId']),
                timestep=int(row.get('timestep', 0)),
                risk_score=float(row['risk_score']),
                risk_accuracy=risk_accuracy,
                pattern_tag=pattern_tag,
                time_delay=float(row.get('time_delay', 0)) if 'time_delay' in row else None,
                fan_out_count=int(row.get('fan_out_count', 0)) if 'fan_out_count' in row else None
            ))
        
        return TransactionList(
            transactions=transactions,
            total=total,
            page=page,
            page_size=page_size,
            has_more=end_idx < total
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
