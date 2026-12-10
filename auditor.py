import os
from github import Github, GithubException
from google import genai
from google.genai import types
from models import PRReviewReport

SYSTEM_PROMPT = """
You are a Staff Software Engineer & Security Auditor performing a strict Pull Request review.
Analyze the provided git diff carefully against production standards:
1. Security: Flag SQL injection, XSS, hardcoded secrets/tokens, insecure deserialization, or missing auth checks.
2. Logic & Concurrency: Catch race conditions, unhandled exceptions, null/None dereferences, and infinite loops.
3. Test Integrity: Flag superficial or "faked" tests (e.g., excessive mocking that bypasses real logic, missing edge cases).
4. Performance: Identify N+1 queries, memory leaks, or blocking I/O in async paths.

Be concrete, cite exact file paths, and provide production-ready code fixes. Do not nitpick formatting unless it causes bugs.
"""

def fetch_pr_diff(repo_name: str, pr_number: int, github_token: str, max_chars: int = 45000) -> str:
    """Safely fetches diffs across ALL modified files in a PR, skipping binary/deleted files."""
    g = Github(github_token)
    repo = g.get_repo(repo_name)
    pr = repo.get_pull(pr_number)

    diff_chunks = [f"PR Title: {pr.title}\nPR Description: {pr.body or 'No description provided.'}\n"]
    total_chars = len(diff_chunks[0])

    for file in pr.get_files():
        # Skip deleted files or files without text patches (e.g., images, binaries)
        if file.status == "removed" or not file.patch:
            continue

        chunk = f"\n--- File: {file.filename} ({file.status}) ---\n{file.patch}\n"
        if total_chars + len(chunk) > max_chars:
            diff_chunks.append("\n[TRUNCATED: Remaining files skipped due to token safety limit]")
            break

        diff_chunks.append(chunk)
        total_chars += len(chunk)

    if len(diff_chunks) == 1:
        raise ValueError("No reviewable text code changes found in this Pull Request.")

    return "".join(diff_chunks)

def analyze_pr_with_ai(repo_name: str, pr_number: int, github_token: str, gemini_api_key: str) -> PRReviewReport:
    """Fetches PR diff and runs structured LLM code auditing."""
    diff_text = fetch_pr_diff(repo_name, pr_number, github_token)

    client = genai.Client(api_key=gemini_api_key)
    response = client.models.generate_content(
        model="gemini-2.5-pro",
        contents=f"Review the following Pull Request diff:\n\n{diff_text}",
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            temperature=0.2,  # Low temperature for deterministic, analytical reviews
            response_mime_type="application/json",
            response_schema=PRReviewReport,
        ),
    )

    # Parse directly into validated Pydantic model
    return PRReviewReport.model_validate_json(response.text)

def format_review_markdown(report: PRReviewReport) -> str:
    """Formats the structured audit report into a clean GitHub PR comment."""
    status_badge = "✅ **Ready to Merge**" if report.approve_recommendation else "🛑 **Changes Requested**"
    md = [
        f"## 🤖 Autonomous AI Code Audit | Grade: `{report.quality_score}`",
        f"**Status:** {status_badge}\n",
        f"### 📋 Summary\n{report.summary}\n",
    ]

    if not report.issues:
        md.append("✨ No critical security, logic, or performance issues detected.")
    else:
        md.append(f"### 🔍 Issues Found ({len(report.issues)})\n")
        for idx, issue in enumerate(report.issues, 1):
            md.append(
                f"#### {idx}. `[{issue.severity}]` {issue.category} in `{issue.file_path}`\n"
                f"- **Context:** `{issue.line_hint}`\n"
                f"- **Issue:** {issue.message}\n"
                f"- **Suggested Fix:**\n```python\n{issue.suggested_fix}\n```\n"
            )

    return "\n".join(md)
