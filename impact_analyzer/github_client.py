"""GitHub PR comment client."""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any

import requests


@dataclass
class GitHubClient:
    """Posts impact reports as PR comments."""

    token: str
    repo: str  # "owner/repo"

    @classmethod
    def from_env(cls) -> GitHubClient:
        token = os.environ.get("GITHUB_TOKEN", "")
        repo = os.environ.get("GITHUB_REPOSITORY", "")
        if not token:
            raise EnvironmentError("GITHUB_TOKEN environment variable is not set")
        if not repo:
            raise EnvironmentError(
                "GITHUB_REPOSITORY environment variable is not set"
            )
        return cls(token=token, repo=repo)

    def post_pr_comment(self, pr_number: int, body: str) -> dict[str, Any]:
        """Post or update a comment on a pull request.

        If a previous impact report comment exists (identified by a marker),
        it will be updated. Otherwise a new comment is created.
        """
        marker = "<!-- release-impact-analyzer -->"
        full_body = f"{marker}\n{body}"

        existing_id = self._find_existing_comment(pr_number, marker)

        if existing_id:
            return self._update_comment(existing_id, full_body)
        return self._create_comment(pr_number, full_body)

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"token {self.token}",
            "Accept": "application/vnd.github.v3+json",
        }

    def _find_existing_comment(self, pr_number: int, marker: str) -> int | None:
        url = f"https://api.github.com/repos/{self.repo}/issues/{pr_number}/comments"
        resp = requests.get(url, headers=self._headers(), timeout=10)
        resp.raise_for_status()
        for comment in resp.json():
            if marker in comment.get("body", ""):
                return comment["id"]
        return None

    def _create_comment(self, pr_number: int, body: str) -> dict[str, Any]:
        url = f"https://api.github.com/repos/{self.repo}/issues/{pr_number}/comments"
        resp = requests.post(
            url, headers=self._headers(), json={"body": body}, timeout=10
        )
        resp.raise_for_status()
        return resp.json()

    def _update_comment(self, comment_id: int, body: str) -> dict[str, Any]:
        url = f"https://api.github.com/repos/{self.repo}/issues/comments/{comment_id}"
        resp = requests.patch(
            url, headers=self._headers(), json={"body": body}, timeout=10
        )
        resp.raise_for_status()
        return resp.json()
