
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel


app = FastAPI(
    title="Local webMethods Integration Server Simulator",
    description="Simulates webMethods IS administration and service execution",
    version="1.0.0"
)


# Simulated Integration Server information
SERVER = {
    "server_name": "WM-IS-DEV-01",
    "version": "10.15",
    "status": "RUNNING",
    "environment": "DEVELOPMENT"
}


# Simulated packages
PACKAGES = [
    {
        "name": "OrderProcessing",
        "version": "1.0.0",
        "status": "ENABLED"
    },
    {
        "name": "CustomerManagement",
        "version": "1.0.0",
        "status": "ENABLED"
    },
    {
        "name": "PaymentIntegration",
        "version": "1.0.0",
        "status": "ENABLED"
    }
]


# Simulated Flow services
SERVICES = [
    {
        "service_name": "OrderProcessing:processOrder",
        "package": "OrderProcessing",
        "status": "AVAILABLE"
    },
    {
        "service_name": "CustomerManagement:getCustomer",
        "package": "CustomerManagement",
        "status": "AVAILABLE"
    },
    {
        "service_name": "PaymentIntegration:processPayment",
        "package": "PaymentIntegration",
        "status": "AVAILABLE"
    }
]


# In-memory execution history
EXECUTIONS = []


class ServiceRequest(BaseModel):
    order_id: str
    correlation_id: str
    simulate_failure: bool = False


@app.get("/health")
def health():
    return {
        "server": SERVER["server_name"],
        "status": SERVER["status"],
        "timestamp": datetime.now(timezone.utc).isoformat()
    }


@app.get("/server")
def get_server():
    return SERVER


@app.get("/packages")
def get_packages():
    return {
        "count": len(PACKAGES),
        "packages": PACKAGES
    }


@app.get("/services")
def get_services():
    return {
        "count": len(SERVICES),
        "services": SERVICES
    }


@app.get("/services/{service_name:path}")
def get_service(service_name: str):
    for service in SERVICES:
        if service["service_name"] == service_name:
            return service

    raise HTTPException(
        status_code=404,
        detail="Service not found"
    )


@app.post("/services/execute")
def execute_service(request: ServiceRequest):

    execution_id = str(uuid4())

    if request.simulate_failure:
        status = "FAILED"
        error = "Database connection timeout"
        execution_time_ms = 5200
    else:
        status = "SUCCESS"
        error = None
        execution_time_ms = 250

    result = {
        "execution_id": execution_id,
        "service_name": "OrderProcessing:processOrder",
        "order_id": request.order_id,
        "correlation_id": request.correlation_id,
        "status": status,
        "execution_time_ms": execution_time_ms,
        "error": error,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }

    EXECUTIONS.append(result)

    return result


@app.get("/executions")
def get_executions():
    return {
        "count": len(EXECUTIONS),
        "executions": EXECUTIONS
    }
