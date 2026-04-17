# =============================================================================
# agents.py — The 5 AI Agents That Power CodeSentinel
# =============================================================================
#
# This file contains every agent in the pipeline:
#
#   1. run_static_tools()   — pylint + bandit (no AI, just tools)
#   2. reviewer_agent()     — reviews code quality & style
#   3. security_agent()     — finds security vulnerabilities
#   4. refactor_agent()     — produces improved/refactored code
#   5. critic_agent()       — challenges the 3 agents above
#   6. orchestrator_agent() — synthesizes everything into final report
#
# Each agent is an independent function. The pipeline runs them in order.
# At the bottom: run_pipeline() ties them all together.
# =============================================================================

import re
import os
import time
import subprocess
import tempfile
import anthropic

from config import CLAUDE_MODEL, MAX_TOKENS


# =============================================================================
# HELPER: Create Anthropic client
# =============================================================================

def get_client(api_key: str):
    """
    Creates and returns an Anthropic API client.
    Uses the api_key passed from the web UI or falls back to env variable.
    """
    return anthropic.Anthropic(api_key=api_key)


# =============================================================================
# HELPER: Call Claude API
# =============================================================================

def call_claude(api_key: str, system_prompt: str, user_message: str) -> dict:
    """
    Sends a message to Claude and returns the response text + latency.

    Returns:
        {
          "content":    str,   — the agent's full response
          "latency_ms": float  — how long it took in milliseconds
        }
    """
    client = get_client(api_key)
    start  = time.time()

    response = client.messages.create(
        model    = CLAUDE_MODEL,
        max_tokens = MAX_TOKENS,
        system   = system_prompt,
        messages = [{"role": "user", "content": user_message}]
    )

    latency_ms = round((time.time() - start) * 1000, 1)
    return {
        "content":    response.content[0].text,
        "latency_ms": latency_ms
    }


# =============================================================================
# TOOL: Static Analysis (pylint + bandit)
# =============================================================================

def run_static_tools(code: str, language: str) -> dict:
    """
    Runs pylint (code quality) and bandit (security) on Python code.
    For non-Python languages, returns a helpful note instead.

    Returns:
        {
          "pylint": str,   — pylint output
          "bandit": str,   — bandit output
          "note":   str    — any extra notes
        }
    """
    results = {
        "pylint": "Not available",
        "bandit": "Not available",
        "note":   ""
    }

    # Static tools currently only support Python
    if language.lower() != "python":
        results["note"] = f"Static tools (pylint/bandit) only support Python. Language '{language}' skipped."
        return results

    # Write code to a temp file so the tools can read it
    with tempfile.NamedTemporaryFile(suffix=".py", mode="w", delete=False) as tmp_file:
        tmp_file.write(code)
        tmp_path = tmp_file.name

    # --- Run pylint ---
    try:
        result = subprocess.run(
            ["pylint", tmp_path, "--output-format=text", "--score=yes"],
            capture_output=True,
            text=True,
            timeout=20
        )
        output = (result.stdout + result.stderr).strip()
        results["pylint"] = output[:3000] if output else "No issues found."
    except FileNotFoundError:
        results["pylint"] = "pylint not installed. Run: pip install pylint"
    except Exception as e:
        results["pylint"] = f"pylint error: {e}"

    # --- Run bandit ---
    try:
        result = subprocess.run(
            ["bandit", "-r", tmp_path, "-f", "text"],
            capture_output=True,
            text=True,
            timeout=20
        )
        output = (result.stdout + result.stderr).strip()
        results["bandit"] = output[:3000] if output else "No security issues found."
    except FileNotFoundError:
        results["bandit"] = "bandit not installed. Run: pip install bandit"
    except Exception as e:
        results["bandit"] = f"bandit error: {e}"

    # Clean up temp file
    os.unlink(tmp_path)

    return results


# =============================================================================
# AGENT 1: Reviewer Agent
# =============================================================================

