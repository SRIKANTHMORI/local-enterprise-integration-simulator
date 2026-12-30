# Local Enterprise Integration Simulator with AI Operations Dashboard

A hands-on, locally runnable enterprise integration environment that simulates common middleware and application components, then uses **LangChain, LangGraph and a local Ollama model** to investigate transaction logs.

The project is designed for developers, integration engineers and architects who want to explore integration patterns, middleware operations, observability and AI-assisted incident diagnosis without needing access to commercial enterprise platforms.

> This is a learning and demonstration project. The services are lightweight simulators, not production replacements for webMethods, IBM MQ or an enterprise API platform.

---

## 1. What this project covers

The solution brings together seven services:

| Component | What it demonstrates | Default port |
|---|---|---:|
| webMethods simulator | Integration Server-style health, service execution and execution history | 8001 |
| IBM MQ simulator | Queue manager, queues, message publishing, consumer status and dead-letter queue behaviour | 8002 |
| REST API simulator | Example business APIs such as orders, payments, inventory and customers | 8003 |
| Log Service | Central log ingestion, search and summary | 8004 (container network) |
| Transaction Orchestrator | Coordinates a sample order flow across REST, webMethods and MQ | 8005 |
| AI Diagnosis Service | LangChain + LangGraph workflow using a local Ollama model to analyse transaction logs and gather diagnostic evidence | 8006 |
| Enterprise Dashboard | Service health, MQ queue statistics, webMethods execution history and AI transaction diagnosis | 8007 |

### High-level transaction flow

1. A sample order request is sent to the Transaction Orchestrator.
2. The orchestrator calls the REST API simulator.
3. It invokes the webMethods simulator.
4. It publishes a message to the IBM MQ simulator.
5. Relevant events are sent to the Log Service.
6. The AI Diagnosis Service retrieves logs for a correlation ID, classifies the transaction and, where applicable, gathers read-only diagnostic information from webMethods or IBM MQ.
7. The Dashboard presents service health, middleware statistics and the AI diagnosis.

The exact sequence and outcome depend on the request and the simulator implementation. A message being published to a queue does not, by itself, prove that a consumer processed it.

---

## 2. Architecture

```mermaid
flowchart TD
    User[Developer / User] --> Dashboard[Enterprise Dashboard :8007]
    Dashboard --> WM[webMethods Simulator :8001]
    Dashboard --> MQ[IBM MQ Simulator :8002]
    Dashboard --> REST[REST API Simulator :8003]
    Dashboard --> Logs[Log Service :8004]
    Dashboard --> AI[AI Diagnosis :8006]

    Orchestrator[Transaction Orchestrator :8005] --> REST
    Orchestrator --> WM
    Orchestrator --> MQ
    Orchestrator --> Logs

    AI --> Logs
    AI --> WM
    AI --> MQ
    AI --> Ollama[Local Ollama Model]

    subgraph Docker Network
      Dashboard
      WM
      MQ
      REST
      Logs
      Orchestrator
      AI
    end
```

All application services run as Docker Compose containers on a shared bridge network. Ollama runs locally on the host/WSL environment and is reached by the AI Diagnosis container through the configured `OLLAMA_URL`.

---

## 3. Technology stack

- **Python** – service and API implementation
- **FastAPI** – REST endpoints and dashboard backend
- **Uvicorn** – ASGI application server
- **Docker and Docker Compose** – local multi-service environment
- **httpx** – asynchronous HTTP communication between services
- **LangChain** – prompt and model integration
- **LangGraph** – stateful diagnostic workflow and conditional routing
- **Ollama** – local model runtime
- **Qwen 2.5 1.5B** – default local chat model

The default model can be changed through the `OLLAMA_MODEL` environment variable, provided the selected model is available in Ollama.

---

## 4. Prerequisites

Install the following on your computer:

1. Git
2. Docker Desktop with Docker Compose (recommended on Windows), or Docker Engine and the Compose plugin on Linux
3. Python 3.11 or later for local development (the Docker image uses its own Python runtime)
4. Ollama
5. A terminal: PowerShell, Windows Terminal, WSL Ubuntu or a Linux terminal

For Windows users, Docker Desktop's WSL 2 integration is a convenient setup. Run the commands below inside your WSL Ubuntu terminal if your project is stored in the WSL filesystem.

Check installations:

```bash
git --version
docker --version
docker compose version
python3 --version
ollama --version
```

---

## 5. Get the project

Clone the repository:

```bash
git clone https://github.com/SRIKANTHMORI/local-enterprise-integration-simulator.git
cd local-enterprise-integration-simulator
```

If you use a different fork or repository, replace the URL with your repository URL.

---

## 6. Set up Ollama and the local model

Install Ollama by following the official instructions:

https://ollama.com/download

Pull the default model:

```bash
ollama pull qwen2.5:1.5b
```

Confirm that it is available:

```bash
ollama list
```

Start the Ollama service if it is not already running:

```bash
ollama serve
```

Keep the Ollama process running. In another terminal, test the API:

```bash
curl http://localhost:11434/api/tags
```

