# 🤖 Autonomous AI Code Reviewer & PR Auditor

An enterprise-grade, autonomous Pull Request code reviewer and security auditor powered by **Google Gemini (`gemini-2.5-pro`)**, **PyGithub**, **FastAPI**, and **Streamlit** with strict Pydantic structured output validation.

---

## 🌟 Features

- **Strict Staff Engineer System Prompt**: Audits code for Security (SQLi, XSS, tokens), Logic & Concurrency (race conditions, null checks), Test Integrity (faked mocks), and Performance (N+1 queries, blocking I/O).
- **Safe Diff Truncation & Parsing**: Fetches multi-file PR diffs via PyGithub, skips binaries/removed files, and safely truncates at 45k characters for token safety.
- **Structured Pydantic Reports**: Enforces valid JSON outputs (`PRReviewReport` & `CodeIssue`) using Gemini's schema configuration.
- **FastAPI Webhook & REST API**: Supports automated GitHub webhook event listening (`opened`, `synchronize`, `reopened`) with HMAC SHA256 signature verification and background task processing.
- **Streamlit Dashboard (`dashboard.py`)**: Interactive UI for auditing any GitHub PR with quality grades, issue metrics, analysis findings, and copy-ready GitHub markdown comments.

---

## 📁 Project Structure

```text
ai_code_reviewer/
├── models.py      # Pydantic data models (CodeIssue, PRReviewReport)
├── auditor.py     # Core Gemini AI auditing engine & diff fetcher
├── main.py        # FastAPI REST API & GitHub Webhook handler
├── dashboard.py   # Streamlit interactive UI dashboard
├── requirements.txt # Python dependencies
├── .env           # Environment variables configuration
└── README.md      # Project documentation
```

---

## ⚙️ Setup & Installation

1. **Clone or navigate to the project directory**:
   ```bash
   cd C:/Users/choud/AndroidStudioProjects/ai_code_reviewer
   ```

2. **Install dependencies**:
   ```bash
   python -m pip install -r requirements.txt
   ```

3. **Configure environment variables** in `.env`:
   ```env
   GEMINI_API_KEY=your_gemini_api_key_here
   GITHUB_TOKEN=ghp_your_github_token_here
   GITHUB_WEBHOOK_SECRET=my_super_secret_key
   ```

---

## 🚀 Running the Application

### 1. Launch Streamlit Dashboard
```bash
python -m streamlit run dashboard.py
```
Open your browser at `http://localhost:8501` to run deep PR audits interactively.

### 2. Launch FastAPI Backend & Webhook Server
```bash
python -m uvicorn main:app --reload --port 8000
```
- Interactive API Docs available at `http://localhost:8000/docs`
- Webhook endpoint for GitHub: `http://<your-server-ip-or-domain>:8000/github-webhook`
