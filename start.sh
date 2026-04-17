#!/bin/bash
# =============================================================================
# start.sh — CodeSentinel Startup Script
# =============================================================================
# Run this file to start the app:
#
#     chmod +x start.sh
#     ./start.sh
#
# Then open http://localhost:5000 in your browser.
# =============================================================================

echo ""
echo "======================================================="
echo "  CodeSentinel v2.0 — Multi-Agent Code Review System"
echo "  Group 5: Nyamajiwa | Rukiriza | Teklay | Chisina"
echo "======================================================="
echo ""

# Step 1: Install Python packages
echo "Step 1: Installing dependencies..."
pip install -r requirements.txt -q --break-system-packages 2>/dev/null \
  || pip install -r requirements.txt -q
echo "  Done."
echo ""

# Step 2: Check for API key in environment
if [ -z "$ANTHROPIC_API_KEY" ]; then
  echo "Note: ANTHROPIC_API_KEY is not set as an environment variable."
  echo "  That is fine — you can enter your API key directly in the web UI."
  echo ""
else
  echo "Anthropic API key found in environment."
  echo ""
fi

# Step 3: Start the server
echo "Starting server at http://localhost:5000"
echo "Open that URL in your browser."
echo "Press Ctrl+C to stop."
echo ""

python app.py
