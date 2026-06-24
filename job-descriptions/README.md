# Job Description Library

Store general job descriptions here for RAG retrieval during mock interviews. The admin panel syncs this folder from GitHub into the vector database.

## Folder structure

Organize files by role and level so the sync can infer metadata from paths:

```
job-descriptions/
  senior-data-scientist/
    job_descriptions/
      example-company.md
    interview_questions/
      common-questions.md
  mid-data-engineer/
    job_descriptions/
      sample-posting.txt
```

Supported file types: **PDF**, **TXT**, **MD**.

## Path-based inference

When **Infer role, level, and doc type from folder names** is enabled on `/admin`, the sync uses folder and file names:

| Signal in path | Inferred value |
|----------------|----------------|
| `data_scientist`, `data-scientist`, `ds` | Data Scientist |
| `data_engineer`, `data-engineer`, `de` | Data Engineer |
| `senior`, `sr` | Senior |
| `mid`, `intermediate` | Mid |
| `staff`, `principal` | Staff |
| `job_descriptions`, `job-description` | Job Description |
| `interview_questions`, `interview-questions` | Interview Questions |

If a path does not match, the defaults chosen in the admin UI are used.

## Configuration

Set these in the backend `.env`:

```
GITHUB_REPO=owner/repo
GITHUB_TOKEN=          # optional for public repos; required for private
GITHUB_BRANCH=main
GITHUB_LIBRARY_PATH=job-descriptions
```

Then open `/admin`, enter your admin key, and click **Sync from GitHub**.
