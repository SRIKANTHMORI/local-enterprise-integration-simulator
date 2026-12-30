
import os
import re
import httpx

from typing import TypedDict, Literal

from langchain_core.prompts import ChatPromptTemplate
from langchain_ollama import ChatOllama

from langgraph.graph import StateGraph, START, END

from simulators.ai_diagnosis.graph.diagnostics import (
    check_webmethods_health,
    get_webmethods_executions,
    check_mq_health,
    get_mq_consumer_status,
    get_mq_statistics,
    get_mq_dead_letter_messages
)


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

LOG_URL = os.getenv("LOG_URL", "http://127.0.0.1:8004")

OLLAMA_URL = os.getenv(
    "OLLAMA_URL",
    "http://127.0.0.1:11434"
)

OLLAMA_MODEL = os.getenv(
    "OLLAMA_MODEL",
    "qwen2.5:1.5b"
)


# --------------------------------------------------
# AGENT STATE
# --------------------------------------------------

class AgentState(TypedDict):

    correlation_id: str
    logs: str
    total_log_records: int

    transaction_status: str
    failing_system: str

    diagnostic_evidence: str
    diagnosis: str

    error: str


# --------------------------------------------------
# LANGCHAIN MODEL
# --------------------------------------------------

llm = ChatOllama(
    model=OLLAMA_MODEL,
    base_url=OLLAMA_URL,
    temperature=0
)


diagnosis_prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        """
You are an enterprise integration support engineer.

Analyse the transaction logs and diagnostic evidence.

Provide:

1. Transaction health.
2. Systems involved.
3. Processing sequence using timestamps.
4. Confirmed errors.
5. Probable root cause.
6. Recommended corrective actions.

Rules:
- Use only supplied evidence.
- Clearly distinguish facts from assumptions.
- Never invent a failure.
- Never claim message consumption without evidence.
- Do not recommend changing system state automatically.
"""
    ),
    (
        "human",
        """
Correlation ID: {correlation_id}

Transaction logs:
{logs}

Diagnostic evidence:
{diagnostic_evidence}
"""
    )
])

diagnosis_chain = diagnosis_prompt | llm


# --------------------------------------------------
# NODE 1: RETRIEVE LOGS
# --------------------------------------------------

async def retrieve_logs(state: AgentState):

    correlation_id = state["correlation_id"]

    try:

        async with httpx.AsyncClient(timeout=30.0) as client:

            response = await client.get(
                f"{LOG_URL}/logs/search",
                params={"correlation_id": correlation_id}
            )

            response.raise_for_status()

            records = response.json().get("logs", [])

        # Sort timestamped log messages chronologically
        def timestamp_from_record(record):
            message = record.get("message", "")
            match = re.search(
                r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:\+00:00|Z)",
                message
            )
            return match.group(0) if match else "9999"

        records.sort(key=timestamp_from_record)

        log_text = "\n".join(
            f"Source: {record['source']} | "
            f"Message: {record['message']}"
            for record in records
        )

        return {
            "logs": log_text,
            "total_log_records": len(records),
            "transaction_status": "PENDING",
            "failing_system": "UNKNOWN",
            "diagnostic_evidence": "",
            "diagnosis": "",
            "error": ""
        }

    except Exception as exc:

        return {
            "logs": "",
            "total_log_records": 0,
            "transaction_status": "UNKNOWN",
            "error": str(exc)
        }


# --------------------------------------------------
# NODE 2: DETECT FAILURE
# --------------------------------------------------

def detect_failure(state: AgentState):

    if state.get("error") or not state.get("logs"):

        return {
            "transaction_status": "UNKNOWN",
            "failing_system": "UNKNOWN"
        }

    failure_pattern = re.compile(
        r"\b(ERROR|FAILED|FAILURE|TIMEOUT|EXCEPTION)\b",
        re.IGNORECASE
    )

    failed_lines = [
        line
        for line in state["logs"].splitlines()
        if failure_pattern.search(line)
    ]

    if not failed_lines:

        return {
            "transaction_status": "HEALTHY",
            "failing_system": "NONE",
            "diagnostic_evidence": "No explicit failure indicators found in retrieved logs."
        }

    evidence = "\n".join(failed_lines)

    source_pattern = re.compile(
        r"Source:\s*([^|]+)"
    )

    sources = [
        source_pattern.search(line).group(1).strip()
        for line in failed_lines
        if source_pattern.search(line)
    ]

    failing_system = sources[0] if sources else "UNKNOWN"

    return {
        "transaction_status": "FAILED",
        "failing_system": failing_system,
        "diagnostic_evidence": evidence
    }


# --------------------------------------------------
# NODE 3: INVESTIGATE WEBMETHODS
# --------------------------------------------------

