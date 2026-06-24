import Link from "next/link";
import { JobUrlForm } from "@/components/JobUrlForm";

export default function Home() {
  return (
    <div className="space-y-10">
      <section className="rounded-2xl border border-slate-200 bg-white p-10 shadow-sm">
        <p className="text-sm font-medium uppercase tracking-wide text-indigo-600">
          RAG Interview Prep
        </p>
        <h1 className="mt-3 text-4xl font-bold tracking-tight text-slate-900">
          Practice for the job you&apos;re interviewing for
        </h1>
        <p className="mt-4 max-w-2xl text-lg text-slate-600">
          Paste the link to your job posting. We&apos;ll analyze it and run a mock
          interview using general role-specific job descriptions from our knowledge base.
        </p>
        <JobUrlForm />
        <p className="mt-4 text-sm text-slate-500">
          Admin?{" "}
          <Link href="/admin" className="text-indigo-600 hover:underline">
            Sync job descriptions from GitHub
          </Link>
        </p>
      </section>

      <section className="grid gap-6 md:grid-cols-3">
        {[
          {
            title: "Company Recruiter",
            desc: "Behavioral screening, culture fit, and motivation questions.",
          },
          {
            title: "Hiring Manager",
            desc: "Technical depth, projects, tools, and role-specific skills.",
          },
          {
            title: "Stakeholder (VP)",
            desc: "Strategy, business impact, and leadership at the executive level.",
          },
        ].map((item) => (
          <div
            key={item.title}
            className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm"
          >
            <h2 className="font-semibold text-slate-900">{item.title}</h2>
            <p className="mt-2 text-sm text-slate-600">{item.desc}</p>
          </div>
        ))}
      </section>
    </div>
  );
}
