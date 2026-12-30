from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
import httpx
import re

app = FastAPI(
    title="Enterprise AI Operations Dashboard",
    description="Monitor enterprise integration services, middleware and AI transaction diagnosis",
    version="2.0.0"
)

# --------------------------------------------------
# SERVICE CONFIGURATION
# --------------------------------------------------

SERVICES = {
    "WebMethods": "http://webmethods:8001/health",
    "IBM MQ": "http://ibm-mq:8002/health",
    "REST API": "http://rest-api:8003/health",
    "Log Service": "http://log-service:8004/health",
    "AI Diagnosis": "http://ai-diagnosis:8006/health"
}

AI_DIAGNOSIS_URL = "http://ai-diagnosis:8006"
MQ_URL = "http://ibm-mq:8002"
WEBMETHODS_URL = "http://webmethods:8001"


# --------------------------------------------------
# DASHBOARD HEALTH
# --------------------------------------------------

@app.get("/health")
async def health():
    return {
        "service": "Enterprise AI Operations Dashboard",
        "status": "UP",
        "version": "2.0.0"
    }


# --------------------------------------------------
# INTEGRATION SERVICE MONITORING
# --------------------------------------------------

@app.get("/dashboard/services")
async def service_status():
    results = {}

    async with httpx.AsyncClient(timeout=5.0) as client:
        for name, url in SERVICES.items():
            try:
                response = await client.get(url)
                response.raise_for_status()
                results[name] = {
                    "status": "UP",
                    "details": response.json()
                }
            except (httpx.HTTPError, ValueError) as exc:
                results[name] = {
                    "status": "DOWN",
                    "error": str(exc)
                }

    return results


# --------------------------------------------------
# MIDDLEWARE MONITORING
# --------------------------------------------------

@app.get("/dashboard/middleware")
async def middleware_status():
    results = {}

    endpoints = {
        "IBM MQ Statistics": f"{MQ_URL}/statistics",
        "webMethods Executions": f"{WEBMETHODS_URL}/executions"
    }

    async with httpx.AsyncClient(timeout=10.0) as client:
        for name, url in endpoints.items():
            try:
                response = await client.get(url)
                response.raise_for_status()
                results[name] = {
                    "status": "UP",
                    "details": response.json()
                }
            except (httpx.HTTPError, ValueError) as exc:
                results[name] = {
                    "status": "DOWN",
                    "error": str(exc)
                }

    return results


# --------------------------------------------------
# AI TRANSACTION DIAGNOSIS
# --------------------------------------------------

@app.get("/dashboard/diagnose/{correlation_id}")
async def diagnose_transaction(correlation_id: str):
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,100}", correlation_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid transaction correlation ID"
        )

    try:
        async with httpx.AsyncClient(timeout=180.0) as client:
            response = await client.get(
                f"{AI_DIAGNOSIS_URL}/ai/diagnose/{correlation_id}"
            )
            response.raise_for_status()
            return response.json()

    except httpx.HTTPStatusError as exc:
        raise HTTPException(
            status_code=exc.response.status_code,
            detail=exc.response.text
        )

    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=502,
            detail=f"AI diagnosis service connection failed: {str(exc)}"
        )


# --------------------------------------------------
# DASHBOARD USER INTERFACE
# --------------------------------------------------