def reviewer_agent(api_key: str, code: str, language: str, tool_output: dict) -> dict:
    """
    Reviews code for quality, readability, and best practices.
    Also uses pylint output as a reference.

    Returns:
        {
          "agent":      "Reviewer Agent",
          "role":       "Code Quality & Style",
          "content":    str,   — full review text
          "score":      float, — quality score out of 10 (or None)
          "latency_ms": float
        }
    """
    system_prompt = """You are the Reviewer Agent in a multi-agent code review system.

Your job is to analyze code for:
- Style and readability (naming, formatting, comments)
- Maintainability (structure, complexity, coupling)
- Best practices for the given language

Format your response exactly like this:

## Style & Readability
[Your findings here]

## Maintainability
[Your findings here]

## Best Practices
[Your findings here]

## Summary Score
Overall quality score: X/10
[Brief justification]

Be specific, honest, and constructive."""

    user_message = f"""Please review this {language} code.

=== CODE ===
```{language}
{code}
```

=== PYLINT OUTPUT (for reference) ===
{tool_output.get("pylint", "N/A")}

Provide your full review."""

    result   = call_claude(api_key, system_prompt, user_message)
    score    = _extract_score(result["content"])

    return {
        "agent":      "Reviewer Agent",
        "role":       "Code Quality & Style",
        "content":    result["content"],
        "score":      score,
        "latency_ms": result["latency_ms"]
    }


# =============================================================================
# AGENT 2: Security Agent
# =============================================================================

def security_agent(api_key: str, code: str, language: str, tool_output: dict) -> dict:
    """
    Scans code for security vulnerabilities and unsafe patterns.
    Cross-references bandit output.

    Returns same shape as reviewer_agent.
    """
    system_prompt = """You are the Security Agent in a multi-agent code review system.

Your job is to find:
- Security vulnerabilities (SQL injection, command injection, XSS, etc.)
- Unsafe coding patterns (hardcoded credentials, insecure deserialization, etc.)
- Missing security controls (input validation, error handling, etc.)

Format your response exactly like this:

## Critical Vulnerabilities
[List each vulnerability with severity: CRITICAL / HIGH / MEDIUM / LOW]

## Unsafe Patterns
[Patterns that are risky but not direct vulnerabilities]

## Hardening Recommendations
[Specific fixes for each issue found]

## Security Score
Security score: X/10  (10 = perfectly secure, 1 = extremely dangerous)
[Brief justification]

Think like a security auditor. Be thorough."""

    user_message = f"""Perform a security audit on this {language} code.

=== CODE ===
```{language}
{code}
```

=== BANDIT SECURITY SCAN (for reference) ===
{tool_output.get("bandit", "N/A")}

Provide your full security analysis."""

    result = call_claude(api_key, system_prompt, user_message)
    score  = _extract_score(result["content"])

    return {
        "agent":      "Security Agent",
        "role":       "Vulnerability Detection",
        "content":    result["content"],
        "score":      score,
        "latency_ms": result["latency_ms"]
    }


# =============================================================================
# AGENT 3: Refactor Agent
# =============================================================================

def refactor_agent(api_key: str, code: str, language: str, review_content: str) -> dict:
    """
    Produces a fully refactored version of the code.
    Uses the Reviewer Agent's findings as guidance.

    Returns same shape but includes no score (refactoring is qualitative).
    """
    system_prompt = """You are the Refactor Agent in a multi-agent code review system.

Your job is to produce a cleaner, better-structured version of the code.

Format your response exactly like this:

## What I Changed and Why
[Bullet list explaining each significant change]

## Refactored Code
```[language]
[The complete, improved code goes here — always include the full code]
```

## Key Improvements
[Summary of the most impactful improvements made]

Always produce complete, runnable code. Do not leave placeholders."""

    user_message = f"""Refactor this {language} code, using the review findings below as guidance.

=== ORIGINAL CODE ===
```{language}
{code}
```

=== REVIEWER FINDINGS ===
{review_content[:800]}

Produce the full refactored version."""

    result = call_claude(api_key, system_prompt, user_message)

    return {
        "agent":      "Refactor Agent",
        "role":       "Code Restructuring",
        "content":    result["content"],
        "score":      None,
        "latency_ms": result["latency_ms"]
    }