### Make Ollama reachable from Docker

The AI Diagnosis container must be able to reach the Ollama API on the host.

In a WSL 2 setup, one approach is to configure Ollama to listen on the WSL network interface. For a development environment, create a systemd override:

```bash
sudo systemctl edit ollama
```

Add:

```ini
[Service]
Environment="OLLAMA_HOST=0.0.0.0:11434"
```

Save, then restart Ollama:

```bash
sudo systemctl daemon-reload
sudo systemctl restart ollama
```

Find the current WSL IP address:

```bash
hostname -I
```

Use the appropriate reachable host address in `OLLAMA_URL` in `docker-compose.yml`, for example:

```yaml
OLLAMA_URL: http://172.x.x.x:11434
```

The example address is illustrative only. Your WSL IP can change after a restart. Update the Compose setting when necessary and ensure host firewall rules allow only the required local development traffic. Do not expose an unauthenticated Ollama endpoint to an untrusted network.

---

## 7. Configure and start the application

Review `docker-compose.yml`. The AI Diagnosis service should include the internal Docker URLs for the services it calls:

```yaml
environment:
  LOG_URL: http://log-service:8004
  WEBMETHODS_URL: http://webmethods:8001
  MQ_URL: http://ibm-mq:8002
  OLLAMA_URL: http://<reachable-host-address>:11434
  OLLAMA_MODEL: qwen2.5:1.5b
```

Replace `<reachable-host-address>` with the host address reachable from the Docker container. Do not leave the angle-bracket placeholder in the file.

Build and start all services:

```bash
docker compose up -d --build
```

Check container status:

```bash
docker compose ps
```

View logs for all services:

```bash
docker compose logs -f
```

View logs for one service:

```bash
docker compose logs -f ai-diagnosis
```

Stop the environment:

```bash
docker compose down
```

Stop and remove containers and the Compose network. The host-mounted `data/logs` files are retained unless you remove them separately.

---

## 8. Open the dashboard

Open the dashboard in a browser:

http://localhost:8007

The dashboard includes:

- Health status for webMethods, IBM MQ, REST API, Log Service and AI Diagnosis
- IBM MQ queue manager and consumer status
- Current depth and maximum depth for monitored queues
- webMethods execution count and recent execution records
- Transaction correlation ID input for AI diagnosis
- Automatic refresh of service and middleware information every 30 seconds

The dashboard backend is available at:

```text
http://localhost:8007
```

---

## 9. API reference and useful checks

The following endpoints are exposed by the local simulators. Use `curl` from the host terminal.

### Dashboard

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Dashboard health |
| GET | `/dashboard/services` | Health status of configured services |
| GET | `/dashboard/middleware` | IBM MQ statistics and webMethods execution information |
| GET | `/dashboard/diagnose/{correlation_id}` | Proxy to AI transaction diagnosis |

Examples:

```bash
curl http://localhost:8007/health
curl http://localhost:8007/dashboard/services
curl http://localhost:8007/dashboard/middleware
curl http://localhost:8007/dashboard/diagnose/ORD-1002
```

### webMethods simulator

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Server health |
| GET | `/server` | Server information |
| GET | `/packages` | Package information |
| GET | `/services` | Available simulated services |
| GET | `/executions` | Execution history |
| POST | `/services/execute` | Execute a simulated service |

Example health check:

```bash
curl http://localhost:8001/health
```

### IBM MQ simulator

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Queue manager health |
| GET | `/queue-managers` | Queue manager information |
| GET | `/queues` | Queue list |
| GET | `/queues/{queue_name}` | Queue information |
| POST | `/messages/put` | Publish a message |
| GET | `/messages/{queue_name}` | Browse messages |
| GET | `/consumer/status` | Consumer connection status |
| GET | `/statistics` | Queue and consumer statistics |
| POST | `/messages/process` | Process a queued message in the simulator |

Example checks:

```bash
curl http://localhost:8002/health
curl http://localhost:8002/consumer/status
curl http://localhost:8002/statistics
```

### REST API simulator

Examples of available route families:

```text
GET  /health
GET  /api/orders/{order_id}
POST /api/orders
/api/payments
/api/inventory
/api/customers
```

### Transaction Orchestrator

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/transactions/orders` | Submit an order transaction |
| GET | `/transactions/{correlation_id}` | Retrieve transaction information |

Check the interactive API documentation for request schemas:

- REST API: http://localhost:8003/docs
- Transaction Orchestrator: http://localhost:8005/docs
- webMethods simulator: http://localhost:8001/docs
- IBM MQ simulator: http://localhost:8002/docs
- AI Diagnosis: http://localhost:8006/docs
- Dashboard: http://localhost:8007/docs

---

## 10. Try a transaction

First check that the services are running:

```bash
docker compose ps
```

Open the Transaction Orchestrator API documentation:

http://localhost:8005/docs

Use `POST /transactions/orders` and follow the request schema displayed by the running API. Submit a sample order and note the returned correlation ID.

Then:

1. Check the transaction details using `GET /transactions/{correlation_id}`.
2. Inspect the logs using the Log Service API documentation at `http://localhost:8004/docs` (the Log Service is internal to the Docker network in the default Compose configuration).
3. Open the dashboard at `http://localhost:8007`.
4. Enter the correlation ID in the AI Transaction Diagnosis section.
5. Review the logs, classification and diagnostic evidence returned by the AI workflow.

