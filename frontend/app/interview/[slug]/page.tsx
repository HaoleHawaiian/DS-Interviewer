import { ChatPanel } from "@/components/ChatPanel";
import { api, INDUSTRY_LABELS } from "@/lib/api";

export const dynamic = "force-dynamic";

export default async function InterviewPage({
  params,
}: {
  params: { slug: string };
}) {
  let job;
  try {
    job = await api.getJob(params.slug);
  } catch {
    return (
      <div className="rounded-xl border border-red-200 bg-red-50 p-8 text-center">
        <h1 className="text-xl font-semibold text-red-800">Interview not found</h1>
        <p className="mt-2 text-red-700">
          Start a new interview from the home page with your job posting URL.
        </p>
      </div>
    );
  }

  const displayTitle = job.inferred_title || job.title;

  return (
    <div className="space-y-6">
      <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <p className="text-sm font-medium text-indigo-600">Mock Interview</p>
        <h1 className="mt-1 text-3xl font-bold text-slate-900">{displayTitle}</h1>
        <div className="mt-3 flex flex-wrap gap-3 text-sm text-slate-600">
          <span className="rounded-full bg-slate-100 px-3 py-1">{job.title}</span>
          <span className="rounded-full bg-slate-100 px-3 py-1">
            {INDUSTRY_LABELS[job.industry]}
          </span>
          {job.company_name && (
            <span className="rounded-full bg-slate-100 px-3 py-1">
              {job.company_name}
            </span>
          )}
          {job.external_job_url && (
            <a
              href={job.external_job_url}
              target="_blank"
              rel="noreferrer"
              className="rounded-full bg-indigo-50 px-3 py-1 text-indigo-700 hover:underline"
            >
              View job posting
            </a>
          )}
        </div>
        <p className="mt-4 text-sm text-slate-600">
          Questions are tailored using general {job.title} job descriptions from the
          knowledge base plus your specific posting.
        </p>
      </section>

      <section className="rounded-xl border border-slate-200 bg-slate-50 p-6">
        <ChatPanel slug={params.slug} />
      </section>
    </div>
  );
}
