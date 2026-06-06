import argparse
import logging
import sys

from src.config import Config
from src.github_client import GitHubClient
from src.reviewer import CodeReviewer, format_review_report

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)


def review_github_pr(repo_name: str, pr_number: int, post_comment: bool = False):
    config = Config()
    config.validate()

    if not config.github_token:
        raise ValueError("GITHUB_TOKEN is required for reviewing GitHub PRs")

    gh = GitHubClient(config.github_token)
    logger.info("Fetching diff for %s PR #%d...", repo_name, pr_number)
    diff = gh.get_pr_diff(repo_name, pr_number)

    if not diff or not diff.strip():
        print("PR has no diff (possibly empty or already merged).")
        return

    logger.info("Got diff (%d chars), starting review...", len(diff))
    reviewer = CodeReviewer(config)
    result = reviewer.review(diff)
    report = format_review_report(result)

    print(report)

    if post_comment:
        logger.info("Posting review comment to GitHub...")
        gh.post_comment(repo_name, pr_number, report)
        logger.info("Review comment posted.")

    return result


def review_local_diff(diff_text: str):
    config = Config()
    config.validate()

    reviewer = CodeReviewer(config)
    result = reviewer.review(diff_text)
    report = format_review_report(result)

    print(report)
    return result


def main():
    parser = argparse.ArgumentParser(description="AI Code Review Agent powered by DeepSeek")
    sub = parser.add_subparsers(dest="command", required=True)

    pr_parser = sub.add_parser("pr", help="Review a GitHub Pull Request")
    pr_parser.add_argument("--repo", required=True, help="Repository name (e.g. owner/repo)")
    pr_parser.add_argument("--pr", required=True, type=int, help="PR number")
    pr_parser.add_argument("--comment", action="store_true", help="Post review as PR comment")

    diff_parser = sub.add_parser("diff", help="Review a local diff")
    diff_parser.add_argument("--file", help="Path to diff file")
    diff_parser.add_argument("--stdin", action="store_true", help="Read diff from stdin")

    args = parser.parse_args()

    if args.command == "pr":
        review_github_pr(args.repo, args.pr, args.comment)
    elif args.command == "diff":
        if args.file:
            with open(args.file) as f:
                diff_text = f.read()
        elif args.stdin:
            diff_text = sys.stdin.read()
        else:
            parser.error("Specify --file or --stdin for diff command")
        review_local_diff(diff_text)


if __name__ == "__main__":
    main()
