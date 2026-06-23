import re
from dataclasses import dataclass

import httpx

from app.services.doc_type import infer_doc_type_from_path, is_supported_filename
from app.services.google_docs import DOCS_API, extract_text_from_document

DRIVE_API = "https://www.googleapis.com/drive/v3"
FOLDER_MIME = "application/vnd.google-apps.folder"
GOOGLE_DOC_MIME = "application/vnd.google-apps.document"
SUPPORTED_EXPORTS = {
    "application/pdf": ("application/pdf", ".pdf"),
    "text/plain": ("text/plain", ".txt"),
}


@dataclass
class DriveFile:
    file_id: str
    name: str
    mime_type: str
    relative_path: str


def parse_folder_id(folder_url_or_id: str) -> str:
    value = folder_url_or_id.strip()
    if re.fullmatch(r"[a-zA-Z0-9_-]{10,}", value):
        return value

    match = re.search(r"/folders/([a-zA-Z0-9_-]+)", value)
    if match:
        return match.group(1)

    match = re.search(r"[?&]id=([a-zA-Z0-9_-]+)", value)
    if match:
        return match.group(1)

    raise ValueError("Invalid Google Drive folder URL or ID")


async def list_folder_files(access_token: str, root_folder_id: str) -> list[DriveFile]:
    headers = {"Authorization": f"Bearer {access_token}"}
    collected: list[DriveFile] = []
    queue: list[tuple[str, str]] = [(root_folder_id, "")]

    async with httpx.AsyncClient(timeout=60.0) as client:
        while queue:
            folder_id, prefix = queue.pop(0)
            page_token: str | None = None

            while True:
                params = {
                    "q": f"'{folder_id}' in parents and trashed = false",
                    "fields": "nextPageToken, files(id, name, mimeType)",
                    "pageSize": 200,
                }
                if page_token:
                    params["pageToken"] = page_token

                response = await client.get(f"{DRIVE_API}/files", headers=headers, params=params)
                response.raise_for_status()
                data = response.json()

                for item in data.get("files", []):
                    name = item["name"]
                    mime = item["mimeType"]
                    file_id = item["id"]
                    relative_path = f"{prefix}{name}" if prefix else name

                    if mime == FOLDER_MIME:
                        queue.append((file_id, f"{relative_path}/"))
                        continue

                    if mime == GOOGLE_DOC_MIME or is_supported_filename(name):
                        collected.append(
                            DriveFile(
                                file_id=file_id,
                                name=name,
                                mime_type=mime,
                                relative_path=relative_path,
                            )
                        )

                page_token = data.get("nextPageToken")
                if not page_token:
                    break

    return collected


async def fetch_google_doc_text(access_token: str, document_id: str) -> str:
    headers = {"Authorization": f"Bearer {access_token}"}

    async with httpx.AsyncClient(timeout=120.0) as client:
        response = await client.get(
            f"{DOCS_API}/{document_id}",
            headers=headers,
            params={"includeTabsContent": "true"},
        )
        response.raise_for_status()
        document = response.json()

    text = extract_text_from_document(document)
    if not text:
        raise ValueError("Google Doc contains no extractable text")
    return text


async def download_drive_file(access_token: str, drive_file: DriveFile) -> tuple[str, bytes]:
    headers = {"Authorization": f"Bearer {access_token}"}

    async with httpx.AsyncClient(timeout=120.0) as client:
        if drive_file.mime_type == GOOGLE_DOC_MIME:
            text = await fetch_google_doc_text(access_token, drive_file.file_id)
            filename = (
                drive_file.name if drive_file.name.endswith(".txt") else f"{drive_file.name}.txt"
            )
            return filename, text.encode("utf-8")

        if drive_file.mime_type in SUPPORTED_EXPORTS:
            response = await client.get(
                f"{DRIVE_API}/files/{drive_file.file_id}",
                headers=headers,
                params={"alt": "media"},
            )
            response.raise_for_status()
            return drive_file.name, response.content

        if is_supported_filename(drive_file.name):
            response = await client.get(
                f"{DRIVE_API}/files/{drive_file.file_id}",
                headers=headers,
                params={"alt": "media"},
            )
            response.raise_for_status()
            return drive_file.name, response.content

    raise ValueError(f"Unsupported Drive file type: {drive_file.mime_type}")
