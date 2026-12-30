
from fastapi import FastAPI, HTTPException

from simulators.ai_diagnosis.graph.workflow import (
    run_transaction_diagnosis
)


app = FastAPI(
    title="Enterprise AI Diagnosis Service",
    description="LangGraph-powered enterprise transaction diagnosis",
    version="3.0.0"
)


@app.get("/health")
async def health():

    return {
        "service": "AI Diagnosis Service",
        "status": "UP",
        "framework": "LangGraph + LangChain",
        "model": "qwen2.5:1.5b"
    }


@app.get("/ai/diagnose/{correlation_id}")
async def diagnose_transaction(correlation_id: str):

    try:

        result = await run_transaction_diagnosis(
            correlation_id
        )

        return {
            "correlation_id": result["correlation_id"],
            "total_log_records": result["total_log_records"],
            "transaction_status": result["transaction_status"],
            "framework": "LangGraph + LangChain",
            "model": "qwen2.5:1.5b",
            "diagnosis": result["diagnosis"],
            "error": result.get("error", "")
        }

    except Exception as exc:

        raise HTTPException(
            status_code=500,
            detail=f"Transaction diagnosis failed: {str(exc)}"
        )
