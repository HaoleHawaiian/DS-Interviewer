const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export type Role =
  | "business_analyst"
  | "data_analyst"
  | "data_scientist"
  | "data_engineer"
  | "ai_engineer"
  | "ml_engineer";

export type Level = "mid" | "senior" | "staff";

export type Industry =
  | "technology"
  | "financial_services"
  | "healthcare"
  | "retail_ecommerce"
  | "consulting"
  | "manufacturing"
  | "government"
  | "education"
  | "media"
  | "energy"
  | "telecommunications"
  | "other";

export type Persona = "recruiter" | "hiring_manager" | "stakeholder";

export type DocType = "job_description" | "interview_questions";

export interface RoleOption {
  role: Role;
  level: Level;
  value: string;
  label: string;
}

export interface IndustryOption {
  value: Industry;
  label: string;
}

export interface Job {
  id: string;
  slug: string;
  role: Role;
  level: Level;
  industry: Industry;
  company_name: string | null;
  external_job_url: string | null;
  title: string;
  share_url: string;
  created_at: string;
  inferred_title?: string | null;
}

export interface Document {
  id: string;
  job_id: string | null;
  doc_type: DocType;
  filename: string;
  uploaded_at: string;
  chunk_count: number;
}

export interface UploadError {
  filename: string;
  error: string;
}

export interface GitHubLibraryStatus {
  configured: boolean;
  source: "github" | "local" | "none";
  repo: string;
  branch: string;
  library_path: string;
  local_path: string;
}

export interface BatchUploadResponse {
  documents: Document[];
  succeeded: number;
  failed: number;
  errors: UploadError[];
}

export interface SourceCitation {
  filename: string;
  chunk_index: number;
  doc_type: string;
  score: number;
  preview: string;
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(`${API_URL}${path}`, options);
  if (!response.ok) {
    let detail = await response.text();
    try {
      const parsed = JSON.parse(detail) as { detail?: string };
      if (parsed.detail) detail = parsed.detail;
    } catch {
      // keep raw text
    }
    throw new Error(detail || response.statusText);
  }
  if (response.status === 204) {
    return undefined as T;
  }
  return response.json();
}

export const api = {
  getRoles: () => request<RoleOption[]>("/api/meta/roles"),
  getIndustries: () => request<IndustryOption[]>("/api/meta/industries"),
  getJob: (slug: string) => request<Job>(`/api/jobs/${slug}`),
  startInterviewFromUrl: (jobUrl: string) =>
    request<Job>("/api/interview/from-url", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ job_url: jobUrl }),
    }),
  listJobs: (adminKey: string) =>
    request<Job[]>("/api/admin/jobs", {
      headers: { "X-Admin-Key": adminKey },
    }),
  createJob: (
    adminKey: string,
    body: {
      role: Role;
      level: Level;
      industry: Industry;
      company_name?: string;
      external_job_url?: string;
    }
  ) =>
    request<Job>("/api/admin/jobs", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-Admin-Key": adminKey,
      },
      body: JSON.stringify(body),
    }),
  listDocuments: (adminKey: string, jobId: string) =>
    request<Document[]>(`/api/admin/jobs/${jobId}/documents`, {
      headers: { "X-Admin-Key": adminKey },
    }),
  uploadDocument: (
    adminKey: string,
    jobId: string,
    docType: DocType,
    file: File
  ) => {
    const form = new FormData();
    form.append("doc_type", docType);
    form.append("file", file);
    return request<Document>(`/api/admin/jobs/${jobId}/documents`, {
      method: "POST",
      headers: { "X-Admin-Key": adminKey },
      body: form,
    });
  },
  uploadDocumentsBatch: (
    adminKey: string,
    jobId: string,
    docType: DocType,
    files: File[],
    inferDocType: boolean
  ) => {
    const form = new FormData();
    form.append("doc_type", docType);
    form.append("infer_doc_type", String(inferDocType));
    form.append(
      "relative_paths",
      JSON.stringify(files.map((file) => file.webkitRelativePath || file.name))
    );
    for (const file of files) {
      form.append("files", file);
    }
    return request<BatchUploadResponse>(`/api/admin/jobs/${jobId}/documents/batch`, {
      method: "POST",
      headers: { "X-Admin-Key": adminKey },
      body: form,
    });
  },
  uploadLibraryBatch: (
    adminKey: string,
    role: Role,
    level: Level,
    docType: DocType,
    files: File[],
    inferDocType: boolean
  ) => {
    const form = new FormData();
    form.append("role", role);
    form.append("level", level);
    form.append("doc_type", docType);
    form.append("infer_doc_type", String(inferDocType));
    form.append(
      "relative_paths",
      JSON.stringify(files.map((file) => file.webkitRelativePath || file.name))
    );
    for (const file of files) {
      form.append("files", file);
    }
    return request<BatchUploadResponse>("/api/admin/library/documents/batch", {
      method: "POST",
      headers: { "X-Admin-Key": adminKey },
      body: form,
    });
  },
  listLibraryDocuments: (adminKey: string) =>
    request<Document[]>("/api/admin/library/documents", {
      headers: { "X-Admin-Key": adminKey },
    }),
  getGitHubLibraryStatus: (adminKey: string) =>
    request<GitHubLibraryStatus>("/api/admin/library/github-status", {
      headers: { "X-Admin-Key": adminKey },
    }),
  syncLibraryFromGitHub: (
    adminKey: string,
    body: {
      default_role: Role;
      default_level: Level;
      doc_type: DocType;
      infer_doc_type: boolean;
      clear_existing: boolean;
    }
  ) =>
    request<BatchUploadResponse>("/api/admin/library/documents/github-sync", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-Admin-Key": adminKey,
      },
      body: JSON.stringify(body),
    }),
  deleteDocument: (adminKey: string, documentId: string) =>
    request<void>(`/api/admin/documents/${documentId}`, {
      method: "DELETE",
      headers: { "X-Admin-Key": adminKey },
    }),
  chatStream: async function* (
    slug: string,
    payload: { persona: Persona; message: string; session_id?: string }
  ): AsyncGenerator<
    | { type: "session"; session_id: string }
    | { type: "sources"; sources: SourceCitation[] }
    | { type: "token"; content: string }
    | { type: "done" }
  > {
    const response = await fetch(`${API_URL}/api/interview/${slug}/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!response.ok) {
      throw new Error(await response.text());
    }
    const reader = response.body?.getReader();
    if (!reader) throw new Error("No response body");
    const decoder = new TextDecoder();
    let buffer = "";
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split("\n");
      buffer = lines.pop() || "";
      for (const line of lines) {
        if (!line.trim()) continue;
        yield JSON.parse(line);
      }
    }
  },
};

export const INDUSTRY_LABELS: Record<Industry, string> = {
  technology: "Technology",
  financial_services: "Financial Services",
  healthcare: "Healthcare",
  retail_ecommerce: "Retail/E-commerce",
  consulting: "Consulting",
  manufacturing: "Manufacturing",
  government: "Government",
  education: "Education",
  media: "Media",
  energy: "Energy",
  telecommunications: "Telecommunications",
  other: "Other",
};

export const PERSONA_LABELS: Record<Persona, string> = {
  recruiter: "Company Recruiter",
  hiring_manager: "Hiring Manager",
  stakeholder: "Stakeholder (VP)",
};
