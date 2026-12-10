import os
import hmac
import hashlib
from fastapi import FastAPI, Request, HTTPException, BackgroundTasks, Header
from pydantic import BaseModel
from dotenv import load_dotenv
from github import Github
from auditor import analyze_pr_with_ai, format_review_markdown

load_dotenv()

app = FastAPI(title="Autonomous AI PR Auditor API", version="1.0.0")

class ManualReviewRequest(BaseModel):
    repo: str
    pr_number: int
    github_token: str | None = None
    gemini_api_key: str | None = None

def verify_github_signature(payload_body: bytes, signature_header: str | None, secret: str | None) -> bool:
    """Verifies that the webhook request genuinely came from GitHub."""
    if not secret:
        return True  # Skip verification only if secret is not configured in local dev
    if not signature_header:
        return False
    hash_object = hmac.new(secret.encode("utf-8"), msg=payload_body, digestmod=hashlib.sha256)
    expected_signature = "sha256=" + hash_object.hexdigest()
    return hmac.compare_digest(expected_signature, signature_header)

def process_and_comment_pr(repo_name: str, pr_number: int, gh_token: str, ai_key: str):
    """Background worker that audits the PR and posts a formatted comment on GitHub."""
    try:
        report = analyze_pr_with_ai(repo_name, pr_number, gh_token, ai_key)
        markdown_comment = format_review_markdown(report)

        g = Github(gh_token)
        repo = g.get_repo(repo_name)
        pr = repo.get_pull(pr_number)
        pr.create_issue_comment(markdown_comment)
    except Exception as e:
        print(f"[ERROR] Failed to audit {repo_name}#{pr_number}: {e}")

@app.post("/api/review-pr")
def review_pr_endpoint(req: ManualReviewRequest):
    gh_token = req.github_token or os.getenv("GITHUB_TOKEN")
    ai_key = req.gemini_api_key or os.getenv("GEMINI_API_KEY")

    if not gh_token or not ai_key:
        raise HTTPException(status_code=400, detail="Missing GitHub Token or Gemini API Key.")

    try:
        report = analyze_pr_with_ai(req.repo, req.pr_number, gh_token, ai_key)
        return report.model_dump()
    except ValueError as ve:
        raise HTTPException(status_code=422, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Audit failed: {str(e)}")

@app.post("/github-webhook")
async def github_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    x_hub_signature_256: str | None = Header(default=None),
):
    raw_body = await request.body()
    webhook_secret = os.getenv("GITHUB_WEBHOOK_SECRET")

    if not verify_github_signature(raw_body, x_hub_signature_256, webhook_secret):
        raise HTTPException(status_code=401, detail="Invalid GitHub webhook signature.")

    payload = await request.json()
    action = payload.get("action")

    if action in {"opened", "synchronize", "reopened"} and "pull_request" in payload:
        pr_number = payload["number"]
        repo_name = payload["repository"]["full_name"]
        gh_token = os.getenv("GITHUB_TOKEN")
        ai_key = os.getenv("GEMINI_API_KEY")

        if gh_token and ai_key:
            # Run asynchronously so GitHub doesn't time out waiting for LLM response
            background_tasks.add_task(process_and_comment_pr, repo_name, pr_number, gh_token, ai_key)
            return {"status": "queued", "repo": repo_name, "pr": pr_number}

    return {"status": "ignored", "reason": f"Action '{action}' does not require audit."}
