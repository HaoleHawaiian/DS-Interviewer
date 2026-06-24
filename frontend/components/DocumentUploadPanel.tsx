"use client";

import { FormEvent, useMemo, useState } from "react";
import { api, BatchUploadResponse, DocType } from "@/lib/api";

const SUPPORTED_EXTENSIONS = [".pdf", ".txt", ".md"];

function isSupportedFile(name: string): boolean {
  const lower = name.toLowerCase();
  return SUPPORTED_EXTENSIONS.some((ext) => lower.endsWith(ext));
}

interface DocumentUploadPanelProps {
  adminKey: string;
  jobId: string;
  jobTitle: string;
  onComplete: () => void;
  loading: boolean;
  setLoading: (value: boolean) => void;
  setError: (value: string) => void;
}

export function DocumentUploadPanel({
  adminKey,
  jobId,
  jobTitle,
  onComplete,
  loading,
  setLoading,
  setError,
}: DocumentUploadPanelProps) {
  const [docType, setDocType] = useState<DocType>("job_description");
  const [inferDocType, setInferDocType] = useState(true);
  const [folderFiles, setFolderFiles] = useState<File[]>([]);
  const [uploadResult, setUploadResult] = useState<BatchUploadResponse | null>(null);

  const supportedFolderFiles = useMemo(
    () => folderFiles.filter((file) => isSupportedFile(file.name)),
    [folderFiles]
  );

  const uploadFolder = async (e: FormEvent) => {
    e.preventDefault();
    if (!adminKey || !jobId || supportedFolderFiles.length === 0) return;

    setLoading(true);
    setError("");
    setUploadResult(null);

    try {
      const result = await api.uploadDocumentsBatch(
        adminKey,
        jobId,
        docType,
        supportedFolderFiles,
        inferDocType
      );
      setUploadResult(result);
      setFolderFiles([]);
      onComplete();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Folder upload failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
      <h2 className="text-lg font-semibold text-slate-900">
        Upload Documents — {jobTitle}
      </h2>
      <p className="mt-1 text-sm text-slate-600">
        Optional job-specific uploads. General job descriptions should be synced from GitHub.
      </p>

      <div className="mt-4 grid gap-4 md:grid-cols-2">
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
          Infer type from folder names
        </label>
      </div>

      <form onSubmit={uploadFolder} className="mt-6 space-y-4">
        <input
          type="file"
          multiple
          // @ts-expect-error webkitdirectory is supported in Chromium browsers
          webkitdirectory=""
          directory=""
          onChange={(e) => setFolderFiles(Array.from(e.target.files || []))}
          className="w-full text-sm"
        />
        {folderFiles.length > 0 && (
          <p className="text-sm text-slate-600">
            {supportedFolderFiles.length} supported file
            {supportedFolderFiles.length === 1 ? "" : "s"} selected
          </p>
        )}
        <button
          type="submit"
          disabled={loading || supportedFolderFiles.length === 0}
          className="rounded-lg bg-indigo-600 px-5 py-2.5 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
        >
          Upload Folder & Index
        </button>
      </form>

      {uploadResult && (
        <div className="mt-6 rounded-lg border border-slate-200 bg-slate-50 p-4 text-sm">
          <p className="font-medium text-slate-900">
            Imported {uploadResult.succeeded} file{uploadResult.succeeded === 1 ? "" : "s"}
          </p>
        </div>
      )}
    </section>
  );
}
