import Link from "next/link";

export default function Home() {
  return (
    <div className="space-y-10">
      <section className="rounded-2xl border border-slate-200 bg-white p-10 shadow-sm">
        <p className="text-sm font-medium uppercase tracking-wide text-indigo-600">
          RAG Interview Prep
        </p>
        <h1 className="mt-3 text-4xl font-bold tracking-tight text-slate-900">
          Practice interviews tailored to your job
        </h1>
        <p className="mt-4 max-w-2xl text-lg text-slate-600">
          Upload job descriptions and interview questions, share a link, and practice
          with three interviewer personas: recruiter, hiring manager, and stakeholder.
        </p>
        <div className="mt-8 flex flex-wrap gap-3">
          <Link
            href="/admin"
            className="rounded-lg bg-indigo-600 px-5 py-2.5 text-sm font-medium text-white hover:bg-indigo-700"
          >
            Go to Admin
          </Link>
        </div>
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

      <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <h2 className="text-lg font-semibold text-slate-900">Supported roles</h2>
        <p className="mt-2 text-sm text-slate-600">
          Business Analyst, Data Analyst, Data Scientist, Data Engineer, AI Engineer,
          and ML Engineer at Mid, Senior, and Staff levels across 12 industries.
        </p>
      </section>
    </div>
  );
}