# =============================================================================
# AGENT 4: Critic Agent
# =============================================================================

def critic_agent(api_key: str, code: str, review: str, security: str, refactor: str) -> dict:
    """
    The skeptic. Challenges what the other 3 agents said.
    Finds things they missed, contradictions, or overstatements.
    This is the key research contribution — structured disagreement.

    Returns same shape (no score).
    """
    system_prompt = """You are the Critic Agent in a multi-agent code review system.

Your job is to challenge the other agents. You are the quality gate.

For each agent, ask:
- What did they miss?
- Did they overstate or understate any issue?
- Are there contradictions between agents?
- Did any agent hallucinate or make an incorrect claim?

Format your response exactly like this:

## Critique of Reviewer Agent
[What they missed or got wrong]

## Critique of Security Agent
[What they missed or got wrong]

## Critique of Refactor Agent
[Problems with the refactored code, if any]

## Conflicts Between Agents
[Where agents contradict each other]

## Issues None of Them Found
[Your own independent findings]

## Overall Verdict
[Are the agents' outputs reliable? What is the true state of this code?]

Be harsh but accurate. Disagreement has value."""

    user_message = f"""Critique the outputs from three agents who reviewed this code.

=== CODE (first 1200 chars) ===
{code[:1200]}

=== REVIEWER AGENT SAID ===
{review[:700]}

=== SECURITY AGENT SAID ===
{security[:700]}

=== REFACTOR AGENT SAID ===
{refactor[:700]}

Now challenge all three."""

    result = call_claude(api_key, system_prompt, user_message)

    return {
        "agent":      "Critic Agent",
        "role":       "Validation & Disagreement",
        "content":    result["content"],
        "score":      None,
        "latency_ms": result["latency_ms"]
    }


# =============================================================================
# AGENT 5: Orchestrator Agent
# =============================================================================

def orchestrator_agent(api_key: str, code: str, language: str,
                       review: str, security: str, refactor: str,
                       critic: str, tool_output: dict) -> dict:
    """
    The final synthesis layer. Reads all 4 agent outputs and produces
    the definitive, prioritised report with final scores.

    Returns same shape as other agents.
    """
    system_prompt = """You are the Orchestrator Agent — the final layer of a multi-agent code review system.

Your job is to read all agent outputs, resolve conflicts, and produce the definitive report.

Format your response exactly like this:

## Executive Summary
[2-3 sentences: overall verdict on this code]

## Priority Issues
P1 (Fix immediately):
- [issue] — found by [agent]

P2 (Fix soon):
- [issue] — found by [agent]

P3 (Nice to have):
- [issue] — found by [agent]

## Security Verdict
[Final security posture — is this code safe to deploy?]

## Refactoring Verdict
[Should the refactored code be adopted? Any concerns?]

## Critic's Valid Points
[Which of the critic's challenges were valid and changed your assessment?]

## Top 5 Action Items
1. [Most important thing to fix]
2.
3.
4.
5.

## Final Scores
Code Quality:     X/10
Security:         X/10
Refactorability:  X/10"""

    user_message = f"""Synthesize all agent outputs for this {language} code.

=== CODE (first 800 chars) ===
{code[:800]}

=== REVIEWER ===
{review[:500]}

=== SECURITY ===
{security[:500]}

=== REFACTOR ===
{refactor[:500]}

=== CRITIC ===
{critic[:500]}

=== STATIC TOOLS ===
pylint: {tool_output.get("pylint", "N/A")[:200]}
bandit: {tool_output.get("bandit", "N/A")[:200]}

Produce the final report."""

    result = call_claude(api_key, system_prompt, user_message)

    return {
        "agent":      "Orchestrator Agent",
        "role":       "Synthesis & Final Report",
        "content":    result["content"],
        "score":      None,
        "latency_ms": result["latency_ms"]
    }


# =============================================================================
# BENCHMARK: Single-agent baseline (for comparison)
# =============================================================================

