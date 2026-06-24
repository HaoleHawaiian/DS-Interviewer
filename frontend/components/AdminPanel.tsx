"use client";

import { FormEvent, useEffect, useState } from "react";
import { DocumentUploadPanel } from "@/components/DocumentUploadPanel";
import { GlobalLibraryPanel } from "@/components/GlobalLibraryPanel";
import {
  api,
  Document,
  Industry,
  IndustryOption,
  Job,
  Level,
  Role,
  RoleOption,
} from "@/lib/api";

const ADMIN_KEY_STORAGE = "ds-interviewer-admin-key";

export function AdminPanel() {
  const [adminKey, setAdminKey] = useState("");
  const [roles, setRoles] = useState<RoleOption[]>([]);
  const [industries, setIndustries] = useState<IndustryOption[]>([]);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [selectedJobId, setSelectedJobId] = useState<string>("");
  const [documents, setDocuments] = useState<Document[]>([]);
  const [roleLevel, setRoleLevel] = useState("data_scientist:senior");
  const [industry, setIndustry] = useState<Industry>("technology");
  const [companyName, setCompanyName] = useState("");
  const [externalUrl, setExternalUrl] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [copiedSlug, setCopiedSlug] = useState("");

  useEffect(() => {
    const saved = localStorage.getItem(ADMIN_KEY_STORAGE);
    if (saved) setAdminKey(saved);
    api.getRoles().then(setRoles).catch(console.error);
    api.getIndustries().then(setIndustries).catch(console.error);
  }, []);

  const saveKey = () => {
    localStorage.setItem(ADMIN_KEY_STORAGE, adminKey);
  };

  const loadJobs = async () => {
    if (!adminKey) return;
    saveKey();
    setLoading(true);
    setError("");
    try {
      const data = await api.listJobs(adminKey);
      setJobs(data);
      if (data.length && !selectedJobId) {
        setSelectedJobId(data[0].id);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load jobs");
    } finally {
      setLoading(false);
    }
  };

  const loadDocuments = async (jobId: string) => {
    if (!adminKey || !jobId) return;
    try {
      const docs = await api.listDocuments(adminKey, jobId);
      setDocuments(docs);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load documents");
    }
  };

  useEffect(() => {
    if (selectedJobId) loadDocuments(selectedJobId);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedJobId, adminKey]);

  const createJob = async (e: FormEvent) => {
    e.preventDefault();
    if (!adminKey) return;
    saveKey();
    setLoading(true);
    setError("");
    const [role, level] = roleLevel.split(":") as [Role, Level];
    try {
      const job = await api.createJob(adminKey, {
        role,
        level,
        industry,
        company_name: companyName || undefined,
        external_job_url: externalUrl || undefined,
      });
      await loadJobs();
      setSelectedJobId(job.id);
      setCopiedSlug("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create job");
    } finally {
      setLoading(false);
    }
  };

  const copyLink = async (shareUrl: string, slug: string) => {
    await navigator.clipboard.writeText(shareUrl);
    setCopiedSlug(slug);
    setTimeout(() => setCopiedSlug(""), 2000);
  };

  const selectedJob = jobs.find((j) => j.id === selectedJobId);

  return (
    <div className="space-y-8">
      <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <h2 className="text-lg font-semibold text-slate-900">Admin API Key</h2>
        <p className="mt-1 text-sm text-slate-600">
          Enter the key from your backend <code className="text-xs">ADMIN_API_KEY</code>.
        </p>
        <div className="mt-4 flex gap-2">
          <input
            type="password"
            value={adminKey}
            onChange={(e) => setAdminKey(e.target.value)}
            className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm"
            placeholder="Admin API key"
          />
          <button
            type="button"
            onClick={loadJobs}
            className="rounded-lg bg-slate-800 px-4 py-2 text-sm font-medium text-white hover:bg-slate-900"
          >
            Connect
          </button>
        </div>
      </section>

      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          {error}
        </div>
      )}

      {adminKey && <GlobalLibraryPanel adminKey={adminKey} />}

      <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <h2 className="text-lg font-semibold text-slate-900">Create Job (optional)</h2>
        <p className="mt-1 text-sm text-slate-600">
          Users normally start interviews from the home page with a job URL. Use this for
          manual testing only.
        </p>
        <form onSubmit={createJob} className="mt-4 grid gap-4 md:grid-cols-2">
          <label className="block text-sm">
            <span className="text-slate-700">Role & Level</span>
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
            <span className="text-slate-700">Industry</span>
            <select
              value={industry}
              onChange={(e) => setIndustry(e.target.value as Industry)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2"
            >
              {industries.map((i) => (
                <option key={i.value} value={i.value}>
                  {i.label}
                </option>
              ))}
            </select>
          </label>
          <label className="block text-sm">
            <span className="text-slate-700">Company (optional)</span>
            <input
              value={companyName}
              onChange={(e) => setCompanyName(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2"
            />
          </label>
          <label className="block text-sm">
            <span className="text-slate-700">External job URL (optional)</span>
            <input
              value={externalUrl}
              onChange={(e) => setExternalUrl(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2"
              placeholder="https://..."
            />
          </label>
          <div className="md:col-span-2">
            <button
              type="submit"
              disabled={loading || !adminKey}
              className="rounded-lg bg-indigo-600 px-5 py-2.5 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
            >
              Create Job & Share Link
            </button>
          </div>
        </form>
      </section>

      {jobs.length > 0 && (
        <>
          <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
            <h2 className="text-lg font-semibold text-slate-900">Your Jobs</h2>
            <div className="mt-4 space-y-3">
              {jobs.map((job) => (
                <div
                  key={job.id}
                  className={`flex flex-wrap items-center justify-between gap-3 rounded-lg border p-4 ${
                    selectedJobId === job.id
                      ? "border-indigo-300 bg-indigo-50"
                      : "border-slate-200"
                  }`}
                >
                  <button
                    type="button"
                    onClick={() => setSelectedJobId(job.id)}
                    className="text-left"
                  >
                    <p className="font-medium text-slate-900">{job.title}</p>
                    <p className="text-sm text-slate-600">
                      {job.company_name || "No company"} · {job.slug}
                    </p>
                  </button>
                  <div className="flex gap-2">
                    <a
                      href={`/interview/${job.slug}`}
                      className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm hover:bg-slate-50"
                    >
                      Open
                    </a>
                    <button
                      type="button"
                      onClick={() => copyLink(job.share_url, job.slug)}
                      className="rounded-lg bg-indigo-600 px-3 py-1.5 text-sm text-white hover:bg-indigo-700"
                    >
                      {copiedSlug === job.slug ? "Copied!" : "Copy Link"}
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </section>

          {selectedJob && (
            <DocumentUploadPanel
              adminKey={adminKey}
              jobId={selectedJobId}
              jobTitle={selectedJob.title}
              loading={loading}
              setLoading={setLoading}
              setError={setError}
              onComplete={() => loadDocuments(selectedJobId)}
            />
          )}

          {documents.length > 0 && (
            <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
              <h2 className="text-lg font-semibold text-slate-900">Indexed Documents</h2>
              <ul className="mt-4 divide-y divide-slate-200 rounded-lg border border-slate-200">
                {documents.map((doc) => (
                  <li
                    key={doc.id}
                    className="flex items-center justify-between px-4 py-3 text-sm"
                  >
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
                        loadDocuments(selectedJobId);
                      }}
                      className="text-red-600 hover:underline"
                    >
                      Delete
                    </button>
                  </li>
                ))}
              </ul>
            </section>
          )}
        </>
      )}
    </div>
  );
}
