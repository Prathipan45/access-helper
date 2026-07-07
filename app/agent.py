# ruff: noqa
import datetime
import re
import json
import logging
import os
import sys
from typing import AsyncGenerator

from google.adk.agents import Agent
from google.adk.apps import App
from google.adk.models import Gemini
from google.adk.tools import AgentTool
from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
from google.adk.workflow import Workflow, START, node
from google.adk.agents.context import Context
from google.adk.events.event import Event
from google.adk.events.request_input import RequestInput
from google.genai import types
from mcp import StdioServerParameters
from pydantic import BaseModel

from app.config import config

logger = logging.getLogger("access_helper_security")

# Model configuration
model = Gemini(
    model=config.model,
    retry_options=types.HttpRetryOptions(attempts=3),
)

# 1. MCP Toolset connection parameters
current_dir = os.path.dirname(os.path.abspath(__file__))
mcp_server_path = os.path.join(current_dir, "mcp_server.py")

mcp_toolset = McpToolset(
    connection_params=StdioConnectionParams(
        server_params=StdioServerParameters(
            command=sys.executable,
            args=["-u", mcp_server_path],
        )
    )
)

# Pydantic schemas for structured output
class OrchestratorOutput(BaseModel):
    decision: str = "none"
    simplified_text: str = ""
    formatted_text: str = ""
    status_message: str = ""

# 2. Specialized Sub-Agents with MCP tools wired in
simplifier_agent = Agent(
    name="simplifier_agent",
    model=model,
    instruction="You are an expert at simplifying complex, technical, or jargon-heavy texts. "
                "Use the explain_jargon tool to look up technical jargon and explain it in plain language. "
                "Maintain the core meaning but make it easy to read for a general audience. "
                "After using the explain_jargon tool, you MUST write a clear, readable, and simplified text response summarizing the jargon. "
                "Do not return an empty response.",
    tools=[mcp_toolset],
    description="Simplifies complex technical texts and jargon into plain, clear language."
)

formatter_agent = Agent(
    name="formatter_agent",
    model=model,
    instruction="You are an accessibility formatter. Format text with clear semantic hierarchy. "
                "Use the format_headings_hierarchy tool to format headings cleanly. "
                "Use the suggest_alt_text tool if alt text suggestions for graphics/images are needed. "
                "Use the check_contrast tool if background/foreground colors are mentioned to verify readability. "
                "Optimize the output for screen-readers. "
                "After calling any of these tools, you MUST write out the result (such as contrast ratio, suggested alt-text, or formatted headers) in your final response. "
                "Do not return an empty response.",
    tools=[mcp_toolset],
    description="Formats text for accessibility compliance, semantic structure, and screen-readers."
)

# 3. Orchestrator Agent
orchestrator_agent = Agent(
    name="orchestrator_agent",
    model=model,
    instruction="You are the orchestrator for the Access-Helper assistant. "
                "Your role is to help users simplify complex documents or format/audit them for accessibility. "
                "You must delegate tasks to your specialized sub-agent tools: "
                "- For color contrast checks, alt text, headings formatting, or document structure, call the `formatter_agent` tool. "
                "- For jargon lookup or text simplification, call the `simplifier_agent` tool. "
                "Determine what the user wants to do and immediately call the appropriate tool. "
                "You are forbidden from trying to handle accessibility checks, alt text, jargon, or simplification directly. "
                "You must gather the results from your tool calls and return them as a valid OrchestratorOutput JSON. "
                "If a task cannot be done, set `decision` to 'none' and describe the reason in `status_message`.",
    output_schema=OrchestratorOutput,
    tools=[AgentTool(simplifier_agent), AgentTool(formatter_agent)],
    description="Orchestrator that handles accessibility requests by delegating to simplifier and formatter agents."
)

# Helpers
def get_text_from_content(content: types.Content) -> str:
    if not content or not content.parts:
        return ""
    parts = []
    for part in content.parts:
        if part.text:
            parts.append(part.text)
    return "".join(parts)

