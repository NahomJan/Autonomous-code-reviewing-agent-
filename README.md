# CodeSentinel v2.0
### Agentic LLM System for Code Review, Refactoring & Security Hardening

**Group 5** | Makanakaishe Nyamajiwa · Rukiriza Herman · Nahom Teklay · Vincent Chisina

---

## How to Run (3 steps)

**Step 1 — Install Python dependencies**
```bash
pip install -r requirements.txt
```

**Step 2 — Start the server**
```bash
python app.py
```

**Step 3 — Open your browser**
```
http://localhost:5000
```

Enter your Anthropic API key in the UI and paste some code. That's it.

---

## File Structure

```
codesentinel_v2/
│
├── app.py               ← START HERE. The web server. Run this.
├── agents.py            ← All 5 AI agents + the pipeline logic
├── config.py            ← Settings (port, model, limits)
├── requirements.txt     ← Python packages needed
├── start.sh             ← Convenience script (runs pip install + python app.py)
│
└── templates/
    └── index.html       ← The web UI (served by Flask at GET /)
```

**Every file is heavily commented. Read them top to bottom to understand the system.**

---

## The 5 Agents

| # | Agent | What it does |
|---|-------|-------------|
| 1 | 🔧 Static Tools | Runs pylint (quality) + bandit (security) — no AI |
| 2 | 🔍 Reviewer | Reviews code for style, readability, best practices |
| 3 | 🛡️ Security | Finds vulnerabilities, injection risks, unsafe patterns |
| 4 | ♻️ Refactor | Produces a complete refactored version of the code |
| 5 | ⚡ Critic | Challenges the 3 agents above — finds what they missed |
| 6 | 🎯 Orchestrator | Synthesizes everything into one final prioritised report |

---

## API Endpoints

| Method | URL | What it does |
|--------|-----|-------------|
| GET | `/` | Serves the web UI |
| POST | `/api/analyze` | Runs the full 5-agent pipeline |
| GET | `/api/sample` | Returns a sample vulnerable Python file |
| GET | `/api/health` | Server health check |

### POST /api/analyze — Request Body
```json
{
  "code":     "def login(user, pwd): ...",
  "language": "python",
  "api_key":  "sk-ant-..."
}
```

---

## Requirements

- Python 3.9 or higher
- An Anthropic API key (get one free at [console.anthropic.com](https://console.anthropic.com))
- Internet connection (to call the Claude API)
