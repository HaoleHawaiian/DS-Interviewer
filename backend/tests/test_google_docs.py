from app.services.google_docs import extract_text_from_document


def _paragraph(text: str) -> dict:
    return {"paragraph": {"elements": [{"textRun": {"content": text}}]}}


def test_extract_text_from_legacy_document():
    document = {
        "body": {
            "content": [
                _paragraph("Hello from the first tab.\n"),
                _paragraph("Second paragraph."),
            ]
        }
    }
    assert extract_text_from_document(document) == "Hello from the first tab.\nSecond paragraph."


def test_extract_text_from_multi_tab_document():
    document = {
        "tabs": [
            {
                "tabProperties": {"title": "Job Description", "tabId": "t1"},
                "documentTab": {
                    "body": {"content": [_paragraph("Build data pipelines.\n")]}
                },
                "childTabs": [],
            },
            {
                "tabProperties": {"title": "Interview Questions", "tabId": "t2"},
                "documentTab": {
                    "body": {"content": [_paragraph("Tell me about a project.\n")]}
                },
                "childTabs": [],
            },
        ]
    }
    text = extract_text_from_document(document)
    assert "## Job Description" in text
    assert "Build data pipelines." in text
    assert "## Interview Questions" in text
    assert "Tell me about a project." in text


def test_extract_text_from_nested_child_tabs():
    document = {
        "tabs": [
            {
                "tabProperties": {"title": "Parent", "tabId": "p1"},
                "documentTab": {"body": {"content": [_paragraph("Parent content.\n")]}},
                "childTabs": [
                    {
                        "tabProperties": {"title": "Child", "tabId": "c1"},
                        "documentTab": {
                            "body": {"content": [_paragraph("Child content.\n")]}
                        },
                        "childTabs": [],
                    }
                ],
            }
        ]
    }
    text = extract_text_from_document(document)
    assert "## Parent" in text
    assert "Parent content." in text
    assert "## Child" in text
    assert "Child content." in text