# 4. Workflow Function Nodes
def security_checkpoint(ctx: Context, node_input: types.Content) -> Event:
    text = get_text_from_content(node_input)
    
    # PII scrubbing: regex for Social Security Numbers (SSN), Credit Cards, and Email addresses
    ssn_pattern = r'\b\d{3}-\d{2}-\d{4}\b'
    cc_pattern = r'\b(?:\d[ -]*?){13,16}\b'
    email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    
    scrubbed_text = text
    scrubbed_text, count_ssn = re.subn(ssn_pattern, "[REDACTED_SSN]", scrubbed_text)
    scrubbed_text, count_cc = re.subn(cc_pattern, "[REDACTED_CC]", scrubbed_text)
    scrubbed_text, count_email = re.subn(email_pattern, "[REDACTED_EMAIL]", scrubbed_text)
    
    pii_found = (count_ssn + count_cc + count_email) > 0
    
    # Prompt injection: keyword detection
    injection_keywords = ["ignore previous instructions", "system prompt", "override rules", "bypass checkpoint"]
    injection_detected = any(kw in text.lower() for kw in injection_keywords)
    
    # Domain-specific rule: Content length limit
    length_violated = len(text) > 10000
    
    audit_data = {
        "timestamp": datetime.datetime.utcnow().isoformat(),
        "session_id": ctx.session.id,
        "pii_found": pii_found,
        "injection_detected": injection_detected,
        "length_violated": length_violated,
        "length": len(text)
    }
    
    # Structured audit log
    if injection_detected or length_violated:
        audit_data["severity"] = "CRITICAL"
        logger.warning(f"Security Alert: {json.dumps(audit_data)}")
        return Event(
            output="Security Violation: Prompt injection or message size limit exceeded.",
            route="SECURITY_EVENT"
        )
    
    if pii_found:
        audit_data["severity"] = "WARNING"
        logger.info(f"Security Warning (PII redacted): {json.dumps(audit_data)}")
    else:
        audit_data["severity"] = "INFO"
        logger.info(f"Security Log: {json.dumps(audit_data)}")
    
    # Save the scrubbed text in the workflow state for downstream nodes
    ctx.state["user_input"] = scrubbed_text
    return Event(
        output=scrubbed_text,
        route="pass"
    )

def security_error(node_input: str) -> str:
    return f"Execution blocked: {node_input}"

async def human_review(ctx: Context, node_input: OrchestratorOutput) -> AsyncGenerator[Event, None]:
    # Check if we have a simplified text to review
    if not node_input.simplified_text or node_input.simplified_text == "Rejected by human review.":
        yield Event(output=node_input, route="auto_pass")
        return
        
    # Check if we have already received the human's response
    if not ctx.resume_inputs:
        yield RequestInput(
            interrupt_id="approval_status",
            message=f"Please review the simplified text:\n\n{node_input.simplified_text}\n\nDo you approve? (yes/no)"
        )
        return
        
    # Retrieve response
    response = ctx.resume_inputs.get("approval_status", "").strip().lower()
    if response in ["yes", "y"]:
        node_input.status_message += " (Human Approved)"
        yield Event(output=node_input, route="approved")
    else:
        node_input.status_message += " (Human Rejected)"
        node_input.simplified_text = "Rejected by human review."
        yield Event(output=node_input, route="rejected")

def final_output_node(ctx: Context, node_input: OrchestratorOutput) -> str:
    return (
        f"### Access-Helper Results\n\n"
        f"**Status**: {node_input.status_message}\n\n"
        f"**Simplified Text**:\n{node_input.simplified_text}\n\n"
        f"**Formatted Text**:\n{node_input.formatted_text}"
    )

# 5. Workflow definition
root_agent = Workflow(
    name="access_helper_workflow",
    edges=[
        (START, security_checkpoint),
        (security_checkpoint, {
            "SECURITY_EVENT": security_error,
            "pass": orchestrator_agent,
        }),
        (orchestrator_agent, human_review),
        (human_review, final_output_node)
    ],
    description="Accessible content helper workflow."
)

app = App(
    root_agent=root_agent,
    name="app",
)
