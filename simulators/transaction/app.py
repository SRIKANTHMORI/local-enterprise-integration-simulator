
import os
from datetime import datetime, timezone

import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel


app = FastAPI(
    title="Enterprise Transaction Orchestrator",
    description="Coordinates local enterprise integration simulators",
    version="1.1.0"
)


# Downstream service configuration
REST_URL = os.getenv("REST_URL", "http://127.0.0.1:8003")
WEBMETHODS_URL = os.getenv("WEBMETHODS_URL", "http://127.0.0.1:8001")
MQ_URL = os.getenv("MQ_URL", "http://127.0.0.1:8002")
LOG_URL = os.getenv("LOG_URL", "http://127.0.0.1:8004")


# Order request model
class OrderRequest(BaseModel):
    order_id: str
    customer_id: str
    amount: float
    simulate_failure: bool = False


# Centralized log ingestion
async def write_log(client, source, correlation_id, message, level="INFO"):

    response = await client.post(
        f"{LOG_URL}/logs/ingest",
        json={
            "source": source,
            "level": level,
            "correlation_id": correlation_id,
            "message": message
        }
    )

    response.raise_for_status()

    return response.json()


# Health check
@app.get("/health")
def health():

    return {
        "service": "Transaction Orchestrator",
        "status": "UP"
    }


# Process enterprise order
@app.post("/transactions/orders")
async def process_order(order: OrderRequest):

    correlation_id = order.order_id
    execution_steps = []

    async with httpx.AsyncClient(timeout=10.0) as client:

        try:

            # Step 1: REST API processing
            response = await client.post(
                f"{REST_URL}/api/orders",
                json={
                    "order_id": order.order_id,
                    "customer_id": order.customer_id,
                    "amount": order.amount
                }
            )

            response.raise_for_status()

            execution_steps.append({
                "system": "REST API",
                "status": "SUCCESS"
            })

            await write_log(
                client,
                "application",
                correlation_id,
                f"REST API accepted order {order.order_id}"
            )


            # Step 2: webMethods processing
            response = await client.post(
                f"{WEBMETHODS_URL}/services/execute",
                json={
                    "order_id": order.order_id,
                    "correlation_id": correlation_id,
                    "simulate_failure": order.simulate_failure
                }
            )

            response.raise_for_status()

            webmethods_result = response.json()

            execution_steps.append({
                "system": "webMethods",
                "status": webmethods_result["status"]
            })

            if webmethods_result["status"] == "FAILED":

                await write_log(
                    client,
                    "webmethods",
                    correlation_id,
                    f"webMethods processing failed for order {order.order_id}",
                    "ERROR"
                )

                raise HTTPException(
                    status_code=502,
                    detail="webMethods processing failed"
                )

            await write_log(
                client,
                "webmethods",
                correlation_id,
                f"webMethods completed order {order.order_id}"
            )


            # Step 3: IBM MQ message publishing
            response = await client.post(
                f"{MQ_URL}/messages/put",
                json={
                    "order_id": order.order_id,
                    "correlation_id": correlation_id,
                    "payload": {
                        "customer_id": order.customer_id,
                        "amount": order.amount
                    }
                }
            )

            response.raise_for_status()

            execution_steps.append({
                "system": "IBM MQ",
                "status": "SUCCESS"
            })

            await write_log(
                client,
                "ibm-mq",
                correlation_id,
                f"IBM MQ published message for order {order.order_id}"
            )


            # Successful transaction response
            return {
                "order_id": order.order_id,
                "correlation_id": correlation_id,
                "overall_status": "SUCCESS",
                "steps": execution_steps
            }


        except HTTPException:
            raise

        except httpx.HTTPError as exc:

            raise HTTPException(
                status_code=502,
                detail=f"Downstream simulator error: {str(exc)}"
            )


# Transaction investigation using correlation ID
@app.get("/transactions/{correlation_id}")
async def investigate_transaction(correlation_id: str):

    async with httpx.AsyncClient(timeout=10.0) as client:

        try:

            response = await client.get(
                f"{LOG_URL}/logs/search",
                params={
                    "correlation_id": correlation_id
                }
            )

            response.raise_for_status()

            log_result = response.json()

            return {
                "correlation_id": correlation_id,
                "total_log_records": log_result["total"],
                "logs": log_result["logs"]
            }

        except httpx.HTTPError as exc:

            raise HTTPException(
                status_code=502,
                detail=f"Log Service error: {str(exc)}"
            )
