"""
Analytics API — routes for the 3-model comparison system.
Endpoints:
  /models/status     — model status + comparison metrics
  /models/comparison — detailed comparison results + plot paths
  /predict           — next-action prediction via model_best
  /dashboard         — dashboard stats (from MongoDB)
  /customers/search  — customer search
  /customer/{id}     — customer detail
  /products/search   — product search
"""
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import List, Optional

from data.database import MongoDB

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


# ═══════════════════════════════════════════
# Request / Response models
# ═══════════════════════════════════════════

class PredictRequest(BaseModel):
    actions: List[str]       # e.g. ["view", "click", "add_to_cart"]
    product_ids: List[str]   # e.g. ["PRD-0001", "PRD-0001", "PRD-0001"]


# ═══════════════════════════════════════════
# Model Status & Comparison
# ═══════════════════════════════════════════

@router.get("/models/status")
async def get_model_status():
    """Real-time status of all 3 models + model_best."""
    from models.predictor import BehaviorPredictor
    bp = BehaviorPredictor.get_instance()
    return bp.get_model_status()


@router.get("/models/comparison")
async def get_comparison():
    """Detailed comparison results (accuracy, F1, etc.) for frontend charts."""
    from models.predictor import BehaviorPredictor
    bp = BehaviorPredictor.get_instance()
    result = bp.get_comparison_results()

    # Add plot URLs (served as static from frontend)
    plots = [
        {"name": "Loss Curves", "url": "/img/plots/loss_curves.png"},
        {"name": "Accuracy Comparison", "url": "/img/plots/accuracy_comparison.png"},
        {"name": "F1 Comparison", "url": "/img/plots/f1_comparison.png"},
        {"name": "Confusion Matrices", "url": "/img/plots/confusion_matrices.png"},
        {"name": "All Metrics", "url": "/img/plots/model_comparison.png"},
        {"name": "Accuracy Curves", "url": "/img/plots/accuracy_curves.png"},
    ]
    result["plots"] = plots
    return result


# ═══════════════════════════════════════════
# Next-Action Prediction
# ═══════════════════════════════════════════

@router.post("/predict")
async def predict_next_action(req: PredictRequest):
    """Predict next user action given behavior sequence."""
    from models.predictor import BehaviorPredictor
    bp = BehaviorPredictor.get_instance()
    if not bp.loaded:
        raise HTTPException(503, "Model not loaded. Run train_compare.py first.")
    result = bp.predict_next_action(req.actions, req.product_ids)
    return result


# ═══════════════════════════════════════════
# Dashboard (existing)
# ═══════════════════════════════════════════

@router.get("/dashboard")
async def get_dashboard():
    """Dashboard overview data from MongoDB."""
    db = await MongoDB.get_instance()
    stats = await db.get_dashboard_stats()
    return stats


# ═══════════════════════════════════════════
# Customer endpoints
# ═══════════════════════════════════════════

@router.get("/customers/search")
async def search_customers(q: str = Query(..., min_length=1)):
    """Search customers by name, email, or ID."""
    db = await MongoDB.get_instance()
    results = await db.search_customers(q, limit=10)
    return {"results": results, "query": q}


@router.get("/customer/{customer_id}")
async def get_customer_detail(customer_id: str):
    """Get customer info + recent interactions for prediction."""
    db = await MongoDB.get_instance()
    customer = await db.get_customer(customer_id)
    if not customer:
        raise HTTPException(404, "Customer not found")

    orders = await db.get_customer_orders(customer_id, limit=10)
    interactions = await db.get_customer_interactions(customer_id, limit=50)

    # Auto-predict if we have interaction history
    prediction = None
    if interactions:
        from models.predictor import BehaviorPredictor
        bp = BehaviorPredictor.get_instance()
        if bp.loaded:
            actions = [i.get("action_type", i.get("action", "view")) for i in interactions[:10]]
            products = [i.get("product_id", "") for i in interactions[:10]]
            prediction = bp.predict_next_action(actions, products)

    return {
        "customer": customer,
        "orders": orders,
        "recent_interactions": interactions[:20],
        "prediction": prediction,
        "total_orders": len(orders),
        "total_interactions": len(interactions),
    }


# ═══════════════════════════════════════════
# Product endpoints
# ═══════════════════════════════════════════

@router.get("/products/search")
async def search_products(q: str = Query(..., min_length=1)):
    """Search products by name or ID."""
    db = await MongoDB.get_instance()
    results = await db.search_products(q, limit=10)
    return {"results": results, "query": q}
