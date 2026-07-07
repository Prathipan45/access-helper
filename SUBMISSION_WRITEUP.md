# Access-Helper Submission Write-Up

## Problem Statement
Millions of people rely on assistive technology (like screen-readers) to access digital documents. However, many documents remain inaccessible because of two main problems:
1. They are filled with complex technical jargon that is difficult to digest.
2. They lack semantic layout structure (headings, bullet points, alt-text for graphics) which makes it impossible for screen-readers to navigate them.

`access-helper` is an AI-driven, multi-agent solution designed to automatically simplify technical jargon, verify accessibility rules (like color contrast), suggest alternate text (alt text) for graphic items, and format documents for WCAG AA/AAA compliance.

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

## Concepts Used

1. **ADK Workflow**: The entire process is modeled as an ADK 2.0 graph workflow in [`app/agent.py`](file:///c:/Users/prath/OneDrive/Documents/adk_workspace/access-helper/app/agent.py#L173-L186).
2. **LlmAgent**: Used for the orchestrator, simplifier, and formatter.
3. **AgentTool**: Used by the `orchestrator_agent` in [`app/agent.py`](file:///c:/Users/prath/OneDrive/Documents/adk_workspace/access-helper/app/agent.py#L96-L109) to delegate sub-tasks to the `simplifier_agent` and `formatter_agent`.
4. **MCP Server**: Implemented as a separate Python stdio process in [`app/mcp_server.py`](file:///c:/Users/prath/OneDrive/Documents/adk_workspace/access-helper/app/mcp_server.py) and registered as an `McpToolset` tool in [`app/agent.py`](file:///c:/Users/prath/OneDrive/Documents/adk_workspace/access-helper/app/agent.py#L32-L42).
5. **Security Checkpoint**: Implemented as a `security_checkpoint` workflow function node in [`app/agent.py`](file:///c:/Users/prath/OneDrive/Documents/adk_workspace/access-helper/app/agent.py#L117-L157) that performs PII scrubbing, injection checks, and logs decisions.
6. **Agents CLI**: Project created using `agents-cli scaffold create` and configured with `agents-cli-manifest.yaml`.

## Security Design

1. **PII Scrubbing**: Sanitizes Social Security Numbers (SSN), Credit Cards, and Email addresses. Critical because users may accidentally upload documents containing confidential client or user data.
2. **Prompt Injection Protection**: Employs keyword checks (`ignore previous instructions`, `override rules`, etc.) to abort malicious prompts, protecting the underlying LLM.
3. **Structured Audit Log**: Outputs structured JSON containing event details and severity (`INFO`, `WARNING`, `CRITICAL`), ensuring complete auditability.
4. **Length Restriction**: Blocks uploads longer than 10,000 characters to prevent API token overflow and rate-limit exhaustion.

## MCP Server Design
The stdio MCP server exposes 4 specific domain tools:
1. `explain_jargon`: A lookup database to decode complex administrative or tech terminology.
2. `check_contrast`: Evaluates sRGB relative luminance and returns WCAG AA/AAA compliance ratings for specific Hex colors.
3. `format_headings_hierarchy`: Organizes heading formats into a clear, nested Markdown outline.
4. `suggest_alt_text`: Automatically drafts alt-text descriptions optimized for screen-readers.

## HITL Flow
The `human_review` node in [`app/agent.py`](file:///c:/Users/prath/OneDrive/Documents/adk_workspace/access-helper/app/agent.py#L161-L180) implements Human-in-the-Loop (HITL) via `RequestInput`. When text is simplified, a human editor must verify and approve the simplified version before final formatting is returned. This prevents potential LLM hallucinations or inaccuracies in critical simplified texts.

## Demo Walkthrough
See `README.md` for the three detailed test cases:
1. **Accessibility Check**: Evaluates background/foreground color legibility.
2. **Jargon simplification + HITL**: Simplifies technical terms and waits for human approval in the playground.
3. **Security check**: Redacts sensitive numbers in input strings.

## Impact / Value Statement
`access-helper` empowers content creators, educators, and organizations to quickly audit and format their text to be accessible to all. It guarantees safety via upfront security gates, enforces standards via dedicated tools, and ensures quality via human approval.
