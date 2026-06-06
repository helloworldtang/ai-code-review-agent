import json
import logging
from typing import Optional

from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import PydanticOutputParser

from src.config import Config
from src.models import CodeReviewResult, QuickScanResult
from src.splitter import split_diff

logger = logging.getLogger(__name__)

QUICK_SCAN_PROMPT = """\
You are a senior code reviewer. Quickly scan this PR diff and identify files that need detailed review.

Focus on files with potential: bugs, security vulnerabilities, performance issues, or significant logic changes.
Skip files that only have minor formatting, import reordering, or trivial changes.

PR Diff:
```
{diff}
```

{format_instructions}

Return ONLY valid JSON matching the schema above."""

DEEP_REVIEW_PROMPT = """\
You are a senior code reviewer performing a detailed review.

For each issue found, provide:
- The exact file path and line number
- Severity: high (must fix), medium (should fix), or low (nice to have)
- Category: bug, security, performance, style, or maintainability
- Clear description of the problem
- Concrete suggestion with code example when applicable

Code Diff:
```
{diff}
```

{format_instructions}

Return ONLY valid JSON matching the schema above."""


class CodeReviewer:
    def __init__(self, config: Optional[Config] = None):
        self.config = config or Config()
        self.config.validate()

        self.fast_llm = ChatOpenAI(
            model=self.config.fast_model,
            temperature=0,
            api_key=self.config.deepseek_api_key,
            base_url=self.config.deepseek_base_url,
        )
        self.deep_llm = ChatOpenAI(
            model=self.config.deep_model,
            temperature=0,
            api_key=self.config.deepseek_api_key,
            base_url=self.config.deepseek_base_url,
        )

    def _invoke_with_retry(self, chain, inputs: dict, max_retries: int = 2):
        for attempt in range(max_retries + 1):
            try:
                return chain.invoke(inputs)
            except json.JSONDecodeError as e:
                if attempt == max_retries:
                    raise
                logger.warning("JSON parse failed (attempt %d), retrying: %s", attempt + 1, e)
            except Exception as e:
                if attempt == max_retries:
                    raise
                logger.warning("LLM call failed (attempt %d), retrying: %s", attempt + 1, e)

    def quick_scan(self, diff: str) -> QuickScanResult:
        parser = PydanticOutputParser(pydantic_object=QuickScanResult)
        prompt = ChatPromptTemplate.from_template(QUICK_SCAN_PROMPT)
        chain = prompt | self.fast_llm | parser
        return self._invoke_with_retry(
            chain,
            {"diff": diff[:8000], "format_instructions": parser.get_format_instructions()},
        )

    def deep_review(self, diff: str) -> CodeReviewResult:
        parser = PydanticOutputParser(pydantic_object=CodeReviewResult)
        prompt = ChatPromptTemplate.from_template(DEEP_REVIEW_PROMPT)
        chain = prompt | self.deep_llm | parser

        chunks = split_diff(diff, self.config.chunk_size, self.config.chunk_overlap)
        logger.info("Split diff into %d chunks for deep review", len(chunks))

        all_issues = []
        for i, chunk in enumerate(chunks):
            logger.info("Reviewing chunk %d/%d (%d chars)", i + 1, len(chunks), len(chunk))
            try:
                result = self._invoke_with_retry(
                    chain,
                    {"diff": chunk, "format_instructions": parser.get_format_instructions()},
                )
                all_issues.extend(result.issues)
            except Exception as e:
                logger.error("Failed to review chunk %d: %s", i + 1, e)

        if not all_issues:
            return CodeReviewResult(
                summary="No significant issues found.",
                quality_score=8,
                issues=[],
            )

        high = sum(1 for i in all_issues if i.severity == "high")
        medium = sum(1 for i in all_issues if i.severity == "medium")
        low = sum(1 for i in all_issues if i.severity == "low")
        score = max(1, 10 - high * 2 - medium - low)

        return CodeReviewResult(
            summary=f"Found {len(all_issues)} issues: {high} high, {medium} medium, {low} low severity.",
            quality_score=score,
            issues=all_issues,
        )

    def review(self, diff: str) -> CodeReviewResult:
        """Full two-tier review: quick scan then deep review on flagged areas."""
        logger.info("Starting quick scan...")
        scan = self.quick_scan(diff)

        if not scan.files:
            logger.info("Quick scan found no files needing detailed review, doing full deep review")
            return self.deep_review(diff)

        logger.info(
            "Quick scan flagged %d files for deep review: %s",
            len(scan.files),
            ", ".join(f.file for f in scan.files),
        )

        from src.splitter import split_diff_by_file

        file_diffs = split_diff_by_file(diff)
        flagged_files = {f.file for f in scan.files}
        relevant_diffs = []
        for fd in file_diffs:
            for ff in flagged_files:
                if ff in fd:
                    relevant_diffs.append(fd)
                    break

        if not relevant_diffs:
            return self.deep_review(diff)

        return self.deep_review("\n".join(relevant_diffs))


def format_review_report(result: CodeReviewResult) -> str:
    """Format a CodeReviewResult into a markdown report."""
    lines = ["## AI Code Review Report\n"]
    lines.append(f"**Quality Score: {result.quality_score}/10**\n")
    lines.append(f"**Summary:** {result.summary}\n")

    if not result.issues:
        lines.append("No issues found. Code looks good!")
        return "\n".join(lines)

    severity_emoji = {"high": "🔴", "medium": "🟡", "low": "🟢"}

    for i, issue in enumerate(result.issues, 1):
        emoji = severity_emoji.get(issue.severity, "⚪")
        lines.append(f"### {emoji} Issue #{i}: [{issue.severity.upper()}] {issue.category}\n")
        lines.append(f"**File:** `{issue.file}`  ")
        lines.append(f"**Line:** {issue.line_number}\n")
        lines.append(f"**Description:** {issue.description}\n")
        lines.append(f"**Suggestion:**\n{issue.suggestion}\n")
        lines.append("---\n")

    return "\n".join(lines)
