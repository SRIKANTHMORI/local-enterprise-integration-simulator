
from pathlib import Path
from fastapi import FastAPI, HTTPException, Query

app = FastAPI(
    title="Local Enterprise Log Search Service",
    description="Searches simulated enterprise application logs",
    version="1.0.0"
)

LOG_DIRECTORY = (
    Path(__file__).resolve().parents[2] / "data" / "logs"
)

LOG_FILES = {
    "webmethods": "webmethods.log",
    "ibm-mq": "ibm-mq.log",
    "api-gateway": "api-gateway.log",
    "application": "application.log"
}


@app.get("/health")
def health():
    return {
        "service": "Centralized Log Search",
        "status": "UP",
        "log_directory": str(LOG_DIRECTORY)
    }


@app.get("/sources")
def get_sources():
    return {
        "sources": list(LOG_FILES.keys())
    }

from datetime import datetime, timezone
from pydantic import BaseModel


class LogEvent(BaseModel):
    source: str
    level: str = "INFO"
    correlation_id: str
    message: str


@app.post("/logs/ingest")
def ingest_log(event: LogEvent):

    if event.source not in LOG_FILES:
        raise HTTPException(404, "Log source not found")

    timestamp = datetime.now(timezone.utc).isoformat()

    log_line = (
        f"{timestamp} {event.level.upper()} "
        f"[{event.correlation_id}] {event.message}\n"
    )

    log_file = LOG_DIRECTORY / LOG_FILES[event.source]

    LOG_DIRECTORY.mkdir(parents=True, exist_ok=True)

    with log_file.open("a", encoding="utf-8") as file:
        file.write(log_line)

    return {
        "status": "LOGGED",
        "correlation_id": event.correlation_id,
        "source": event.source
    }


@app.get("/logs/search")
def search_logs(
    correlation_id: str | None = None,
    level: str | None = None,
    source: str | None = None,
    keyword: str | None = None,
    limit: int = Query(default=100, ge=1, le=500)
):

    selected_sources = (
        [source] if source else list(LOG_FILES.keys())
    )

    records = []

    for source_name in selected_sources:

        if source_name not in LOG_FILES:
            raise HTTPException(404, "Log source not found")

        log_file = LOG_DIRECTORY / LOG_FILES[source_name]

        if not log_file.exists():
            continue

        with log_file.open(encoding="utf-8") as file:

            for line_number, line in enumerate(file, start=1):

                line = line.strip()

                if not line:
                    continue

                if correlation_id and correlation_id not in line:
                    continue

                if level and f" {level.upper()} " not in line:
                    continue

                if keyword and keyword.lower() not in line.lower():
                    continue

                records.append({
                    "source": source_name,
                    "line_number": line_number,
                    "message": line
                })

    return {
        "total": len(records),
        "correlation_id": correlation_id,
        "logs": records[:limit]
    }


@app.get("/logs/summary")
def log_summary():

    summary = {}

    for source_name, filename in LOG_FILES.items():

        path = LOG_DIRECTORY / filename

        if not path.exists():
            summary[source_name] = {"total": 0}
            continue

        lines = path.read_text(encoding="utf-8").splitlines()

        summary[source_name] = {
            "total": len(lines),
            "errors": sum(" ERROR " in line for line in lines),
            "warnings": sum(" WARN " in line for line in lines),
            "info": sum(" INFO " in line for line in lines)
        }

    return {"summary": summary}

