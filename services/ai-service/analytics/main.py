"""
Analytics Service — FastAPI entry point.
Loads model_best (RNN / LSTM / BiLSTM) on startup.
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import config


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("=" * 50)
    print("📊 Starting Analytics Service...")
    print("=" * 50)

    # 1. MongoDB
    from data.database import MongoDB
    await MongoDB.get_instance()
    print("  ✓ MongoDB connected")

    # 2. Load model_best (RNN / LSTM / BiLSTM)
    from models.predictor import BehaviorPredictor
    bp = BehaviorPredictor.get_instance()
    if bp.loaded:
        print(f"  ✓ model_best: {bp.model_name}")
    else:
        print("  ⚠ No trained model found. Run train_compare.py first.")

    print(f"\n✅ Analytics Service ready at :{config.APP_PORT}\n")
    yield

    db = await MongoDB.get_instance()
    await db.close()


app = FastAPI(
    title="Analytics Service — RNN/LSTM/BiLSTM Comparison",
    description="User behavior prediction with 3 custom PyTorch models",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from api.routes_analytics import router as analytics_router
app.include_router(analytics_router)


@app.get("/health")
async def health():
    from models.predictor import BehaviorPredictor
    bp = BehaviorPredictor.get_instance()
    return {
        "status": "healthy",
        "service": "analytics-service",
        "model_best": bp.model_name if bp.loaded else None,
        "model_loaded": bp.loaded,
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host=config.APP_HOST, port=config.APP_PORT, reload=config.DEBUG)
