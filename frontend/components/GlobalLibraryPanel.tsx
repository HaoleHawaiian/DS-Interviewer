"use client";

import { useEffect, useState } from "react";
import {
  api,
  BatchUploadResponse,
  DocType,
  Document,
  GitHubLibraryStatus,
  Level,
  Role,
  RoleOption,
} from "@/lib/api";

interface GlobalLibraryPanelProps {
  adminKey: string;
}

export function GlobalLibraryPanel({ adminKey }: GlobalLibraryPanelProps) {
  const [roles, setRoles] = useState<RoleOption[]>([]);
  const [roleLevel, setRoleLevel] = useState("data_scientist:senior");
  const [docType, setDocType] = useState<DocType>("job_description");
  const [inferDocType, setInferDocType] = useState(true);
  const [clearExisting, setClearExisting] = useState(true);
  const [githubStatus, setGithubStatus] = useState<GitHubLibraryStatus | null>(null);
  const [documents, setDocuments] = useState<Document[]>([]);
  const [uploadResult, setUploadResult] = useState<BatchUploadResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const [role, level] = roleLevel.split(":") as [Role, Level];

  useEffect(() => {
    api.getRoles().then(setRoles).catch(console.error);
  }, []);

  const loadDocuments = async () => {
    if (!adminKey) return;
    try {
      const docs = await api.listLibraryDocuments(adminKey);
      setDocuments(docs);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load library documents");
    }
  };

  const loadGithubStatus = async () => {
    if (!adminKey) return;
    try {
      const status = await api.getGitHubLibraryStatus(adminKey);
      setGithubStatus(status);
    } catch {
      setGithubStatus(null);
    }
  };

  useEffect(() => {
    if (adminKey) {
      loadDocuments();
      loadGithubStatus();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [adminKey]);

  const syncFromGitHub = async () => {
    if (!adminKey) return;

    setLoading(true);
    setError("");
    setUploadResult(null);

    try {
      const result = await api.syncLibraryFromGitHub(adminKey, {
        default_role: role,
        default_level: level,
        doc_type: docType,
        infer_doc_type: inferDocType,
        clear_existing: clearExisting,
      });
      setUploadResult(result);
      await loadDocuments();
    } catch (err) {
      setError(err instanceof Error ? err.message : "GitHub sync failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
      <h2 className="text-lg font-semibold text-slate-900">General Job Description Library</h2>
      <p className="mt-1 text-sm text-slate-600">
        Job descriptions live in <code className="text-xs">job-descriptions/</code> in this
        repository. Sync them into the RAG knowledge base for all interview sessions.
      </p>

      {error && (
        <p className="mt-4 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </p>
      )}

      {githubStatus && (
        <div className="mt-4 rounded-lg border border-slate-200 bg-slate-50 p-4 text-sm text-slate-700">
          <p>
            <span className="font-medium">Source:</span>{" "}
            {githubStatus.source === "github"
              ? "GitHub API"
              : githubStatus.source === "local"
                ? "Local repository folder"
                : "Not configured"}
          </p>
          {githubStatus.source === "github" ? (
            <>
              <p>
                <span className="font-medium">Repo:</span> {githubStatus.repo}
              </p>
              <p>
                <span className="font-medium">Branch:</span> {githubStatus.branch}
              </p>
              <p>
                <span className="font-medium">Path:</span> {githubStatus.library_path}/
              </p>
            </>
          ) : (
            <p>
              <span className="font-medium">Folder:</span> {githubStatus.local_path}
            </p>
          )}
        </div>
      )}

      <div className="mt-6 grid gap-4 md:grid-cols-2">
        <label className="block text-sm">
          <span className="text-slate-700">Default role & level</span>
          <select
            value={roleLevel}
            onChange={(e) => setRoleLevel(e.target.value)}
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2"
          >
            {roles.map((r) => (
              <option key={r.value} value={r.value}>
                {r.label}
              </option>
            ))}
          </select>
        </label>
        <label className="block text-sm">
          <span className="text-slate-700">Default document type</span>
          <select
            value={docType}
            onChange={(e) => setDocType(e.target.value as DocType)}
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2"
          >
            <option value="job_description">Job Description</option>
            <option value="interview_questions">Interview Questions</option>
          </select>
        </label>
        <label className="flex items-end gap-2 text-sm text-slate-700">
          <input
            type="checkbox"
            checked={inferDocType}
            onChange={(e) => setInferDocType(e.target.checked)}
          />
          Infer role, level, and doc type from folder names
        </label>
        <label className="flex items-end gap-2 text-sm text-slate-700">
          <input
            type="checkbox"
            checked={clearExisting}
            onChange={(e) => setClearExisting(e.target.checked)}
          />
          Replace existing library documents on sync
        </label>
      </div>

      <button
        type="button"
        onClick={syncFromGitHub}
        disabled={loading || !adminKey || !githubStatus?.configured}
        className="mt-6 rounded-lg bg-indigo-600 px-5 py-2.5 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
      >
        {loading ? "Syncing library..." : "Sync Library"}
      </button>

      {!githubStatus?.configured && (
        <p className="mt-3 text-sm text-amber-700">
          Add files under <code>job-descriptions/</code> in this repo, or set{" "}
          <code>GITHUB_REPO</code> in your backend <code>.env</code>, then restart the backend.
        </p>
      )}

      {uploadResult && (
        <div className="mt-4 rounded-lg border border-slate-200 bg-slate-50 p-4 text-sm">
          <p className="font-medium text-slate-900">
            Indexed {uploadResult.succeeded} file{uploadResult.succeeded === 1 ? "" : "s"}
            {uploadResult.failed > 0 && ` · ${uploadResult.failed} failed`}
          </p>
          {uploadResult.errors.length > 0 && (
            <ul className="mt-2 space-y-1 text-red-700">
              {uploadResult.errors.map((item) => (
                <li key={`${item.filename}-${item.error}`}>
                  {item.filename}: {item.error}
                </li>
              ))}
            </ul>
          )}
        </div>
      )}

      {documents.length > 0 && (
        <ul className="mt-6 divide-y divide-slate-200 rounded-lg border border-slate-200">
          {documents.map((doc) => (
            <li key={doc.id} className="flex items-center justify-between px-4 py-3 text-sm">
              <div>
                <p className="font-medium text-slate-900">{doc.filename}</p>
                <p className="text-slate-500">
                  {doc.doc_type.replace("_", " ")} · {doc.chunk_count} chunks
                </p>
              </div>
              <button
                type="button"
                onClick={async () => {
                  await api.deleteDocument(adminKey, doc.id);
                  loadDocuments();
                }}
                className="text-red-600 hover:underline"
              >
                Delete
              </button>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
