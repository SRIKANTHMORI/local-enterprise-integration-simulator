
import os
import httpx


WEBMETHODS_URL = os.getenv(
    "WEBMETHODS_URL",
    "http://127.0.0.1:8001"
)

MQ_URL = os.getenv(
    "MQ_URL",
    "http://127.0.0.1:8002"
)


async def check_webmethods_health():

    async with httpx.AsyncClient(timeout=10.0) as client:

        response = await client.get(
            f"{WEBMETHODS_URL}/health"
        )

        response.raise_for_status()

        return response.json()


async def get_webmethods_executions(correlation_id: str):

    async with httpx.AsyncClient(timeout=10.0) as client:

        response = await client.get(
            f"{WEBMETHODS_URL}/executions"
        )

        response.raise_for_status()

        data = response.json()

        executions = [
            item
            for item in data.get("executions", [])
            if item.get("correlation_id") == correlation_id
        ]

        return {
            "correlation_id": correlation_id,
            "executions": executions
        }


async def check_mq_health():

    async with httpx.AsyncClient(timeout=10.0) as client:

        response = await client.get(
            f"{MQ_URL}/health"
        )

        response.raise_for_status()

        return response.json()


async def get_mq_consumer_status():

    async with httpx.AsyncClient(timeout=10.0) as client:

        response = await client.get(
            f"{MQ_URL}/consumer/status"
        )

        response.raise_for_status()

        return response.json()


async def get_mq_statistics():

    async with httpx.AsyncClient(timeout=10.0) as client:

        response = await client.get(
            f"{MQ_URL}/statistics"
        )

        response.raise_for_status()

        return response.json()


async def get_mq_dead_letter_messages(correlation_id: str):

    async with httpx.AsyncClient(timeout=10.0) as client:

        response = await client.get(
            f"{MQ_URL}/messages/SYSTEM.DEAD.LETTER.QUEUE"
        )

        response.raise_for_status()

        data = response.json()

        messages = [
            message
            for message in data.get("messages", [])
            if message.get("correlation_id") == correlation_id
        ]

        return {
            "correlation_id": correlation_id,
            "dead_letter_messages": messages
        }
