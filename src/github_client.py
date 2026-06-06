import requests


class GitHubClient:
    BASE_URL = "https://api.github.com"

    def __init__(self, token: str):
        self.token = token
        self.session = requests.Session()
        self.session.headers.update(
            {
                "Authorization": f"token {token}",
                "Accept": "application/vnd.github.v3.diff",
            }
        )

    def get_pr_diff(self, repo_name: str, pr_number: int) -> str:
        url = f"{self.BASE_URL}/repos/{repo_name}/pulls/{pr_number}"
        resp = self.session.get(url)
        resp.raise_for_status()
        return resp.text

    def get_pr_info(self, repo_name: str, pr_number: int) -> dict:
        url = f"{self.BASE_URL}/repos/{repo_name}/pulls/{pr_number}"
        headers = {"Accept": "application/vnd.github.v3+json"}
        resp = self.session.get(url, headers=headers)
        resp.raise_for_status()
        return resp.json()

    def post_comment(self, repo_name: str, pr_number: int, body: str):
        url = f"{self.BASE_URL}/repos/{repo_name}/issues/{pr_number}/comments"
        resp = self.session.post(url, json={"body": body})
        resp.raise_for_status()
        return resp.json()