A previously used sample correlation ID is `ORD-1002`, but it may not exist in a fresh environment. Create a new transaction and use the ID returned by your own run.

---

## 11. How the AI diagnosis workflow works

The AI Diagnosis Service uses a LangGraph workflow with stages that include:

1. **Retrieve logs** – request log records for the transaction correlation ID.
2. **Detect failure indicators** – inspect retrieved log content for explicit failure signals.
3. **Route investigation** – select a general, webMethods or IBM MQ investigation path based on the detected source.
4. **Gather diagnostic evidence** – use read-only health, execution, consumer, queue-statistics and dead-letter queue endpoints where applicable.
5. **Generate diagnosis** – pass the available log records and evidence to the local Qwen model through LangChain.
6. **Return result** – provide the transaction classification and diagnosis to the dashboard.

The model's explanation is an AI-generated interpretation. Validate operational conclusions against the underlying logs and simulator evidence. The workflow should not claim that a message was consumed unless the available evidence confirms consumption.

---

## 12. Project structure

```text
local-enterprise-integration-simulator/
├── dashboard/
│   ├── __init__.py
│   └── app.py
├── data/
│   └── logs/
├── shared/
│   └── __init__.py
├── simulators/
│   ├── ai_diagnosis/
│   │   ├── app.py
│   │   └── graph/
│   │       ├── diagnostics.py
│   │       └── workflow.py
│   ├── ibm_mq/
│   │   └── app.py
│   ├── log_service/
│   │   └── app.py
│   ├── rest_api/
│   │   └── app.py
│   ├── transaction/
│   │   └── app.py
│   └── webmethods/
│       └── app.py
├── .dockerignore
├── .gitignore
├── Dockerfile
├── docker-compose.yml
├── requirements-docker.txt
├── requirements.txt
└── README.md
```

---

## 13. Troubleshooting

### A container is not running

```bash
docker compose ps
docker compose logs <service-name>
```

For example:

```bash
docker compose logs ai-diagnosis
```

### Dashboard cannot reach a backend service

Check that the services are on the same Compose network and use Docker service names and container ports in backend URLs. For example:

```text
http://ibm-mq:8002
http://webmethods:8001
```

Do not use `localhost` for another container. Inside a container, `localhost` refers to that same container.

### AI Diagnosis cannot connect to Ollama

1. Confirm Ollama is running on the host.
2. Check `curl http://localhost:11434/api/tags` from the host.
3. Confirm `OLLAMA_URL` in Compose uses an address reachable from the AI container.
4. Confirm the selected model is present with `ollama list`.
5. Inspect the AI service logs:

```bash
docker compose logs --tail=100 ai-diagnosis
```

### A diagnosis returns no logs

The correlation ID may not exist in the current Log Service data. Submit a new transaction and use the correlation ID returned by that request.

### A service is shown as offline

Check the service container and its logs:

```bash
docker compose ps
docker compose logs --tail=100 webmethods
```

Replace `webmethods` with the service name being investigated.

---

## 14. Development notes and limitations

- The webMethods, IBM MQ and REST API components are simulators. They do not connect to real enterprise installations.
- The simulator's queue and execution state may be held in memory and can reset when containers restart.
- The Log Service uses a host-mounted `data/logs` directory in the supplied Compose configuration.
- Ollama model inference runs locally and can take time depending on available CPU, memory and model size.
- The default Compose file uses a WSL host IP example for Ollama. This may need updating on another computer or after a WSL restart.
- The project is intended for local development and learning. Review authentication, authorization, network exposure, secrets management, persistence, monitoring and resilience before adapting any design for production.

---

## 15. Learning outcomes

By running and exploring this project, you can practise:

- Decomposing an integration platform into independently running services
- Building and consuming REST APIs with FastAPI
- Orchestrating multi-system business transactions
- Understanding queue manager, queue depth, consumer and dead-letter queue concepts
- Centralising and searching application logs using correlation IDs
- Containerising services and managing them with Docker Compose
- Building LangChain model integrations with Ollama
- Creating conditional, stateful diagnostic workflows with LangGraph
- Combining deterministic diagnostic evidence with AI-generated explanations
- Building an operations dashboard for integration observability

---

## 16. Contributing

Suggestions, improvements and learning contributions are welcome.

1. Fork the repository.
2. Create a feature branch.
3. Make and test your changes locally.
4. Commit your changes with a clear message.
5. Open a pull request describing the change.

---

## 17. Author and repository

**Repository:** https://github.com/SRIKANTHMORI/local-enterprise-integration-simulator

Built as a practical learning project to explore enterprise integration, middleware operations, local AI and AI-assisted troubleshooting.

If you find the project useful, consider starring the repository and sharing feedback.
