"""
SMURFING HUNTER - Production-Grade AML Investigation Dashboard
FastAPI Backend Application
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from services.data_loader import data_loader
from routers import overview, graph, wallet, analytics, transactions, export, system, pls


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager - load data on startup."""
    print("=" * 60)
    print("🚨 SMURFING HUNTER - AML Investigation Platform")
    print("=" * 60)
    
    # Load all data on startup
    data_loader.load_all()
    
    print("\n✅ Backend ready!")
    print("📡 API Documentation: http://localhost:8000/docs")
    print("=" * 60 + "\n")
    
    yield
    
    print("\n🛑 Shutting down...")


# Initialize FastAPI app
app = FastAPI(
    title="SMURFING HUNTER API",
    description="Production-grade AML investigation dashboard for blockchain forensics",
    version="1.0.0",
    lifespan=lifespan
)

# Configure CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:5174", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(overview.router)
app.include_router(graph.router)
app.include_router(wallet.router)
app.include_router(analytics.router)
app.include_router(transactions.router)
app.include_router(export.router)
app.include_router(system.router)
app.include_router(pls.router)  # Predictive Laundering Simulator


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "name": "SMURFING HUNTER API",
        "version": "1.0.0",
        "status": "operational",
        "docs": "/docs"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "models_loaded": data_loader.probs is not None,
        "wallets": len(data_loader.wallet_features)
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
