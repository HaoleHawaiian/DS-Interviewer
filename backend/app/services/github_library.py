"""Fetch job description files from a GitHub repository."""

import base64
from dataclasses import dataclass

import httpx

from app.config import settings
from app.services.doc_type import is_supported_filename

GITHUB_API = "https://api.github.com"


@dataclass
class GitHubFile:
    path: str
    name: str
    content: bytes


def _parse_repo(repo: str) -> tuple[str, str]:
    repo = repo.strip().strip("/")
    if "/" not in repo:
        raise ValueError("GITHUB_REPO must be in owner/repo format")
    owner, name = repo.split("/", 1)
    return owner, name


def _headers() -> dict[str, str]:
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if settings.github_token:
        headers["Authorization"] = f"Bearer {settings.github_token}"
    return headers


async def list_library_files() -> list[GitHubFile]:
    owner, repo = _parse_repo(settings.github_repo)
    branch = settings.github_branch
    library_path = settings.github_library_path.strip("/")

    async with httpx.AsyncClient(timeout=60.0) as client:
        branch_response = await client.get(
            f"{GITHUB_API}/repos/{owner}/{repo}/branches/{branch}",
            headers=_headers(),
        )
        branch_response.raise_for_status()
        tree_sha = branch_response.json()["commit"]["commit"]["tree"]["sha"]

        tree_response = await client.get(
            f"{GITHUB_API}/repos/{owner}/{repo}/git/trees/{tree_sha}",
            headers=_headers(),
            params={"recursive": "1"},
        )
        tree_response.raise_for_status()
        tree = tree_response.json()

    files: list[GitHubFile] = []
    prefix = f"{library_path}/" if library_path else ""

    for item in tree.get("tree", []):
        if item.get("type") != "blob":
            continue
        path = item["path"]
        if library_path and not path.startswith(prefix):
            continue
        if path.endswith("README.md"):
            continue
        if not is_supported_filename(path):
            continue

        content = await fetch_file_content(owner, repo, path, branch)
        files.append(GitHubFile(path=path, name=path.split("/")[-1], content=content))

    if not files:
        raise ValueError(
            f"No supported files (.pdf, .txt, .md) found under '{library_path or '/'}'"
        )

    return files


async def fetch_file_content(owner: str, repo: str, path: str, branch: str) -> bytes:
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.get(
            f"{GITHUB_API}/repos/{owner}/{repo}/contents/{path}",
            headers=_headers(),
            params={"ref": branch},
        )
        response.raise_for_status()
        data = response.json()

    if data.get("encoding") == "base64":
        return base64.b64decode(data["content"].replace("\n", ""))

    if "download_url" in data:
        async with httpx.AsyncClient(timeout=60.0) as client:
            raw = await client.get(data["download_url"])
            raw.raise_for_status()
            return raw.content

    raise ValueError(f"Could not decode file content for {path}")
