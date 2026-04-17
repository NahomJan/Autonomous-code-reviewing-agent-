# =============================================================================
# config.py — CodeSentinel Configuration
# =============================================================================
# All settings live here. Change PORT, MODEL, or MAX_CODE_LENGTH as needed.
# =============================================================================

import os

# ── Server settings ───────────────────────────────────────────────────────────
PORT = 5000
HOST = "0.0.0.0"   # 0.0.0.0 means accessible from any device on your network
DEBUG = False      # Set True only during development

# ── Anthropic model ───────────────────────────────────────────────────────────
# The Claude model all 5 agents will use.
CLAUDE_MODEL = "claude-sonnet-4-20250514"

# Max tokens each agent can return (higher = more detailed but slower)
MAX_TOKENS = 1500

# ── Code limits ───────────────────────────────────────────────────────────────
MAX_CODE_LENGTH = 8000   # characters

# ── API Key ───────────────────────────────────────────────────────────────────
# Option 1: Set environment variable before running:  export ANTHROPIC_API_KEY=sk-ant-...
# Option 2: User enters it directly in the web UI (passed per request)
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