async def investigate_webmethods(state: AgentState):

    evidence = []

    try:

        health = await check_webmethods_health()

        evidence.append(
            f"webMethods health: {health}"
        )

        executions = await get_webmethods_executions(
            state["correlation_id"]
        )

        evidence.append(
            f"webMethods executions: {executions}"
        )

    except Exception as exc:

        evidence.append(
            f"webMethods diagnostic error: {str(exc)}"
        )

    return {
        "diagnostic_evidence": (
            state.get("diagnostic_evidence", "")
            + "\n"
            + "\n".join(evidence)
        )
    }


# --------------------------------------------------
# NODE 4: INVESTIGATE IBM MQ
# --------------------------------------------------

async def investigate_mq(state: AgentState):

    evidence = []

    checks = [
        ("MQ health", check_mq_health),
        ("MQ consumer", get_mq_consumer_status),
        ("MQ statistics", get_mq_statistics)
    ]

    for name, operation in checks:

        try:

            result = await operation()

            evidence.append(
                f"{name}: {result}"
            )

        except Exception as exc:

            evidence.append(
                f"{name} diagnostic error: {str(exc)}"
            )

    try:

        dlq = await get_mq_dead_letter_messages(
            state["correlation_id"]
        )

        evidence.append(
            f"MQ dead-letter messages: {dlq}"
        )

    except Exception as exc:

        evidence.append(
            f"MQ DLQ diagnostic error: {str(exc)}"
        )

    return {
        "diagnostic_evidence": (
            state.get("diagnostic_evidence", "")
            + "\n"
            + "\n".join(evidence)
        )
    }


# --------------------------------------------------
# NODE 5: ROUTING
# --------------------------------------------------

def route_investigation(
    state: AgentState
) -> Literal["webmethods", "mq", "general"]:

    if state["transaction_status"] == "UNKNOWN":
        return "general"

    system = state.get("failing_system", "").lower()

    if "webmethods" in system:
        return "webmethods"

    if "mq" in system or "ibm-mq" in system:
        return "mq"

    return "general"


# --------------------------------------------------
# NODE 6: GENERAL INVESTIGATION
# --------------------------------------------------

def general_investigation(state: AgentState):

    return {
        "diagnostic_evidence": (
            state.get("diagnostic_evidence", "")
            + "\nNo dedicated system investigation selected."
        )
    }


# --------------------------------------------------
# NODE 7: GENERATE FINAL DIAGNOSIS
# --------------------------------------------------

async def generate_diagnosis(state: AgentState):

    if state.get("transaction_status") == "UNKNOWN":

        return {
            "diagnosis": (
                "Transaction status UNKNOWN.\n"
                f"Investigation details: {state.get('error', 'Insufficient evidence')}"
            )
        }

    try:

        result = await diagnosis_chain.ainvoke({
            "correlation_id": state["correlation_id"],
            "logs": state["logs"],
            "diagnostic_evidence": state["diagnostic_evidence"]
        })

        return {
            "diagnosis": result.content
        }

    except Exception as exc:

        return {
            "diagnosis": f"AI diagnosis failed: {str(exc)}"
        }


# --------------------------------------------------
# BUILD LANGGRAPH
# --------------------------------------------------

builder = StateGraph(AgentState)

builder.add_node("retrieve_logs", retrieve_logs)
builder.add_node("detect_failure", detect_failure)

builder.add_node(
    "investigate_webmethods",
    investigate_webmethods
)

builder.add_node(
    "investigate_mq",
    investigate_mq
)

builder.add_node(
    "general_investigation",
    general_investigation
)

builder.add_node(
    "generate_diagnosis",
    generate_diagnosis
)


builder.add_edge(START, "retrieve_logs")

builder.add_edge(
    "retrieve_logs",
    "detect_failure"
)

builder.add_conditional_edges(
    "detect_failure",
    route_investigation,
    {
        "webmethods": "investigate_webmethods",
        "mq": "investigate_mq",
        "general": "general_investigation"
    }
)

builder.add_edge(
    "investigate_webmethods",
    "generate_diagnosis"
)

builder.add_edge(
    "investigate_mq",
    "generate_diagnosis"
)

builder.add_edge(
    "general_investigation",
    "generate_diagnosis"
)

builder.add_edge(
    "generate_diagnosis",
    END
)


transaction_graph = builder.compile()


# --------------------------------------------------
# PUBLIC ENTRY POINT
# --------------------------------------------------

async def run_transaction_diagnosis(correlation_id: str):

    initial_state = {
        "correlation_id": correlation_id,
        "logs": "",
        "total_log_records": 0,
        "transaction_status": "PENDING",
        "failing_system": "UNKNOWN",
        "diagnostic_evidence": "",
        "diagnosis": "",
        "error": ""
    }

    return await transaction_graph.ainvoke(initial_state)
