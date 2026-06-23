"use client";

import { Persona, PERSONA_LABELS } from "@/lib/api";

interface PersonaSelectorProps {
  value: Persona;
  onChange: (persona: Persona) => void;
}

const PERSONAS: Persona[] = ["recruiter", "hiring_manager", "stakeholder"];

export function PersonaSelector({ value, onChange }: PersonaSelectorProps) {
  return (
    <div className="flex flex-wrap gap-2">
      {PERSONAS.map((persona) => (
        <button
          key={persona}
          type="button"
          onClick={() => onChange(persona)}
          className={`rounded-full px-4 py-2 text-sm font-medium transition ${
            value === persona
              ? "bg-indigo-600 text-white shadow"
              : "bg-white text-slate-700 ring-1 ring-slate-200 hover:bg-slate-50"
          }`}
        >
          {PERSONA_LABELS[persona]}
        </button>
      ))}
    </div>
  );
}
