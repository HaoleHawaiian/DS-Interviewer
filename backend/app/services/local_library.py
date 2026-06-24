"""Read job description files from the local repository checkout."""

from dataclasses import dataclass
from pathlib import Path

from app.config import settings
from app.services.doc_type import is_supported_filename


@dataclass
class LocalLibraryFile:
    path: str
    name: str
    content: bytes


def resolve_library_root() -> Path:
    backend_dir = Path(__file__).resolve().parents[2]
    repo_root = backend_dir.parent
    library_path = settings.library_local_path or settings.github_library_path
    return (repo_root / library_path).resolve()


def local_library_available() -> bool:
    root = resolve_library_root()
    if not root.is_dir():
        return False
    for path in root.rglob("*"):
        if path.is_file() and path.name != "README.md" and is_supported_filename(path.name):
            return True
    return False


def list_local_library_files() -> list[LocalLibraryFile]:
    root = resolve_library_root()
    if not root.is_dir():
        raise ValueError(
            f"Local library folder not found at '{root}'. "
            "Add files under job-descriptions/ or set GITHUB_REPO."
        )

    files: list[LocalLibraryFile] = []
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        if path.name == "README.md":
            continue
        if not is_supported_filename(path.name):
            continue

        relative_path = path.relative_to(root).as_posix()
        files.append(
            LocalLibraryFile(
                path=relative_path,
                name=relative_path,
                content=path.read_bytes(),
            )
        )

    if not files:
        raise ValueError(
            f"No supported files (.pdf, .txt, .md) found under '{root.name}/'"
        )

    return files
