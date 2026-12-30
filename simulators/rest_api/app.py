
from fastapi import FastAPI, HTTPException
from datetime import datetime, timezone
from pydantic import BaseModel
import time

app = FastAPI(
    title="Local Enterprise REST API Simulator",
    description="Simulates enterprise Order Management APIs",
    version="1.0.0"
)


class OrderRequest(BaseModel):
    order_id: str
    customer_id: str
    amount: float


@app.get("/health")
def health():
    return {
        "service": "Order Management API",
        "status": "UP",
        "timestamp": datetime.now(timezone.utc).isoformat()
    }


@app.get("/api/orders/{order_id}")
def get_order(order_id: str):
    return {
        "order_id": order_id,
        "status": "PROCESSED",
        "source": "LOCAL_SIMULATOR"
    }


@app.post("/api/orders")
def create_order(order: OrderRequest):
    return {
        "order_id": order.order_id,
        "customer_id": order.customer_id,
        "amount": order.amount,
        "status": "ACCEPTED"
    }


@app.get("/api/payments")
def payments():
    raise HTTPException(
        status_code=500,
        detail="Payment database unavailable"
    )


@app.get("/api/inventory")
def inventory():
    raise HTTPException(
        status_code=503,
        detail="Inventory service temporarily unavailable"
    )


@app.get("/api/customers")
def customers():
    raise HTTPException(
        status_code=401,
        detail="Authentication required"
    )

