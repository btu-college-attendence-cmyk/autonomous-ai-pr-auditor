from pydantic import BaseModel, Field
from typing import List, Literal

class CodeIssue(BaseModel):
    file_path: str = Field(description="Path of the file where the issue was found")
    line_hint: str = Field(description="Approximate line number or code snippet")
    severity: Literal["CRITICAL", "HIGH", "MEDIUM", "LOW"]
    category: Literal["Security", "Bug/Logic", "Performance", "Test Quality", "Maintainability"]
    message: str = Field(description="Clear, senior-engineer explanation of why this is an issue")
    suggested_fix: str = Field(description="Concrete code fix or refactored snippet")

class PRReviewReport(BaseModel):
    summary: str = Field(description="High-level executive summary of the PR changes")
    quality_score: Literal["A", "B", "C", "D", "F"]
    approve_recommendation: bool = Field(description="True if safe to merge, False if blocking issues exist")
    issues: List[CodeIssue] = Field(default_factory=list)
