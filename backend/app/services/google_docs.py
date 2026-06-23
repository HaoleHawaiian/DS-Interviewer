"""Extract plain text from Google Docs API responses, including all tabs."""

DOCS_API = "https://docs.googleapis.com/v1/documents"


def _read_paragraph_element(element: dict) -> str:
    text_run = element.get("textRun")
    if not text_run or not text_run.get("content"):
        return ""
    return text_run["content"]


def _read_structural_elements(elements: list[dict]) -> str:
    parts: list[str] = []
    for element in elements:
        if "paragraph" in element:
            for para_element in element["paragraph"].get("elements", []):
                parts.append(_read_paragraph_element(para_element))
        elif "table" in element:
            for row in element["table"].get("tableRows", []):
                for cell in row.get("tableCells", []):
                    parts.append(_read_structural_elements(cell.get("content", [])))
        elif "tableOfContents" in element:
            parts.append(
                _read_structural_elements(element["tableOfContents"].get("content", []))
            )
    return "".join(parts)


def _collect_tabs(tab_list: list[dict]) -> list[dict]:
    collected: list[dict] = []

    def walk(tabs: list[dict]) -> None:
        for tab in tabs:
            collected.append(tab)
            child_tabs = tab.get("childTabs") or []
            if child_tabs:
                walk(child_tabs)

    walk(tab_list)
    return collected


def extract_text_from_document(document: dict) -> str:
    """Extract text from a documents.get response (all tabs when present)."""
    parts: list[str] = []
    tabs = _collect_tabs(document.get("tabs") or [])

    if tabs:
        for tab in tabs:
            title = tab.get("tabProperties", {}).get("title") or "Untitled"
            document_tab = tab.get("documentTab") or {}
            body = document_tab.get("body") or {}
            content = body.get("content") or []
            tab_text = _read_structural_elements(content).strip()
            if tab_text:
                parts.append(f"## {title}\n\n{tab_text}")
    else:
        body = document.get("body") or {}
        content = body.get("content") or []
        legacy_text = _read_structural_elements(content).strip()
        if legacy_text:
            parts.append(legacy_text)

    return "\n\n".join(parts).strip()