@app.get("/", response_class=HTMLResponse)
async def dashboard():
    return """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Enterprise AI Operations Dashboard</title>

    <style>
        :root {
            color-scheme: dark;
            --page: #0b1120;
            --panel: #151f32;
            --panel-soft: #101a2b;
            --border: #29384f;
            --text: #e5edf8;
            --muted: #91a2ba;
            --blue: #60a5fa;
            --green: #4ade80;
            --red: #fb7185;
            --amber: #fbbf24;
        }

        * { box-sizing: border-box; }

        body {
            margin: 0;
            padding: 28px;
            font-family: Inter, Segoe UI, Arial, sans-serif;
            background: var(--page);
            color: var(--text);
        }

        .container { max-width: 1400px; margin: 0 auto; }

        header {
            display: flex;
            justify-content: space-between;
            align-items: flex-start;
            gap: 20px;
            margin-bottom: 26px;
        }

        h1 {
            margin: 0 0 8px;
            color: var(--blue);
            font-size: clamp(25px, 3vw, 34px);
        }

        h2 { margin: 0 0 18px; font-size: 20px; }
        h3 { margin: 18px 0 10px; font-size: 16px; }
        p { color: var(--muted); line-height: 1.55; }

        .subtitle { color: var(--muted); }
        .header-meta { color: var(--muted); font-size: 13px; text-align: right; }

        .grid {
            display: grid;
            grid-template-columns: repeat(12, minmax(0, 1fr));
            gap: 18px;
        }

        .panel {
            background: var(--panel);
            border: 1px solid var(--border);
            border-radius: 14px;
            padding: 22px;
            margin-bottom: 18px;
            min-width: 0;
        }

        .span-12 { grid-column: span 12; }
        .span-7 { grid-column: span 7; }
        .span-5 { grid-column: span 5; }

        .section-heading {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 12px;
            flex-wrap: wrap;
            margin-bottom: 16px;
        }

        .section-heading h2 { margin: 0; }

        .service-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
            gap: 12px;
        }

        .service-card, .metric-card {
            background: var(--panel-soft);
            border: 1px solid var(--border);
            border-radius: 10px;
            padding: 16px;
        }

        .service-name { font-weight: 700; margin-bottom: 12px; }
        .status { font-size: 13px; font-weight: 700; }
        .up { color: var(--green); }
        .down { color: var(--red); }
        .unknown { color: var(--amber); }

        .service-detail {
            color: var(--muted);
            font-size: 12px;
            margin-top: 9px;
            overflow-wrap: anywhere;
        }

        .metric-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(145px, 1fr));
            gap: 12px;
        }

        .metric-label { color: var(--muted); font-size: 12px; margin-bottom: 8px; }
        .metric-value { font-size: 23px; font-weight: 700; }
        .metric-note { color: var(--muted); font-size: 12px; margin-top: 5px; }

        .queue-list { display: grid; gap: 12px; }

        .queue-row {
            background: var(--panel-soft);
            border: 1px solid var(--border);
            border-radius: 9px;
            padding: 12px;
        }

        .queue-top {
            display: flex;
            justify-content: space-between;
            gap: 12px;
            margin-bottom: 9px;
            font-size: 13px;
        }

        .bar {
            height: 8px;
            background: #26364d;
            border-radius: 99px;
            overflow: hidden;
        }

        .bar-fill {
            height: 100%;
            background: var(--blue);
            border-radius: 99px;
            width: 0%;
        }

        .controls {
            display: flex;
            flex-wrap: wrap;
            gap: 10px;
            align-items: center;
        }

        input {
            flex: 1;
            min-width: 220px;
            padding: 12px 14px;
            border-radius: 8px;
            border: 1px solid #40516b;
            background: var(--panel-soft);
            color: var(--text);
            font-size: 14px;
        }

        button {
            padding: 12px 16px;
            border: 0;
            border-radius: 8px;
            background: #2563eb;
            color: white;
            font-weight: 700;
            cursor: pointer;
        }

        button:hover { background: #1d4ed8; }
        button:disabled { opacity: .55; cursor: wait; }

        .secondary-button { background: #334155; }
        .secondary-button:hover { background: #475569; }

        .result {
            margin-top: 16px;
            padding: 16px;
            background: var(--panel-soft);
            border: 1px solid var(--border);
            border-radius: 9px;
            line-height: 1.6;
            overflow-wrap: anywhere;
        }

        .diagnosis-meta {
            display: flex;
            flex-wrap: wrap;
            gap: 10px;
            margin-bottom: 14px;
        }

        .tag {
            display: inline-block;
            padding: 5px 9px;
            border: 1px solid var(--border);
            border-radius: 99px;
            color: var(--muted);
            font-size: 12px;
        }

        .diagnosis-text { white-space: pre-wrap; }

        table {
            width: 100%;
            border-collapse: collapse;
            font-size: 13px;
        }

        th, td {
            padding: 11px 9px;
            text-align: left;
            border-bottom: 1px solid var(--border);
            vertical-align: top;
        }

        th { color: var(--muted); font-weight: 600; }
        td { overflow-wrap: anywhere; }

        .table-wrap { overflow-x: auto; }
        .muted { color: var(--muted); }
        .error-text { color: var(--red); }
        .empty { color: var(--muted); font-size: 13px; padding: 10px 0; }

        .footer {
            text-align: center;
            color: #71829a;
            margin: 24px 0 8px;
            font-size: 12px;
        }

        @media (max-width: 850px) {
            .span-7, .span-5 { grid-column: span 12; }
        }

        @media (max-width: 600px) {
            body { padding: 14px; }
            header { flex-direction: column; }
            .header-meta { text-align: left; }
            .controls { flex-direction: column; align-items: stretch; }
            input, button { width: 100%; }
            .panel { padding: 16px; }
        }
    </style>
</head>

<body>
<div class="container">

    <header>
        <div>
            <h1>Enterprise AI Operations</h1>
            <div class="subtitle">Integration platform monitoring and AI-powered transaction diagnosis</div>
        </div>
        <div class="header-meta">
            <div>LOCAL ENTERPRISE INTEGRATION SIMULATOR</div>
            <div id="dashboardUpdated">Waiting for first refresh</div>
        </div>
    </header>

    <!-- SERVICE HEALTH -->
    <section class="panel">
        <div class="section-heading">
            <h2>Integration Service Health</h2>
            <button id="refreshButton" onclick="refreshAll()">Refresh Dashboard</button>
        </div>
        <div id="services" class="service-grid">
            <div class="empty">Loading service health...</div>
        </div>
    </section>

    <div class="grid">
        <!-- IBM MQ -->
        <section class="panel span-7">
            <div class="section-heading">
                <h2>IBM MQ Monitoring</h2>
                <span id="mqStatus" class="tag">Loading</span>
            </div>
            <div id="mqMetrics" class="metric-grid">
                <div class="empty">Loading MQ statistics...</div>
            </div>
            <h3>Queue Depths</h3>
            <div id="queueStats" class="queue-list">
                <div class="empty">Loading queues...</div>
            </div>
        </section>

        <!-- WEBMETHODS -->
        <section class="panel span-5">
            <div class="section-heading">
                <h2>webMethods Monitoring</h2>
                <span id="wmStatus" class="tag">Loading</span>
            </div>
            <div id="wmMetrics" class="metric-grid">
                <div class="empty">Loading execution statistics...</div>
            </div>
            <h3>Recent Executions</h3>
            <div id="wmExecutions" class="table-wrap">
                <div class="empty">Loading execution history...</div>
            </div>
        </section>

        <!-- AI DIAGNOSIS -->
        <section class="panel span-12">
            <h2>AI Transaction Diagnosis</h2>
            <p>Enter a transaction correlation ID to retrieve its logs and investigate the transaction using the local Qwen model and LangGraph workflow.</p>
            <div class="controls">
                <input id="correlationId" type="text" value="ORD-1002" placeholder="Enter transaction correlation ID">
                <button id="diagnoseButton" onclick="diagnose()">Diagnose Transaction</button>
                <button class="secondary-button" onclick="clearDiagnosis()">Clear</button>
            </div>
            <div id="diagnosis" class="result">
                Diagnosis results will appear here.
            </div>
        </section>
    </div>

    <div class="footer">
        Enterprise AI Operations | Local AI Integration Platform | Dashboard refresh interval: 30 seconds
    </div>
</div>

<script>
    function escapeHtml(value) {
        return String(value ?? "").replace(/[&<>"']/g, character => ({
            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;",
            "'": "&#39;"
        })[character]);
    }

    function statusClass(status) {
        return status === "UP" ? "up" : "down";
    }

    async function loadServices() {
        const container = document.getElementById("services");
        const button = document.getElementById("refreshButton");
        button.disabled = true;
        container.textContent = "Checking integration services...";

        try {
            const response = await fetch("/dashboard/services");
            if (!response.ok) throw new Error("Unable to retrieve service status");

            const data = await response.json();
            container.innerHTML = "";

            for (const [name, details] of Object.entries(data)) {
                const isUp = details.status === "UP";
                const card = document.createElement("div");
                card.className = "service-card";

                const nameElement = document.createElement("div");
                nameElement.className = "service-name";
                nameElement.textContent = name;

                const statusElement = document.createElement("div");
                statusElement.className = "status " + (isUp ? "up" : "down");
                statusElement.textContent = isUp ? "● ONLINE" : "● OFFLINE";

                const detailElement = document.createElement("div");
                detailElement.className = "service-detail";
                detailElement.textContent = isUp
                    ? "Health endpoint responding"
                    : (details.error || "Service unavailable");

                card.append(nameElement, statusElement, detailElement);
                container.appendChild(card);
            }

            document.getElementById("dashboardUpdated").textContent =
                "Last refreshed: " + new Date().toLocaleTimeString();

        } catch (error) {
            container.innerHTML = '<div class="error-text">Service health error: ' +
                escapeHtml(error.message) + '</div>';
        } finally {
            button.disabled = false;
        }
    }

    async function loadMiddleware() {
        try {
            const response = await fetch("/dashboard/middleware");
            if (!response.ok) throw new Error("Unable to retrieve middleware statistics");

            const data = await response.json();

            renderMq(data["IBM MQ Statistics"]);
            renderWebMethods(data["webMethods Executions"]);

        } catch (error) {
            document.getElementById("mqMetrics").innerHTML =
                '<div class="error-text">' + escapeHtml(error.message) + '</div>';
            document.getElementById("queueStats").innerHTML = "";
            document.getElementById("wmMetrics").innerHTML =
                '<div class="error-text">' + escapeHtml(error.message) + '</div>';
            document.getElementById("wmExecutions").innerHTML = "";
        }
    }

    function renderMq(result) {
        const metrics = document.getElementById("mqMetrics");
        const queues = document.getElementById("queueStats");
        const status = document.getElementById("mqStatus");

        if (!result || result.status !== "UP") {
            status.textContent = "OFFLINE";
            status.className = "tag down";
            metrics.innerHTML = '<div class="error-text">' +
                escapeHtml(result?.error || "MQ statistics unavailable") + '</div>';
            queues.innerHTML = "";
            return;
        }

        const mq = result.details || {};
        const consumer = mq.consumer || {};
        const queueStats = mq.queue_statistics || {};

        status.textContent = "ONLINE";
        status.className = "tag up";

        metrics.innerHTML = `
            <div class="metric-card">
                <div class="metric-label">Queue Manager</div>
                <div class="metric-value">${escapeHtml(mq.queue_manager || "N/A")}</div>
            </div>
            <div class="metric-card">
                <div class="metric-label">Consumer Status</div>
                <div class="metric-value ${consumer.status === "CONNECTED" ? "up" : "down"}">
                    ${escapeHtml(consumer.status || "UNKNOWN")}
                </div>
                <div class="metric-note">${escapeHtml(consumer.consumer_id || "")}</div>
            </div>
            <div class="metric-card">
                <div class="metric-label">Monitored Queues</div>
                <div class="metric-value">${Object.keys(queueStats).length}</div>
            </div>
        `;

        const entries = Object.entries(queueStats);
        if (!entries.length) {
            queues.innerHTML = '<div class="empty">No queue statistics returned.</div>';
            return;
        }

        queues.innerHTML = entries.map(([name, queue]) => {
            const depth = Number(queue.current_depth || 0);
            const max = Number(queue.max_depth || 0);
            const percent = max > 0 ? Math.min(100, (depth / max) * 100) : 0;

            return `
                <div class="queue-row">
                    <div class="queue-top">
                        <strong>${escapeHtml(name)}</strong>
                        <span>${depth} / ${max}</span>
                    </div>
                    <div class="bar">
                        <div class="bar-fill" style="width:${percent}%"></div>
                    </div>
                </div>
            `;
        }).join("");
    }

    function renderWebMethods(result) {
        const metrics = document.getElementById("wmMetrics");
        const executionsContainer = document.getElementById("wmExecutions");
        const status = document.getElementById("wmStatus");

        if (!result || result.status !== "UP") {
            status.textContent = "OFFLINE";
            status.className = "tag down";
            metrics.innerHTML = '<div class="error-text">' +
                escapeHtml(result?.error || "Execution statistics unavailable") + '</div>';
            executionsContainer.innerHTML = "";
            return;
        }

        const details = result.details || {};
        const executions = Array.isArray(details.executions) ? details.executions : [];

        status.textContent = "ONLINE";
        status.className = "tag up";

        metrics.innerHTML = `
            <div class="metric-card">
                <div class="metric-label">Total Executions</div>
                <div class="metric-value">${Number(details.count || executions.length)}</div>
            </div>
            <div class="metric-card">
                <div class="metric-label">Returned Records</div>
                <div class="metric-value">${executions.length}</div>
            </div>
        `;

        if (!executions.length) {
            executionsContainer.innerHTML =
                '<div class="empty">No webMethods executions recorded yet.</div>';
            return;
        }

        const recent = executions.slice(-8).reverse();
        executionsContainer.innerHTML = `
            <table>
                <thead>
                    <tr>
                        <th>Correlation ID</th>
                        <th>Status</th>
                        <th>Execution Time</th>
                    </tr>
                </thead>
                <tbody>
                    ${recent.map(item => `
                        <tr>
                            <td>${escapeHtml(item.correlation_id || "N/A")}</td>
                            <td class="${item.status === "SUCCESS" ? "up" : "down"}">
                                ${escapeHtml(item.status || "UNKNOWN")}
                            </td>
                            <td>${escapeHtml(item.execution_time_ms ?? "N/A")} ms</td>
                        </tr>
                    `).join("")}
                </tbody>
            </table>
        `;
    }

    async function diagnose() {
        const id = document.getElementById("correlationId").value.trim();
        const output = document.getElementById("diagnosis");
        const button = document.getElementById("diagnoseButton");

        if (!id) {
            output.textContent = "Please enter a transaction correlation ID.";
            return;
        }

        button.disabled = true;
        output.textContent = "Analysing transaction logs using the local AI model. Please wait...";

        try {
            const response = await fetch(
                "/dashboard/diagnose/" + encodeURIComponent(id)
            );
            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.detail || "AI diagnosis failed");
            }

            const meta = document.createElement("div");
            meta.className = "diagnosis-meta";

            [
                "Correlation ID: " + (data.correlation_id || id),
                "Log records: " + (data.total_log_records ?? "N/A"),
                "Status: " + (data.transaction_status || "N/A"),
                "Framework: " + (data.framework || "N/A"),
                "Model: " + (data.model || "N/A")
            ].forEach(value => {
                const tag = document.createElement("span");
                tag.className = "tag";
                tag.textContent = value;
                meta.appendChild(tag);
            });

            const text = document.createElement("div");
            text.className = "diagnosis-text";
            text.textContent = data.diagnosis || "No diagnosis text was returned.";

            output.replaceChildren(meta, text);

            if (data.error) {
                const error = document.createElement("p");
                error.className = "error-text";
                error.textContent = "Workflow error: " + data.error;
                output.appendChild(error);
            }

        } catch (error) {
            output.textContent = "Diagnosis Error: " + error.message;
        } finally {
            button.disabled = false;
        }
    }

    function clearDiagnosis() {
        document.getElementById("diagnosis").textContent =
            "Diagnosis results will appear here.";
        document.getElementById("correlationId").value = "";
    }

    async function refreshAll() {
        await Promise.all([loadServices(), loadMiddleware()]);
    }

    refreshAll();
    setInterval(refreshAll, 30000);
</script>
</body>
</html>
"""
