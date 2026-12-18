import React, { useEffect, useState } from 'react';
import {
  AlertTriangle,
  ExternalLink,
  Leaf,
  Loader2,
  Search,
  ShieldAlert,
} from 'lucide-react';
import { useApp } from '../context/AppContext';
import { fetchAllKnowledge, searchKnowledgeConditions } from '../services/backendApi';
import { DiseaseKnowledge } from '../types/dermavision';

export const NaturalRemedies: React.FC = () => {
  const { selectedKnowledgeCondition, navigateSection } = useApp();
  const [conditions, setConditions] = useState<DiseaseKnowledge[]>([]);
  const [showAllConditions, setShowAllConditions] = useState(false);
  const [selectedSlug, setSelectedSlug] = useState<string>('all');
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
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
        setSelectedSlug(res[0].slug);
      }
    } catch (err) {
      setSearchError(err instanceof Error ? err.message : 'Unable to search natural remedies.');
    } finally {
      setSearchLoading(false);
    }
  };

  const loadConditions = () => {
    setLoading(true);
    setLoadError(null);
    fetchAllKnowledge()
      .then((list) => {
        setConditions(list);
        if (selectedKnowledgeCondition) {
          const q = selectedKnowledgeCondition.toLowerCase();
          const match = list.find(
            (c) =>
              c.name.toLowerCase() === q ||
              c.slug === q ||
              (c.aliases && c.aliases.some((a) => a.toLowerCase() === q))
          );
          if (match) setSelectedSlug(match.slug);
        }
      })
      .catch((err) => {
        setConditions([]);
        setLoadError(
          err instanceof Error ? err.message : 'Unable to load natural remedies.',
        );
      })
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadConditions();
  }, [selectedKnowledgeCondition]);

  if (loading) {
    return (
      <div className="dv-card p-12 text-center">
        <Loader2 className="h-7 w-7 animate-spin text-sage-500 mx-auto" />
      </div>
    );
  }

  if (loadError) {
    return (
      <div className="dv-card p-6 text-center space-y-3">
        <p className="text-sm text-rose-800">{loadError}</p>
        <button type="button" onClick={loadConditions} className="dv-btn-secondary text-xs">
          Retry
        </button>
      </div>
    );
  }

  const displayed =
    selectedSlug === 'all'
      ? conditions
      : conditions.filter((c) => c.slug === selectedSlug);

  return (
    <div className="space-y-6">
      <section className="dv-card p-5 space-y-3">
        <form onSubmit={handleSearch} className="flex flex-col sm:flex-row gap-2.5">
          <div className="relative flex-1">
            <Search className="h-4 w-4 text-charcoal-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search skin conditions for natural remedies (e.g. eczema, acne)..."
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
                  const isActive = selectedSlug === item.slug;
                  return (
                    <button
                      key={item.slug}
                      type="button"
                      onClick={() => setSelectedSlug(item.slug)}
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

      <div className="rounded-2xl border border-amber-200 bg-amber-50 p-4 sm:p-5 flex items-start gap-3">
        <ShieldAlert className="h-5 w-5 text-amber-700 shrink-0 mt-0.5" />
        <div className="text-xs sm:text-sm text-amber-950 space-y-1">
          <p className="font-semibold">
            Evidence-Supported Supportive Care Only — Not Medical Treatment
          </p>
          <p>
            Natural remedies never replace medical diagnosis or prescribed therapy. Never apply
            lemon juice, toothpaste, bleach, undiluted essential oils, or unverified pastes onto
            skin, open wounds, infections, or suspicious lesions.
          </p>
        </div>
      </div>

      <div className="flex flex-wrap gap-2">
        {(showAllConditions ? conditions : conditions.slice(0, 10)).map((c) => (
          <button
            key={c.slug}
            type="button"
            onClick={() => setSelectedSlug(c.slug)}
            className={`rounded-full px-3.5 py-1.5 text-xs font-medium border ${
              selectedSlug === c.slug
                ? 'bg-sage-500 text-white border-sage-500'
                : 'bg-white text-charcoal-700 border-warm-200 hover:bg-sage-50'
            }`}
          >
            {c.name}
          </button>
        ))}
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

      <div className="space-y-6">
        {displayed.map((cond) => (
          <section key={cond.slug} className="dv-card p-6 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-warm-200">
              <div>
                <h2 className="text-base font-semibold text-charcoal-900">{cond.name}</h2>
                <p className="text-xs text-charcoal-500">{cond.category}</p>
              </div>
              {(cond.remedy_safety?.safety_blocked || cond.is_cancer_or_precancerous) && (
                <span className="rounded-full bg-red-50 border border-red-200 px-3 py-0.5 text-xs font-medium text-red-700">
                  Medical Evaluation Required
                </span>
              )}
            </div>

            {cond.remedies.map((rem) =>
              !rem.is_appropriate ? (
                <div
                  key={rem.id}
                  className="rounded-xl border border-red-200 bg-red-50/60 p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3"
                >
                  <div className="space-y-1 text-xs sm:text-sm text-red-900">
                    <p className="font-semibold flex items-center gap-1.5">
                      <AlertTriangle className="h-4 w-4 text-red-700" />
                      {rem.remedy_name}
                    </p>
                    <p>{rem.unavailable_reason || rem.who_should_avoid}</p>
                  </div>
                  <button
                    type="button"
                    onClick={() => navigateSection('find-doctors')}
                    className="dv-btn-outline text-xs shrink-0"
                  >
                    Find Dermatologists
                  </button>
                </div>
              ) : (
                <div
                  key={rem.id}
                  className="rounded-xl border border-warm-200 bg-warm-50/40 p-4 space-y-2.5 text-xs"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <h3 className="text-sm font-semibold text-charcoal-900 flex items-center gap-1.5">
                      <Leaf className="h-4 w-4 text-sage-600" />
                      {rem.remedy_name}
                    </h3>
                    <span className="rounded-full bg-sage-50 border border-sage-200 px-2.5 py-0.5 text-[11px] font-medium text-sage-700">
                      {rem.evidence_level}
                    </span>
                  </div>

                  <p className="text-charcoal-700">
                    <strong>What it may help with:</strong> {rem.helps_with}
                  </p>
                  <p className="text-charcoal-700">
                    <strong>How it is generally used:</strong> {rem.general_usage}
                  </p>
                  <p className="text-amber-900">
                    <strong>Irritation / allergy risks:</strong> {rem.irritation_allergy_risks}
                  </p>
                  <p className="text-red-900">
                    <strong>Who should avoid it:</strong> {rem.who_should_avoid}
                  </p>
                  <p className="text-charcoal-700">
                    <strong>When to seek medical attention:</strong>{' '}
                    {rem.when_to_seek_medical_attention}
                  </p>

                  <div className="pt-1">
                    <a
                      href={rem.source_url}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 font-medium text-tealcare-700 hover:underline"
                    >
                      Reference: {rem.source_name} <ExternalLink className="h-3 w-3" />
                    </a>
                  </div>
                </div>
              )
            )}
          </section>
        ))}
      </div>
    </div>
  );
};
