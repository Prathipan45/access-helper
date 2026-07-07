# access-helper

Simplifies complex technical documents and structures files for screen-readers and accessibility compliance.

## Prerequisites

Before starting, ensure you have:
* Python 3.11+
* **uv**: Python package manager
* Gemini API Key from [Google AI Studio](https://aistudio.google.com/apikey)

## Quick Start

```bash
git clone <repo-url>
cd access-helper
cp .env.example .env   # Add your GOOGLE_API_KEY
make install
make playground        # Opens UI at http://localhost:18081
```

## Solution Architecture

```mermaid
graph TD
    START --> SC[Security Checkpoint]
    SC -->|SECURITY_EVENT| SE[Security Error Node]
    SC -->|pass| OA[Orchestrator Agent]
    OA -->|AgentTool| SA[Simplifier Agent]
    OA -->|AgentTool| FA[Formatter Agent]
    SA -->|MCP| MCP[MCP Server stdio]
    FA -->|MCP| MCP
    OA --> HR[Human Review HITL]
    HR -->|unconditional| FO[Final Output Node]
```

## How to Run

* **`make playground`** — Launches the interactive local development playground at http://localhost:18081
* **`make run`** — Runs the local FastAPI web server at http://localhost:8000
* **`make test`** — Runs all unit and integration tests

## Sample Test Cases

### Test Case 1: Simple Accessibility Audit & Contrast Check
* **Input**:
  ```text
  "Please check the accessibility of a webpage with background color #FFFFFF and text color #333333. Let me know if it's compliant."
  ```
* **Expected**: `orchestrator_agent` delegates to `formatter_agent`. The `formatter_agent` calls the `check_contrast` MCP tool and outputs that the contrast ratio is 12.63:1 (WCAG AAA Compliant). No human review is triggered since no text simplification occurred.
* **Check**: The final response shows a WCAG AAA compliant status.

### Test Case 2: Jargon Simplification & Human Approval Loop
* **Input**:
  ```text
  "Explain this technical requirement: 'We need to mitigate data exposure by using heuristic rate limiting on API endpoints.'"
  ```
* **Expected**: `orchestrator_agent` delegates to `simplifier_agent`. `simplifier_agent` calls the `explain_jargon` MCP tool to decode `mitigate`, `heuristic`, and `API`. The workflow hits the `human_review` node and pauses.
* **Check**: The playground displays a human approval text box: *"Please review the simplified text: ... Do you approve? (yes/no)"*. Once the user responds `yes`, the final output completes and displays.

### Test Case 3: PII Security Block / Redaction
* **Input**:
  ```text
  "Simplify this for our customer: 'The PCI-DSS guidelines require scrubbing. My card number is 4111-1111-1111-1111.'"
  ```
* **Expected**: The workflow starts at `security_checkpoint`. The credit card regex detects the card number and replaces it with `[REDACTED_CC]`.
* **Check**: The output contains the simplified text, but the credit card number is fully replaced by `[REDACTED_CC]` in the logs and in the final output.

## Troubleshooting

1. **Error: API key 404 / Model not found**
   * *Cause*: Stale Gemini model identifier or incorrect endpoint.
   * *Solution*: Verify `GEMINI_MODEL=gemini-2.5-flash` is set in your `.env` file.
2. **Playground edits don't load (Windows hot-reload)**
   * *Cause*: On Windows, the file watcher conflicts with subprocesses.
   * *Solution*: Kill the server and restart:
     ```powershell
     Get-Process -Id (Get-NetTCPConnection -LocalPort 18081, 8090 -ErrorAction SilentlyContinue).OwningProcess | Stop-Process -Force
     make playground
     ```
3. **MCP Server Tool failure**
   * *Cause*: Server script pathing or stdin/stdout conflict.
   * *Solution*: Ensure you are executing commands via `uv run` to guarantee all python paths are resolved.

## Assets

* **Workflow Diagram**: ![Workflow Diagram](assets/architecture_diagram.png)
* **Cover Banner**: ![Cover Banner](assets/cover_page_banner.png)

## Demo Script

Refer to [DEMO_SCRIPT.txt](DEMO_SCRIPT.txt) for a 3-4 minute presentation script.

## Push to GitHub

1. Create a new repo at https://github.com/new
   - Name: access-helper
   - Visibility: Public or Private
   - Do NOT initialize with README (you already have one)

2. In your terminal, navigate into your project folder:
   cd access-helper
   git init
   git add .
   git commit -m "Initial commit: access-helper ADK agent"
   git branch -M main
   git remote add origin https://github.com/<your-username>/access-helper.git
   git push -u origin main

3. Verify .gitignore includes:
   .env          ← your API key — must NEVER be pushed
   .venv/
   __pycache__/
   *.pyc
   .adk/

⚠ NEVER push .env to GitHub. Your API key will be exposed publicly.
