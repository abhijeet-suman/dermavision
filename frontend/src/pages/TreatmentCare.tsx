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
import { fetchAllKnowledge, fetchConditionKnowledge, searchKnowledgeConditions } from '../services/backendApi';
import { DiseaseKnowledge } from '../types/dermavision';
import { MedicalDisclaimer } from '../components/MedicalDisclaimer';

export const TreatmentCare: React.FC = () => {
  const { selectedKnowledgeCondition, navigateSection } = useApp();

  const [conditions, setConditions] = useState<DiseaseKnowledge[]>([]);
  const [showAllConditions, setShowAllConditions] = useState(false);
  const [activeDetail, setActiveDetail] = useState<DiseaseKnowledge | null>(null);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');
  const [searchLoading, setSearchLoading] = useState(false);
  const [searchError, setSearchError] = useState<string | null>(null);
  const [searchResults, setSearchResults] = useState<DiseaseKnowledge[] | null>(null);

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!searchQuery.trim()) return;
    setSearchLoading(true);
    setSearchError(null);
    try {
      const res = await searchKnowledgeConditions(searchQuery.trim(), 5);
      setSearchResults(res);
      if (res.length > 0) {
        setActiveDetail(res[0]);
      }
    } catch (err) {
      setSearchError(err instanceof Error ? err.message : 'Unable to search skin conditions.');
    } finally {
      setSearchLoading(false);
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
        <form onSubmit={handleSearch} className="flex flex-col sm:flex-row gap-2.5">
          <div className="relative flex-1">
            <Search className="h-4 w-4 text-charcoal-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search any skin condition (e.g. eczema, psoriasis, ringworm)..."
              className="dv-input pl-10"
            />
          </div>
          <button type="submit" disabled={searchLoading || !searchQuery.trim()} className="dv-btn-primary text-xs sm:text-sm">
            {searchLoading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Search className="h-4 w-4" />}
            Search
          </button>
        </form>
        {searchError && <p className="text-xs text-red-700">{searchError}</p>}
        {searchResults && (
          <div className="space-y-2">
            <p className="text-xs font-medium text-charcoal-600">
              {searchResults.length > 0
                ? `Top ${searchResults.length} similar conditions:`
                : 'No matching skin conditions found.'}
            </p>
            {searchResults.length > 0 && (
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2">
                {searchResults.map((item) => {
                  const isActive = activeDetail?.slug === item.slug;
                  return (
                    <button
                      key={item.slug}
                      type="button"
                      onClick={() => setActiveDetail(item)}
                      className={`text-left rounded-xl border p-3 transition-colors ${
                        isActive
                          ? 'border-sage-600 bg-sage-50'
                          : 'border-warm-200 bg-warm-50/50 hover:border-sage-300'
                      }`}
                    >
                      <p className="text-xs font-semibold text-charcoal-900">{item.name}</p>
                      <p className="text-[11px] text-charcoal-500">{item.category}</p>
                    </button>
                  );
                })}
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