def single_agent_baseline(api_key: str, code: str, language: str) -> dict:
    """
    Runs a single-agent review as a baseline for benchmarking.
    Used in the Benchmark tab to show multi-agent vs single-agent comparison.
    """
    system_prompt = "You are a code reviewer. Review this code for quality, security, and suggest improvements."
    user_message  = f"Review this {language} code:\n```{language}\n{code}\n```"

    start  = time.time()
    result = call_claude(api_key, system_prompt, user_message)

    content     = result["content"]
    latency_ms  = round((time.time() - start) * 1000, 1)
    issue_count = len(re.findall(r'\n\s*[-•*]|\n\s*\d+\.', content))

    return {
        "output":               content,
        "latency_ms":           result["latency_ms"],
        "issues_found":         issue_count,
        "has_security_section": bool(re.search(r'security|vulnerab', content, re.I)),
        "has_refactor_section": bool(re.search(r'refactor|improve', content, re.I)),
    }


# =============================================================================
# PIPELINE: Runs all agents in sequence
# =============================================================================

def run_pipeline(code: str, language: str, api_key: str) -> dict:
    """
    The main pipeline. Runs all 5 agents in order and returns everything.

    Flow:
        Static Tools → Reviewer → Security → Refactor → Critic → Orchestrator
                                                                       ↓
                                                               Final Report

    Returns a dict with all agent outputs, ready to be sent as JSON to the frontend.
    """
    pipeline_start = time.time()

    # --- Step 1: Static analysis tools (no AI) ---
    tools = run_static_tools(code, language)

    # --- Step 2: Reviewer Agent ---
    review = reviewer_agent(api_key, code, language, tools)

    # --- Step 3: Security Agent ---
    security = security_agent(api_key, code, language, tools)

    # --- Step 4: Refactor Agent (uses reviewer findings) ---
    refactor = refactor_agent(api_key, code, language, review["content"])

    # --- Step 5: Critic Agent (challenges the three above) ---
    critic = critic_agent(
        api_key, code,
        review["content"],
        security["content"],
        refactor["content"]
    )

    # --- Step 6: Orchestrator Agent (synthesizes everything) ---
    orchestrator = orchestrator_agent(
        api_key, code, language,
        review["content"],
        security["content"],
        refactor["content"],
        critic["content"],
        tools
    )

    # --- Extract refactored code from refactor agent output ---
    refactored_code = _extract_code_block(refactor["content"]) or refactor["content"]

    # --- Baseline benchmark ---
    baseline = single_agent_baseline(api_key, code, language)

    # --- Count issues for benchmark comparison ---
    multi_issues = len(re.findall(r'\n\s*[-•*]|\n\s*\d+\.', 
                                   review["content"] + security["content"] + refactor["content"]))

    total_ms = round((time.time() - pipeline_start) * 1000, 1)

    return {
        "review":         review,
        "security":       security,
        "refactor":       refactor,
        "critic":         critic,
        "orchestrator":   orchestrator,
        "refactored_code": refactored_code,
        "tool_outputs":   tools,
        "benchmark": {
            "single_agent": baseline,
            "multi_agent": {
                "latency_ms":           total_ms,
                "issues_found":         multi_issues,
                "has_security_section": True,
                "has_refactor_section": True,
                "agents_used":          5,
                "critic_active":        True,
            },
            "improvement": {
                "issues_delta":       multi_issues - baseline["issues_found"],
                "latency_overhead_ms": round(total_ms - baseline["latency_ms"], 1),
            }
        },
        "total_latency_ms": total_ms
    }


# =============================================================================
# PRIVATE HELPERS
# =============================================================================

def _extract_score(text: str):
    """Pulls the first X/10 score out of agent text. Returns float or None."""
    match = re.search(r'(\d+(?:\.\d+)?)\s*/\s*10', text)
    return float(match.group(1)) if match else None


def _extract_code_block(text: str):
    """Pulls the first fenced code block out of text. Returns str or None."""
    match = re.search(r'```(?:\w+)?\n([\s\S]*?)```', text)
    return match.group(1).strip() if match else None
