---
title: openLLMbenchmark
emoji: 📊
colorFrom: blue
colorTo: green
sdk: docker
app_port: 7860
pinned: false
---
# openLLMbenchmark

**Production-grade benchmarking platform for open-source LLM evaluation**

Built with FastAPI and Next.js, openLLMbenchmark provides a complete solution for evaluating, comparing, and analyzing large language model performance across diverse datasets and use cases.

## Key Features

- **Comprehensive Benchmarking**: Evaluate open LLMs with structured, question-by-question workflows
- **Flexible Model Comparison**: Run single-model or side-by-side multi-model evaluations
- **Rich Analytics Dashboard**: Leaderboard rankings, category breakdowns, difficulty analysis, and granular response-level insights
- **Export Capabilities**: Generate results in JSON, Markdown, and tabular formats for reporting and integration
- **Extensible Architecture**: Add custom datasets, questions, or features with a clean API surface

## Getting Started

### Option 1: Use the Hosted Application

Try the live application without any local setup:

**[https://huggingface.co/spaces/kmkarakaya/openLLMbenchmark](https://huggingface.co/spaces/kmkarakaya/openLLMbenchmark)**

The hosted version is ideal for exploring the platform and running benchmarks immediately.

**Cloud Model Access:**

Get a free Ollama Cloud API key: [https://ollama.com/settings/keys](https://ollama.com/settings/keys)

> **Note:** Each user must provide their own Ollama Cloud key. Navigate to the **Configure** page and add your key to the **Ollama Cloud Access** section.

**Self-Hosting:** Deploy your own instance by forking this repository to Hugging Face Spaces and configuring `OLLAMA_API_KEY` as a Space secret.

### Option 2: Run Locally

Set up the platform locally for development, customization, or offline use.

**Use cases:**
- Test and iterate on custom changes
- Work with local development workflows
- Modify benchmark datasets or evaluation logic
- Contribute features back to the project

## Architecture

The platform follows a modern, API-first architecture designed for reliability and extensibility:

- **Backend API** — FastAPI (`api.py`): RESTful API for benchmark execution, results management, and dataset operations
- **Frontend** — Next.js (`frontend/`): Responsive web UI for configuration, execution, and results visualization
- **Reverse Proxy** — Nginx: Single-URL deployment for production environments
- **Real-time Streaming** — Server-Sent Events (SSE): Live benchmark progress updates via `/runs/{run_id}/events`
- **Data Persistence** — JSON/Markdown artifacts: Atomic writes with file locking for reproducible, version-controllable results

## Prerequisites

Ensure you have the following installed:

- **Python** 3.11 or higher
- **Node.js** 20 or higher
- **npm** package manager
- **Git** version control

## Local Development Setup

### 1. Configure Environment Variables

Set your Ollama Cloud API key before starting the application:

**Required (for Ollama Cloud models):**
- `OLLAMA_API_KEY` - Your Ollama Cloud API key ([get one here](https://ollama.com/settings/keys))

**Optional:**
- `OLLAMA_HOST` - Custom cloud endpoint URL
- `OLLAMA_LOCAL_HOST` - Local Ollama instance URL

> **Note:** If you only use local Ollama models or OpenAI-compatible endpoints, `OLLAMA_API_KEY` is not needed.

**Setup Methods:**

*Current session (PowerShell):*
```powershell
$env:OLLAMA_API_KEY="your-api-key"
```

*Persistent Windows environment variable:*
```powershell
setx OLLAMA_API_KEY "your-api-key"
```

> **Note:** After using `setx`, open a new terminal window for the variable to take effect.

> **Tip:** While you can paste your key into the Configure page for session-only use, setting `OLLAMA_API_KEY` as an environment variable is the recommended approach for local development.

### 2. Start the Application

**Recommended: One-command startup**
```bat
.\run_local_stack.bat
```

This launches both backend and frontend services. Default endpoints:

- **Backend API**: `http://localhost:23847`
- **API Documentation**: `http://localhost:23847/docs`
- **Frontend UI**: `http://localhost:3001`

**Custom ports:**
```bat
.\run_local_stack.bat 23848 3002
```

**Start individual services:**
```bat
.\run_local_stack.bat backend 23847
.\run_local_stack.bat frontend 23847 3001
```

**Service management:**
```bat
.\run_local_stack.bat stop      # Stop launcher-owned services
.\run_local_stack.bat restart   # Restart with fresh instances
.\run_local_stack.bat restart 23847 3001  # Restart with custom ports
```

### Manual Setup (Advanced)

For granular control over individual services:

**Terminal 1 - Backend:**
```bash
python -m uvicorn api:app --host 0.0.0.0 --port 23847
```

**Terminal 2 - Frontend:**
```bash
cd frontend
npm install
set NEXT_PUBLIC_API_BASE_URL=http://localhost:23847
npm run dev -- -p 3001
```

### Quick Start Workflow

1. **Configure** - Set your Ollama Cloud API key
2. **Launch** - Start the application with `.\run_local_stack.bat`
3. **Configure Benchmark** - Select dataset, evaluation mode, and target models
4. **Execute** - Run the benchmark and monitor real-time progress
5. **Analyze** - Review results on the Results page with detailed metrics

### Connecting Model Providers

The platform supports three model sources. Pick one on the **Configure** page under **LLM Server Connection**:

**1. Ollama Cloud models**
- Provide your Ollama Cloud API key (Configure page, **Ollama Cloud Access**, or the `OLLAMA_API_KEY` environment variable)
- Cloud models appear with the `model:cloud` source; runs fail fast without a valid key

**2. Local Ollama instance**
- Point `OLLAMA_LOCAL_HOST` (default `http://localhost:11434`) at your local Ollama server
- Models appear with the `model:local` source and are served directly by your machine

**3. OpenAI-compatible endpoints** (OpenAI, OpenRouter, vLLM, LM Studio, llama.cpp server, etc.)
1. Select **OpenAI compatible server** in the connection settings
2. Enter the server base URL (include `/v1` if required, e.g. `https://api.openai.com/v1`)
3. Provide your API key for that provider
4. Click **Test Connection / Load Models** — the backend calls the endpoint's `/models` route and lists available models
5. Select your model under **Benchmark Setup**; models are tagged with the `model:openai` source
6. Benchmark runs stream responses from that endpoint and record its base URL in run metadata for traceability

**Important Notes:**
- Connection settings persist in browser session storage (including page reloads)
- Changing the connection automatically clears previously selected models
- API keys are stored securely and never included in result files or exports
- Use **Clear API Key** to remove stored credentials
- The backend must have network access to your model server (on HF Spaces this means a publicly reachable endpoint)

The launcher skips ports occupied by other services, reuses a healthy benchmark API,
and passes its selected port to the frontend. It stops if the backend fails to start.
Running it again shows the existing service addresses instead of creating duplicates.
Use `run_local_stack.bat stop` to close this checkout's launcher-owned services, or
`run_local_stack.bat restart` to close them and launch fresh instances. Optional ports
also work with restart, for example `run_local_stack.bat restart 23847 3001`.

## Validation & Quality Assurance

Before deploying changes, run the comprehensive validation suite:

```bash
# Backend tests
pytest -q

# Frontend type checking and build
cd frontend
npm run typecheck
npm run build
npm run test:e2e
cd ..

# Docker build verification
docker build -t openllmbenchmark:local .
```

## Production Deployment

### Hugging Face Spaces (Recommended)

This repository is optimized for HF Spaces Docker runtime with a single-URL architecture:

**Deployment Structure:**
- **Public UI**: `/` (root path)
- **API Gateway**: `/api/*` (Nginx strips `/api` prefix and forwards to FastAPI)

**Container Architecture:**
- FastAPI backend: `127.0.0.1:8000`
- Next.js frontend: `127.0.0.1:3001`
- Nginx reverse proxy: `7860` (exposed port)

**Post-Deployment Smoke Tests:**
- `GET /api/health` - Verify API availability
- `GET /api/docs` - Check API documentation
- `GET /` - Confirm UI loads correctly

**Required Secrets:**
- `OLLAMA_API_KEY` (required for Ollama Cloud model access)
- `OLLAMA_HOST` (optional custom endpoint)
- `OLLAMA_LOCAL_HOST` (optional local Ollama instance)

**Deployment URL:**
[https://huggingface.co/spaces/kmkarakaya/openLLMbenchmark](https://huggingface.co/spaces/kmkarakaya/openLLMbenchmark)

To deploy your own instance, fork the repository and configure it as a Hugging Face Space with the same secret names.

## DevOps & Automation

The repository includes helper scripts for common deployment tasks:

```bat
# Run preflight checks (tests, typecheck, build, Docker smoke test)
.\devops_helper.bat check

# Commit and push to GitHub
.\devops_helper.bat github "your commit message"

# Deploy to Hugging Face Spaces
.\devops_helper.bat hf

# Run checks, commit, and deploy in sequence
.\devops_helper.bat all "your commit message"
```

**Script Actions:**
- **`check`** - Comprehensive preflight validation (backend tests + frontend typecheck/build + Docker build if available)
- **`github`** - Stage, commit, and push changes to `origin/<current-branch>`
- **`hf`** - Deploy current clean HEAD to Hugging Face Spaces (requires clean working tree)
- **`all`** - Execute `github` followed by `hf` deployment

### Automated HF Deployment (GitHub Actions)

Pushes to `main` automatically deploy to the Hugging Face Space via `.github/workflows/deploy-hf-space.yml`. The workflow force-pushes the repository to the Space's `main` branch (HF rebuilds the Docker image automatically) and smoke-tests `/api/health` afterwards.

To enable it, add a write-scoped Hugging Face token as the `HF_TOKEN` repository secret ([create token](https://huggingface.co/settings/tokens)). Docs-only changes (`**.md`, `docs/**`, `data/**`) skip the deploy. A manual redeploy can also be triggered from the Actions tab via **workflow_dispatch**. The `devops_helper.bat hf` script remains available for manual deploys.

## Environment Variables Reference

- **`OLLAMA_API_KEY`** (required) — Ollama Cloud API key for cloud model access
- **`OLLAMA_HOST`** (optional) — Custom Ollama Cloud endpoint URL
- **`OLLAMA_LOCAL_HOST`** (optional) — Local Ollama instance URL
- **`NEXT_PUBLIC_API_BASE_URL`** (optional) — Frontend API endpoint (defaults to `/api` in production)

## Contributing

We welcome contributions from the community! There are several ways to get involved:

### Contributing Benchmark Content

Help expand the benchmark coverage:

- Add new benchmark questions or datasets
- Include clear categorization and difficulty labels
- Maintain consistency with the existing JSON dataset format
- Submit a PR explaining the improvement and its impact

**Guidelines:**
1. Fork the repository
2. Create a feature branch for your changes
3. Add your benchmark content following existing patterns
4. Submit a pull request with clear documentation

### Contributing Code

Improve the platform's functionality and performance:

- Enhance the FastAPI backend or Next.js frontend
- Improve scoring algorithms or reporting features
- Fix bugs and add automated tests
- Implement new features or integrations

**Development Workflow:**
1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Run the local validation suite (see [Validation & Quality Assurance](#validation--quality-assurance))
4. Commit your changes with clear messages
5. Push to your fork and submit a pull request
6. Include screenshots for UI changes when applicable

## Who This Repo Is For

- Developers evaluating open LLMs with a lightweight web UI.
- Researchers building reusable benchmark datasets.
- Teams comparing local and cloud-backed Ollama model runs.
- Contributors who want to extend the benchmark with questions, datasets, or features.

## API Surface (Current)

- `GET /health`
- `GET /models`
- `GET /datasets`
- `GET /datasets/template`
- `POST /datasets/upload`
- `DELETE /datasets/{dataset_key}`
- `GET /questions`
- `GET /results`
- `GET /results/export`
- `GET /results/table_export`
- `DELETE /results/model`
- `PATCH /results/manual`
- `POST /runs`
- `GET /runs/{run_id}/events`
- `GET /runs/{run_id}/status`
- `POST /runs/{run_id}/stop`
- `GET /ops/slo` (local/internal)

## Output Artifacts

- Default dataset:
  - `data/results.json`
  - `results.md`
- Uploaded datasets:
  - `data/results_by_dataset/<dataset_key>.json`
  - `data/results_by_dataset/<dataset_key>.md`
- Uploaded source files:
  - `data/uploaded_datasets/*.json`

## Notes

- Streamlit runtime is removed from active product path.
- Rollback strategy is git revert/redeploy.
