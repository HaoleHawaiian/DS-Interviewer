"use client";

import { GoogleOAuthProvider } from "@react-oauth/google";
import { AdminPanel } from "@/components/AdminPanel";

export default function AdminPage() {
  const googleClientId = process.env.NEXT_PUBLIC_GOOGLE_CLIENT_ID || "";

  return (
    <div>
      <h1 className="text-3xl font-bold text-slate-900">Admin</h1>
      <p className="mt-2 text-slate-600">
        Create jobs, upload folders or Google Drive folders, and copy shareable interview
        links.
      </p>
      <div className="mt-8">
        {googleClientId ? (
          <GoogleOAuthProvider clientId={googleClientId}>
            <AdminPanel />
          </GoogleOAuthProvider>
        ) : (
          <AdminPanel />
        )}
      </div>
    </div>
  );
}
