import React, { useEffect, useState } from 'react';
import {
  AlertTriangle,
  Ban,
  ClipboardPlus,
  ExternalLink,
  Loader2,
  Search,
  Stethoscope,
} from 'lucide-react';
import { useApp } from '../context/AppContext';
import { askKnowledgeAI, fetchAllKnowledge, fetchConditionKnowledge } from '../services/backendApi';
import { DiseaseKnowledge } from '../types/dermavision';
import { MedicalDisclaimer } from '../components/MedicalDisclaimer';

export const TreatmentCare: React.FC = () => {
  const { selectedKnowledgeCondition, navigateSection } = useApp();

  const [conditions, setConditions] = useState<DiseaseKnowledge[]>([]);
  const [showAllConditions, setShowAllConditions] = useState(false);
  const [activeDetail, setActiveDetail] = useState<DiseaseKnowledge | null>(null);
  const [loading, setLoading] = useState(true);
  const [aiQuery, setAiQuery] = useState('');
  const [aiLoading, setAiLoading] = useState(false);
  const [aiError, setAiError] = useState<string | null>(null);
  const [aiResult, setAiResult] = useState<{
    found: boolean;
    llm_configured: boolean;
    answer: string;
    citations: Array<{ title: string; source_name: string; source_url: string }>;
  } | null>(null);

  const handleAskAI = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!aiQuery.trim()) return;
    setAiLoading(true);
    setAiError(null);
    try {
      const res = await askKnowledgeAI(aiQuery.trim(), 'treatment');
      setAiResult(res);
    } catch (err) {
      setAiError(err instanceof Error ? err.message : 'Unable to retrieve treatment information.');
    } finally {
      setAiLoading(false);
    }
  };

  useEffect(() => {
    setLoading(true);
    Promise.all([
      fetchAllKnowledge(),
      selectedKnowledgeCondition
        ? fetchConditionKnowledge(selectedKnowledgeCondition)
        : Promise.resolve(null),
    ])
      .then(([all, specific]) => {
        setConditions(all);
        setActiveDetail(specific || all[0] || null);
      })
      .finally(() => setLoading(false));
  }, [selectedKnowledgeCondition]);

  if (loading) {
    return (
      <div className="dv-card p-12 text-center">
        <Loader2 className="h-7 w-7 animate-spin text-sage-500 mx-auto" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <MedicalDisclaimer
        compact
        message="Treatment & Care provides medically attributed educational information only. It NEVER generates prescriptions, dosages, or personalized medical orders."
      />

      <section className="dv-card p-5 space-y-3">
        <form onSubmit={handleAskAI} className="flex flex-col sm:flex-row gap-2.5">
          <div className="relative flex-1">
            <Search className="h-4 w-4 text-charcoal-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={aiQuery}
              onChange={(e) => setAiQuery(e.target.value)}
              placeholder="Search any skin condition or ask a treatment question (e.g. eczema, acne)..."
              className="dv-input pl-10"
            />
          </div>
          <button type="submit" disabled={aiLoading || !aiQuery.trim()} className="dv-btn-primary text-xs sm:text-sm">
            {aiLoading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Search className="h-4 w-4" />}
            Search & Ask AI
          </button>
        </form>
        {aiError && <p className="text-xs text-red-700">{aiError}</p>}
        {aiResult && (
          <div className="rounded-xl border border-sage-200 bg-sage-50/50 p-4 space-y-2 text-xs text-charcoal-800">
            <p className="whitespace-pre-line leading-relaxed">{aiResult.answer}</p>
            {aiResult.citations.length > 0 && (
              <div className="pt-2 border-t border-sage-200 flex flex-wrap gap-2">
                {aiResult.citations.map((c, i) => (
                  <a
                    key={i}
                    href={c.source_url}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 text-tealcare-700 underline"
                  >
                    {c.source_name} <ExternalLink className="h-3 w-3" />
                  </a>
                ))}
              </div>
            )}
          </div>
        )}
      </section>

      <section className="dv-card p-5 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-base font-semibold text-charcoal-900">
            Browse Condition Treatment & Care Guides
          </h2>
          <button
            type="button"
            onClick={() => navigateSection('find-doctors')}
            className="dv-btn-secondary text-xs"
          >
            <Stethoscope className="h-3.5 w-3.5" /> Consult a Clinician
          </button>
        </div>

        <div className="flex flex-wrap gap-2">
          {(showAllConditions ? conditions : conditions.slice(0, 10)).map((c) => {
            const active = activeDetail?.slug === c.slug;
            return (
              <button
                key={c.slug}
                type="button"
                onClick={() => setActiveDetail(c)}
                className={`rounded-full px-3.5 py-1.5 text-xs font-medium border transition-colors ${
                  active
                    ? 'bg-sage-500 text-white border-sage-500'
                    : 'bg-warm-50 text-charcoal-700 border-warm-200 hover:bg-sage-50'
                }`}
              >
                {c.name}
              </button>
            );
          })}
          {conditions.length > 10 && (
            <button
              type="button"
              onClick={() => setShowAllConditions((v) => !v)}
              className="rounded-full px-3.5 py-1.5 text-xs font-medium border border-sage-300 bg-sage-50 text-sage-800 hover:bg-sage-100 transition-colors"
            >
              {showAllConditions ? 'Show fewer' : `Show all (${conditions.length})`}
            </button>
          )}
        </div>
      </section>

      {activeDetail && (
        <section className="dv-card p-6 space-y-6">
          <div className="flex flex-wrap items-start justify-between gap-3 pb-4 border-b border-warm-200">
            <div>
              <span className="text-xs font-semibold uppercase tracking-wider text-tealcare-700">
                {activeDetail.category}
              </span>
              <h3 className="mt-1 text-xl font-semibold text-charcoal-900">{activeDetail.name}</h3>
              <p className="mt-2 text-sm text-charcoal-700 leading-relaxed max-w-3xl">
                {activeDetail.overview}
              </p>
            </div>
            <a
              href={activeDetail.source_url}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1.5 rounded-xl border border-sage-200 bg-sage-50 px-3 py-1.5 text-xs font-medium text-sage-800 hover:bg-sage-100 shrink-0"
            >
              {activeDetail.source_name} <ExternalLink className="h-3.5 w-3.5" />
            </a>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-5 text-sm">
            <div className="rounded-xl border border-warm-200 bg-warm-50/50 p-4 space-y-2">
              <h4 className="font-semibold text-charcoal-900">Common Symptoms</h4>
              <ul className="list-disc pl-4 space-y-1 text-xs sm:text-sm text-charcoal-700">
                {activeDetail.common_symptoms.map((s, i) => (
                  <li key={i}>{s}</li>
                ))}
              </ul>
            </div>

            <div className="rounded-xl border border-tealcare-200 bg-tealcare-50/40 p-4 space-y-2">
              <h4 className="font-semibold text-charcoal-900 flex items-center gap-1.5">
                <Stethoscope className="h-4 w-4 text-tealcare-600" />
                General Medical Treatment Options (Clinician Exam Required)
              </h4>
              <ul className="list-disc pl-4 space-y-1 text-xs sm:text-sm text-charcoal-700">
                {(activeDetail.treatment?.general_treatment_options ?? []).map((t, i) => (
                  <li key={i}>{t}</li>
                ))}
              </ul>
            </div>

            <div className="rounded-xl border border-sage-200 bg-sage-50/40 p-4 space-y-2">
              <h4 className="font-semibold text-charcoal-900 flex items-center gap-1.5">
                <ClipboardPlus className="h-4 w-4 text-sage-600" /> Basic Skin-Care Instructions
              </h4>
              <ul className="list-disc pl-4 space-y-1 text-xs sm:text-sm text-charcoal-700">
                {(activeDetail.treatment?.basic_skincare ?? []).map((b, i) => (
                  <li key={i}>{b}</li>
                ))}
              </ul>
            </div>

            <div className="rounded-xl border border-warm-200 bg-white p-4 space-y-2">
              <h4 className="font-semibold text-charcoal-900 flex items-center gap-1.5">
                <Ban className="h-4 w-4 text-red-600" /> Things to Avoid
              </h4>
              <ul className="list-disc pl-4 space-y-1 text-xs sm:text-sm text-charcoal-700">
                {(activeDetail.treatment?.things_to_avoid ?? []).map((a, i) => (
                  <li key={i}>{a}</li>
                ))}
              </ul>
            </div>
          </div>

          <div className="rounded-xl border border-amber-200 bg-amber-50/60 p-4 space-y-2">
            <h4 className="text-sm font-semibold text-amber-900 flex items-center gap-1.5">
              <AlertTriangle className="h-4 w-4 text-amber-700" />
              When Professional Treatment & Urgent Evaluation Are Needed
            </h4>
            <ul className="list-disc pl-5 space-y-1 text-xs sm:text-sm text-amber-950">
              {activeDetail.warning_signs.map((w, i) => (
                <li key={i}>{w}</li>
              ))}
              {(activeDetail.treatment?.urgent_warnings ?? []).map((u, i) => (
                <li key={`u-${i}`}>{u}</li>
              ))}
            </ul>
          </div>
        </section>
      )}
    </div>
  );
};
