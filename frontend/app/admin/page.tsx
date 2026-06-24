"use client";

import { AdminPanel } from "@/components/AdminPanel";

export default function AdminPage() {
  return (
    <div>
      <h1 className="text-3xl font-bold text-slate-900">Admin</h1>
      <p className="mt-2 text-slate-600">
        Sync general job descriptions from the GitHub repository into the RAG library.
      </p>
      <div className="mt-8">
        <AdminPanel />
      </div>
    </div>
  );
}
