![AI Code Reviewer Banner](docs/banner.svg)

# 🤖 AI-Powered Code Reviewer

An intelligent, LLM-powered code review assistant that analyzes source code across multiple
programming languages and delivers human-like, context-aware feedback — bugs, security
vulnerabilities, performance bottlenecks, code smells, complexity estimates, and refactored
code suggestions, all with natural-language explanations.

Built to go beyond traditional static analysis tools by leveraging large language models to
reason about code the way a senior engineer would in a pull request review.

![Python](https://img.shields.io/badge/Python-3.10+-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688)
![License](https://img.shields.io/badge/license-MIT-green)

---

## ✨ Features

- 📋 **Paste or upload code** through a lightweight web UI
- 🌐 **Multi-language support** — Python, Java, JavaScript, TypeScript, C++, C, C#, Go, Rust, Ruby, PHP, and more
- 🐛 **Bug & code smell detection** with severity ratings
- 🔒 **Security vulnerability analysis** (SQL injection, unsafe deserialization, hardcoded secrets, etc.)
- ⚡ **Performance bottleneck identification**
- 📊 **Time & space complexity estimation** with reasoning
- 🔧 **Refactored code suggestions** with explanations
- 🗣️ **Natural-language explanations** for every recommendation, not just error codes
- 📄 **Downloadable PDF review report**
- 🔌 **Provider-agnostic LLM layer** — swap Anthropic for OpenAI or another provider with one file change

## 📸 Screenshot

![App Screenshot](docs/screenshot.svg)

*(Tip: record a real demo GIF once the app is running — see `docs/DEMO_SCRIPT.md` for a
step-by-step guide — and swap it in here for maximum resume/portfolio impact.)*

## 🏗️ Architecture

```
Browser (HTML/CSS/JS)
        │
        ▼
FastAPI backend (app/main.py)
        │
        ├── app/prompts.py       → structured review prompt templates
        ├── app/llm_service.py   → calls Anthropic API, parses JSON response
        ├── app/models.py        → Pydantic schemas (request/response contracts)
        └── app/report_generator.py → renders review results as a PDF
```

The LLM is instructed (via a strict system prompt) to return a structured JSON review — issues,
severities, complexity estimates, and refactor suggestions — which the backend validates against
a Pydantic schema before sending it to the frontend or PDF generator. This keeps the LLM's
freeform reasoning bounded to a predictable, renderable data contract.

## 🚀 Getting Started

### Prerequisites
- Python 3.10+
- An [Anthropic API key](https://console.anthropic.com/)

### Installation

```bash
git clone https://github.com/<your-username>/ai-code-reviewer.git
cd ai-code-reviewer

python3 -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate

pip install -r requirements.txt

cp .env.example .env
# then edit .env and add your ANTHROPIC_API_KEY
```

### Run

```bash
uvicorn app.main:app --reload
```

Open **http://127.0.0.1:8000** in your browser, paste some code, pick a language, and click
**Review Code**.

### Try it with the included sample

`sample_code/buggy_example.py` contains an intentionally vulnerable/inefficient snippet
(SQL injection, O(n²) duplicate-finding, unguarded division) you can paste in to see the
reviewer in action.

## 📡 API Reference

| Method | Endpoint         | Description                                  |
|--------|------------------|-----------------------------------------------|
| GET    | `/api/health`    | Health check                                   |
| GET    | `/api/languages` | List supported languages                       |
| POST   | `/api/review`    | Run an LLM review on submitted code            |
| POST   | `/api/report`    | Generate a downloadable PDF for a review       |

**Example request:**

```bash
curl -X POST http://127.0.0.1:8000/api/review \
  -H "Content-Type: application/json" \
  -d '{"code": "def add(a,b): return a+b", "language": "python"}'
```

**Example response (truncated):**

```json
{
  "language": "python",
  "summary": "Simple function with no significant issues...",
  "overall_quality_score": 85,
  "issues": [],
  "complexity": {
    "time_complexity": "O(1)",
    "space_complexity": "O(1)",
    "reasoning": "Constant-time arithmetic operation."
  },
  "refactor_suggestions": [],
  "best_practices_notes": ["Consider adding type hints for clarity."]
}
```

## 🗺️ Roadmap

- [ ] GitHub repository / PR-level analysis (auto-review on push)
- [ ] Inline diff view for suggested refactors
- [ ] Support for uploading multi-file projects / zip archives
- [ ] CI integration (GitHub Actions bot that comments on PRs)
- [ ] Configurable rule sets per team / organization

## 🛠️ Tech Stack

- **Backend:** Python, FastAPI
- **LLM:** Anthropic Claude API (provider-agnostic design)
- **PDF Generation:** ReportLab
- **Frontend:** Vanilla HTML/CSS/JS (no framework dependency)

## 📄 License

This project is licensed under the [MIT License](LICENSE).

---

*Built as a demonstration of applying LLMs to real-world developer tooling — combining prompt
engineering, structured output validation, and a full-stack delivery pipeline.*
