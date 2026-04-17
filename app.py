# =============================================================================
# app.py — CodeSentinel Web Server
# =============================================================================
#
# This is the main entry point. Run this file to start the app:
#
#     python app.py
#
# Then open your browser at:  http://localhost:5000
#
# How it works:
#   - GET  /              → serves the web UI (templates/index.html)
#   - POST /api/analyze   → runs the full 5-agent AI pipeline
#   - GET  /api/sample    → returns a sample vulnerable Python file
#   - GET  /api/health    → health check (confirms server is running)
# =============================================================================

from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
import traceback

from config import PORT, HOST, DEBUG
from agents import run_pipeline

# Create the Flask app
# template_folder tells Flask where to find HTML files
app = Flask(__name__, template_folder="templates")
CORS(app)  # Allow requests from any origin (needed for local dev)


# =============================================================================
# ROUTE: Home page — serves the web UI
# =============================================================================

@app.route("/")
def index():
    """Serves the main web interface."""
    return render_template("index.html")


# =============================================================================
# ROUTE: POST /api/analyze — runs the full AI pipeline
# =============================================================================

@app.route("/api/analyze", methods=["POST"])
def analyze():
    """
    Accepts code + language + api_key, runs all 5 agents, returns full results.

    Expected JSON body:
        {
          "code":     str,  — the code to analyze
          "language": str,  — e.g. "python", "javascript"
          "api_key":  str   — Anthropic API key (from the UI input)
        }

    Returns JSON with all agent outputs, scores, refactored code, and benchmark.
    """
    try:
        # --- Parse incoming request ---
        body     = request.get_json()
        code     = body.get("code",     "").strip()
        language = body.get("language", "python").strip()
        api_key  = body.get("api_key",  "").strip()

        # --- Validate inputs ---
        if not code:
            return jsonify({"error": "No code provided. Please paste some code first."}), 400

        if not api_key:
            return jsonify({"error": "No API key provided. Please enter your Anthropic API key."}), 400

        if len(code) > 8000:
            return jsonify({"error": "Code is too long (max 8000 characters). Please paste a smaller snippet."}), 400

        # --- Run the pipeline ---
        results = run_pipeline(code, language, api_key)

        return jsonify(results)

    except Exception as e:
        # Print full traceback to server console for debugging
        traceback.print_exc()

        # Return a clean error message to the frontend
        error_msg = str(e)
        if "authentication" in error_msg.lower() or "api_key" in error_msg.lower():
            error_msg = "Invalid API key. Please check your Anthropic API key and try again."
        elif "rate_limit" in error_msg.lower():
            error_msg = "Rate limit hit. Please wait a moment and try again."

        return jsonify({"error": error_msg}), 500


# =============================================================================
# ROUTE: GET /api/sample — returns a sample vulnerable Python file
# =============================================================================

@app.route("/api/sample", methods=["GET"])
def sample():
    """Returns a sample Python file with intentional vulnerabilities for demo purposes."""
    sample_code = '''import sqlite3
import os
import subprocess
import pickle

# ----------------------------------------------------------------
# WARNING: This code is intentionally vulnerable for demo purposes.
# It contains SQL injection, command injection, path traversal,
# insecure deserialization, and hardcoded credentials.
# ----------------------------------------------------------------

# VULNERABILITY 1: SQL Injection
# The username is inserted directly into the SQL query string.
# An attacker can input: ' OR '1'='1 to bypass authentication.
def login(username, password):
    conn = sqlite3.connect("users.db")
    query = "SELECT * FROM users WHERE username='" + username + "' AND password='" + password + "'"
    return conn.execute(query).fetchone()


# VULNERABILITY 2: Command Injection
# User input is passed directly to the shell.
# An attacker can input: .; rm -rf / to run arbitrary commands.
def list_files(directory):
    result = subprocess.call("ls " + directory, shell=True)
    return result


# VULNERABILITY 3: Insecure Deserialization
# pickle.load can execute arbitrary code embedded in the file.
def load_user_data(filepath):
    with open(filepath, "rb") as f:
        return pickle.load(f)


# VULNERABILITY 4: Path Traversal + Hardcoded Credentials
# An attacker can input: ../../etc/passwd to read any file.
def read_report(filename):
    base_dir   = "/var/reports/"
    full_path  = base_dir + filename   # No path sanitization!
    admin_pass = "admin123"            # Hardcoded password!
    secret_key = "supersecretkey"      # Hardcoded secret!

    with open(full_path) as f:
        return f.read()


# STYLE ISSUES: Poor naming, no docstrings, inconsistent formatting
class datamgr:
    def __init__(self):
        self.d=[]
    def add(self,item):
        self.d.append(item)
    def getAll(self):
        return self.d
    def removeItem(self,i):
        del self.d[i]
    def srch(self,t):
        res=[]
        for i in range(len(self.d)):
            if t in str(self.d[i]):
                res.append(self.d[i])
        return res
'''
    return jsonify({"code": sample_code, "language": "python"})


# =============================================================================
# ROUTE: GET /api/health — confirms server is running
# =============================================================================

@app.route("/api/health", methods=["GET"])
def health():
    """Simple health check endpoint."""
    return jsonify({
        "status":  "running",
        "model":   "claude-sonnet-4-20250514",
        "agents":  5,
        "version": "2.0"
    })


# =============================================================================
# START THE SERVER
# =============================================================================

if __name__ == "__main__":
    print("")
    print("=" * 55)
    print("  CodeSentinel — Multi-Agent Code Review System")
    print("  Group 5: Nyamajiwa · Rukiriza · Teklay · Chisina")
    print("=" * 55)
    print(f"  Server starting on http://localhost:{PORT}")
    print(f"  Open that URL in your browser to use the app.")
    print(f"  Press Ctrl+C to stop.")
    print("=" * 55)
    print("")

    app.run(host=HOST, port=PORT, debug=DEBUG)
