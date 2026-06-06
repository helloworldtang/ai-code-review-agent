from typing import List, Literal
from pydantic import BaseModel, Field


class CodeReviewIssue(BaseModel):
    file: str = Field(description="File path where the issue was found")
    line_number: int = Field(description="Line number of the issue")
    severity: Literal["high", "medium", "low"] = Field(description="Issue severity")
    category: Literal["bug", "security", "performance", "style", "maintainability"] = Field(
        description="Issue category"
    )
    description: str = Field(description="Clear description of the problem")
    suggestion: str = Field(description="Suggested fix with code example if applicable")


class CodeReviewResult(BaseModel):
    summary: str = Field(description="Overall review summary")
    quality_score: int = Field(description="Quality score from 1 (poor) to 10 (excellent)", ge=1, le=10)
    issues: List[CodeReviewIssue] = Field(description="List of issues found")


class FileToReview(BaseModel):
    file: str = Field(description="File path")
    reason: str = Field(description="Why this file needs detailed review")


class QuickScanResult(BaseModel):
    files: List[FileToReview] = Field(description="Files that need detailed review")
