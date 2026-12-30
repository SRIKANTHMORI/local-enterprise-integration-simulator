
from collections import deque
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel


app = FastAPI(
    title="Local IBM MQ Simulator",
    description="Simulates IBM MQ queue manager and message processing",
    version="1.0.0"
)

QUEUE_MANAGER = "QM_DEV"
MAX_DEPTH = 1000

# In-memory queues
QUEUES = {
    "ORDER.REQUEST.Q": deque(),
    "ORDER.RESPONSE.Q": deque(),
    "SYSTEM.DEAD.LETTER.QUEUE": deque()
}

CONSUMER = {
    "consumer_id": "ORDER.CONSUMER.01",
    "status": "CONNECTED"
}


class MessageRequest(BaseModel):
    order_id: str
    correlation_id: str
    payload: dict


class ConsumerRequest(BaseModel):
    status: str


def timestamp():
    return datetime.now(timezone.utc).isoformat()


@app.get("/health")
def health():
    return {
        "queue_manager": QUEUE_MANAGER,
        "status": "RUNNING",
        "timestamp": timestamp()
    }


@app.get("/queue-managers")
def queue_managers():
    return {
        "queue_managers": [
            {
                "name": QUEUE_MANAGER,
                "status": "RUNNING"
            }
        ]
    }


@app.get("/queues")
def get_queues():
    return {
        "queue_manager": QUEUE_MANAGER,
        "queues": [
            {
                "queue_name": name,
                "current_depth": len(messages),
                "max_depth": MAX_DEPTH
            }
            for name, messages in QUEUES.items()
        ]
    }


@app.get("/queues/{queue_name}")
def get_queue(queue_name: str):
    if queue_name not in QUEUES:
        raise HTTPException(404, "Queue not found")

    return {
        "queue_name": queue_name,
        "current_depth": len(QUEUES[queue_name]),
        "max_depth": MAX_DEPTH
    }


@app.post("/messages/put")
def put_message(message: MessageRequest):

    queue = QUEUES["ORDER.REQUEST.Q"]

    if len(queue) >= MAX_DEPTH:
        raise HTTPException(503, "Queue maximum depth reached")

    message_record = {
        "message_id": str(uuid4()),
        "order_id": message.order_id,
        "correlation_id": message.correlation_id,
        "payload": message.payload,
        "status": "PENDING",
        "timestamp": timestamp()
    }

    queue.append(message_record)

    return {
        "status": "SUCCESS",
        "message": "Message placed successfully",
        "message_id": message_record["message_id"],
        "correlation_id": message.correlation_id,
        "current_depth": len(queue)
    }


@app.get("/messages/{queue_name}")
def browse_messages(queue_name: str):

    if queue_name not in QUEUES:
        raise HTTPException(404, "Queue not found")

    return {
        "queue_name": queue_name,
        "messages": list(QUEUES[queue_name]),
        "current_depth": len(QUEUES[queue_name])
    }


@app.get("/consumer/status")
def consumer_status():
    return CONSUMER


@app.put("/consumer/status")
def update_consumer(request: ConsumerRequest):

    status = request.status.upper()

    if status not in ["CONNECTED", "DISCONNECTED"]:
        raise HTTPException(
            400,
            "Status must be CONNECTED or DISCONNECTED"
        )

    CONSUMER["status"] = status

    return {
        "consumer": CONSUMER,
        "updated": True
    }


@app.post("/messages/process")
def process_message(simulate_failure: bool = False):

    queue = QUEUES["ORDER.REQUEST.Q"]

    if CONSUMER["status"] != "CONNECTED":
        raise HTTPException(
            503,
            "Message consumer is disconnected"
        )

    if not queue:
        raise HTTPException(
            404,
            "No messages available"
        )

    message = queue.popleft()

    if simulate_failure:
        message["status"] = "FAILED"
        message["error"] = "Order processing failed"
        message["processed_at"] = timestamp()

        QUEUES["SYSTEM.DEAD.LETTER.QUEUE"].append(message)

        return {
            "status": "FAILED",
            "message": "Message moved to dead-letter queue",
            "correlation_id": message["correlation_id"]
        }

    message["status"] = "PROCESSED"
    message["processed_at"] = timestamp()

    QUEUES["ORDER.RESPONSE.Q"].append(message)

    return {
        "status": "SUCCESS",
        "message": "Message processed successfully",
        "correlation_id": message["correlation_id"]
    }


@app.get("/statistics")
def statistics():

    return {
        "queue_manager": QUEUE_MANAGER,
        "consumer": CONSUMER,
        "queue_statistics": {
            name: {
                "current_depth": len(messages),
                "max_depth": MAX_DEPTH
            }
            for name, messages in QUEUES.items()
        },
        "timestamp": timestamp()
    }
