import os
import streamlit as st
from dotenv import load_dotenv
from auditor import analyze_pr_with_ai, format_review_markdown

load_dotenv()

st.set_page_config(page_title="Autonomous AI PR Auditor", page_icon="🤖", layout="wide")

st.title("🤖 Autonomous AI Code Reviewer & PR Auditor")
st.caption("Production-grade static & LLM-powered Pull Request auditing with structured Pydantic validation.")

with st.sidebar:
    st.header("🔑 Credentials")
    github_token = st.text_input("GitHub Personal Access Token", value=os.getenv("GITHUB_TOKEN", ""), type="password")
    gemini_key = st.text_input("Gemini API Key", value=os.getenv("GEMINI_API_KEY", ""), type="password")
    st.info("Tokens are used only in-memory for this session.")

col1, col2 = st.columns([3, 1])
with col1:
    repo_name = st.text_input("Repository (owner/repo)", placeholder="e.g., tiangolo/fastapi")
with col2:
    pr_number = st.number_input("PR Number", min_value=1, step=1, value=1)

if st.button("🚀 Run Deep PR Audit", type="primary"):
    if not github_token or not gemini_key or not repo_name:
        st.error("Please provide Repository name, GitHub Token, and Gemini API Key.")
    else:
        with st.spinner(f"Fetching diffs and auditing {repo_name} #{pr_number}..."):
            try:
                report = analyze_pr_with_ai(repo_name.strip(), int(pr_number), github_token, gemini_key)

                # Top Metrics Row
                m1, m2, m3 = st.columns(3)
                m1.metric("Code Quality Grade", report.quality_score)
                m2.metric("Issues Detected", len(report.issues))
                m3.metric("Merge Recommendation", "Approve ✅" if report.approve_recommendation else "Block 🛑")

                st.subheader("📋 Executive Summary")
                st.write(report.summary)

                st.subheader("🔍 Detailed Audit Findings")
                if not report.issues:
                    st.success("No security, logic, or test-integrity issues found!")
                else:
                    for issue in report.issues:
                        with st.expander(f"[{issue.severity}] {issue.category} — {issue.file_path}", expanded=True):
                            st.markdown(f"**Location:** `{issue.line_hint}`")
                            st.markdown(f"**Analysis:** {issue.message}")
                            st.markdown("**Suggested Production Fix:**")
                            st.code(issue.suggested_fix, language="python")

                with st.expander("📄 View Raw Markdown Comment (For GitHub)"):
                    st.code(format_review_markdown(report), language="markdown")

            except Exception as e:
                st.error(f"Audit Error: {e}")
