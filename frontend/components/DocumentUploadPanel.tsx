"use client";

import { FormEvent, useMemo, useState } from "react";
import { useGoogleLogin } from "@react-oauth/google";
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
  const [driveFolderUrl, setDriveFolderUrl] = useState("");
  const [driveAccessToken, setDriveAccessToken] = useState<string | null>(null);

  const googleClientId = process.env.NEXT_PUBLIC_GOOGLE_CLIENT_ID;

  const supportedFolderFiles = useMemo(
    () => folderFiles.filter((file) => isSupportedFile(file.name)),
    [folderFiles]
  );

  const login = useGoogleLogin({
    scope:
      "https://www.googleapis.com/auth/drive.readonly https://www.googleapis.com/auth/documents.readonly",
    onSuccess: (response) => setDriveAccessToken(response.access_token),
    onError: () => setError("Google sign-in failed"),
  });

  const handleFolderSelect = (fileList: FileList | null) => {
    if (!fileList) {
      setFolderFiles([]);
      return;
    }
    setFolderFiles(Array.from(fileList));
    setUploadResult(null);
  };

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

  const importGoogleDrive = async (e: FormEvent) => {
    e.preventDefault();
    if (!adminKey || !jobId || !driveFolderUrl.trim()) return;

    if (!driveAccessToken) {
      setError("Connect Google Drive before importing a folder");
      return;
    }

    setLoading(true);
    setError("");
    setUploadResult(null);

    try {
      const result = await api.ingestGoogleDriveFolder(adminKey, jobId, {
        folder_url: driveFolderUrl.trim(),
        access_token: driveAccessToken,
        doc_type: docType,
        infer_doc_type: inferDocType,
      });
      setUploadResult(result);
      setDriveFolderUrl("");
      onComplete();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Google Drive import failed");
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
            Supports PDF, TXT, MD, and Google Docs (all tabs via Google Docs API).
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
          Infer type from folder names (e.g. &quot;interview_questions&quot;, &quot;job_descriptions&quot;)
        </label>
      </div>

      <div className="mt-8 grid gap-8 lg:grid-cols-2">
        <form onSubmit={uploadFolder} className="space-y-4 rounded-lg border border-slate-200 p-4">
          <h3 className="font-medium text-slate-900">Local folder upload</h3>
          <p className="text-sm text-slate-600">
            Select a folder to upload all supported files inside it, including subfolders.
          </p>
          <input
            type="file"
            multiple
            // @ts-expect-error webkitdirectory is supported in Chromium browsers
            webkitdirectory=""
            directory=""
            onChange={(e) => handleFolderSelect(e.target.files)}
            className="w-full text-sm"
          />
          {folderFiles.length > 0 && (
            <p className="text-sm text-slate-600">
              {supportedFolderFiles.length} supported file
              {supportedFolderFiles.length === 1 ? "" : "s"} selected
              {supportedFolderFiles.length < folderFiles.length &&
                ` (${folderFiles.length - supportedFolderFiles.length} skipped)`}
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

        <form
          onSubmit={importGoogleDrive}
          className="space-y-4 rounded-lg border border-slate-200 p-4"
        >
          <h3 className="font-medium text-slate-900">Google Drive folder</h3>
          <p className="text-sm text-slate-600">
            Connect Google Drive, paste a shared folder link, and import all supported files
            recursively.
          </p>

          {googleClientId ? (
            <button
              type="button"
              onClick={() => login()}
              disabled={loading}
              className="rounded-lg border border-slate-300 px-4 py-2 text-sm hover:bg-slate-50 disabled:opacity-50"
            >
              {driveAccessToken ? "Reconnect Google Drive" : "Connect Google Drive"}
            </button>
          ) : (
            <p className="rounded-lg bg-amber-50 p-3 text-sm text-amber-800">
              Set <code>NEXT_PUBLIC_GOOGLE_CLIENT_ID</code> in your frontend env to enable
              Google Drive imports.
            </p>
          )}

          {driveAccessToken && (
            <p className="text-sm text-green-700">Google Drive connected</p>
          )}

          <label className="block text-sm">
            <span className="text-slate-700">Folder URL or ID</span>
            <input
              value={driveFolderUrl}
              onChange={(e) => setDriveFolderUrl(e.target.value)}
              placeholder="https://drive.google.com/drive/folders/..."
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2"
            />
          </label>

          <button
            type="submit"
            disabled={loading || !driveFolderUrl.trim() || !driveAccessToken}
            className="rounded-lg bg-indigo-600 px-5 py-2.5 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
          >
            Import Drive Folder
          </button>
        </form>
      </div>

      {uploadResult && (
        <div className="mt-6 rounded-lg border border-slate-200 bg-slate-50 p-4 text-sm">
          <p className="font-medium text-slate-900">
            Imported {uploadResult.succeeded} file{uploadResult.succeeded === 1 ? "" : "s"}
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
    </section>
  );
}
