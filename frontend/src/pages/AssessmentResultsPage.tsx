import React, { useEffect, useState } from 'react';
import {
  AlertTriangle,
  ArrowRight,
  Bandage,
  ChevronDown,
  ChevronUp,
  ClipboardPlus,
  Download,
  ExternalLink,
  Leaf,
  Loader2,
  MapPin,
  ShieldAlert,
  Star,
} from 'lucide-react';
import { useApp } from '../context/AppContext';
import { AuthImage } from '../components/AuthImage';
import { MedicalDisclaimer } from '../components/MedicalDisclaimer';
import {
  downloadAuthorizedPdf,
  fetchConditionKnowledge,
  generateBackendReport,
  submitFeedback,
} from '../services/backendApi';
import { DiseaseKnowledge } from '../types/dermavision';

export const AssessmentResultsPage: React.FC = () => {
  const {
    activeAssessmentResult,
    setView,
    openTreatmentForCondition,
  } = useApp();

  const [knowledge, setKnowledge] = useState<DiseaseKnowledge | null>(null);
  const [knowledgeLoading, setKnowledgeLoading] = useState(false);
  const [knowledgeError, setKnowledgeError] = useState<string | null>(null);
  const [remediesOpen, setRemediesOpen] = useState(false);
  const [pdfLoading, setPdfLoading] = useState(false);
  const [pdfStatus, setPdfStatus] = useState<string | null>(null);

  const [rating, setRating] = useState<number>(5);
  const [comments, setComments] = useState('');
  const [feedbackSent, setFeedbackSent] = useState(false);

  const result = activeAssessmentResult;
  const ar = result?.analysis_result;

  useEffect(() => {
    const queryName = ar?.predicted_condition;
    if (!queryName) {
      setKnowledge(null);
      setKnowledgeError(null);
      setKnowledgeLoading(false);
      return;
    }
    setKnowledgeLoading(true);
    setKnowledgeError(null);
    fetchConditionKnowledge(queryName)
      .then((data) => {
        setKnowledge(data);
      })
      .catch((err) => {
        setKnowledge(null);
        setKnowledgeError(
          err instanceof Error ? err.message : 'Unable to load condition knowledge.',
        );
      })
      .finally(() => setKnowledgeLoading(false));
  }, [ar?.predicted_condition]);

  if (!result) {
    return (
      <div className="dv-card p-8 text-center space-y-3">
        <p className="text-sm text-charcoal-700">No assessment selected.</p>
        <button type="button" onClick={() => setView('skin-assessment')} className="dv-btn-primary">
          Start New Assessment
        </button>
      </div>
    );
  }

  const handleDownloadPdf = async () => {
    setPdfLoading(true);
    setPdfStatus(null);
    try {
      const rep = await generateBackendReport({ assessment_id: result.id });
      await downloadAuthorizedPdf(rep.download_url, `${rep.report_uid}_DermaVision_Report.pdf`);
      setPdfStatus(`Report ${rep.report_uid} downloaded and saved to My Reports.`);
    } catch (err) {
      setPdfStatus(err instanceof Error ? err.message : 'PDF generation failed.');
    } finally {
      setPdfLoading(false);
    }
  };

  const handleSendFeedback = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await submitFeedback({
        assessment_id: result.id,
        rating,
        helpful: rating >= 3,
        comments: comments.trim() || undefined,
      });
      setFeedbackSent(true);
    } catch {
      // non-critical
    }
  };

  const symptomPairs = result.symptoms
    ? [
        ['Itching', result.symptoms.itching],
        ['Pain', result.symptoms.pain],
        ['Redness / Swelling', result.symptoms.redness_swelling],
        ['Bleeding / Discharge', result.symptoms.discharge],
        ['Dry / Flaky / Scaly', result.symptoms.dry_scaly],
        ['Blisters', result.symptoms.blisters],
        ['Size Increase', result.symptoms.size_increase],
        ['Colour Change', result.symptoms.colour_change],
        ['Recurrent', result.symptoms.recurrent],
        ['Triggers', result.symptoms.triggers],
      ].filter(([, v]) => Boolean(v))
    : [];

  return (
    <div className="space-y-6 max-w-5xl mx-auto">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-charcoal-900">Skin Assessment Summary</h1>
          <p className="text-xs text-charcoal-500">
            Assessment #{result.id} · {new Date(result.created_at).toLocaleString()}
          </p>
        </div>
        <button
          type="button"
          onClick={() => setView('dashboard')}
          className="dv-btn-primary text-xs sm:text-sm"
        >
          Go to Personalised Dashboard <ArrowRight className="h-4 w-4" />
        </button>
      </div>

      <MedicalDisclaimer />

      {/* Main Summary Card: Image + Condition + Confidence */}
      <section className="dv-card p-6 grid grid-cols-1 md:grid-cols-12 gap-6 items-start">
        <div className="md:col-span-4 space-y-2">
          {result.image_url ? (
            <AuthImage
              srcPath={result.image_url}
              alt="Uploaded skin concern"
              className="w-full h-56 object-cover rounded-xl border border-warm-200 bg-warm-50"
            />
          ) : (
            <div className="h-48 rounded-xl border border-dashed border-warm-200 bg-warm-50 flex items-center justify-center text-xs text-charcoal-500 p-4 text-center">
              No photograph submitted for this assessment
            </div>
          )}
          <p className="text-xs text-charcoal-500 text-center">
            Concern: <strong className="text-charcoal-800">{result.concern_category}</strong>
          </p>
        </div>

        <div className="md:col-span-8 space-y-4">
          {ar?.model_status === 'classified' ? (
            <>
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <span className="text-xs font-semibold uppercase tracking-wider text-tealcare-700">
                    {ar.predicted_category || 'Predicted Category'}
                  </span>
                  <span className="inline-flex items-center rounded-full bg-sage-100 px-2.5 py-0.5 text-[11px] font-semibold text-sage-800">
                    Possible classification
                  </span>
                </div>
                <h2 className="mt-1 text-2xl font-semibold text-charcoal-900">
                  Possible Classification: {ar.predicted_condition}
                </h2>
                {ar.confidence_score !== null && (
                  <p className="mt-1 text-sm text-charcoal-600 tabular-nums">
                    {ar.model_name} Top Score:{' '}
                    <strong className="text-sage-700">
                      {(ar.confidence_score * 100).toFixed(1)}%
                    </strong>{' '}
                    <span className="text-xs text-charcoal-500">
                      (relative model score, not a confirmed diagnosis)
                    </span>
                  </p>
                )}
              </div>

              {ar.alternative_predictions.length > 0 && (
                <div className="space-y-2">
                  <p className="text-xs font-semibold text-charcoal-700">
                    Top {ar.alternative_predictions.length} Model Predictions
                  </p>
                  {ar.alternative_predictions.map((alt, idx) => (
                    <div
                      key={idx}
                      className="rounded-xl border border-warm-200 bg-warm-50/50 px-3.5 py-2 text-xs space-y-1.5"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-medium text-charcoal-900">
                          {idx + 1}. {alt.condition}
                        </span>
                        <span className="font-semibold text-sage-700 tabular-nums">
                          {(alt.confidence * 100).toFixed(1)}%
                        </span>
                      </div>
                      <div className="h-1.5 w-full rounded-full bg-warm-200 overflow-hidden">
                        <div
                          className="h-full rounded-full bg-sage-600 transition-all"
                          style={{ width: `${Math.min(100, Math.max(2, alt.confidence * 100))}%` }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </>
          ) : ar?.model_status === 'inconclusive' ? (
            <div className="space-y-4">
              <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 space-y-1.5">
                <p className="text-sm font-semibold text-amber-900 flex items-center gap-2">
                  <AlertTriangle className="h-4 w-4 text-amber-700" />
                  Inconclusive classification
                </p>
                <p className="text-xs text-amber-900 leading-relaxed">{ar.limitations_note}</p>
              </div>

              {ar.alternative_predictions.length > 0 && (
                <div className="space-y-2">
                  <p className="text-xs font-semibold text-charcoal-700">
                    Top {ar.alternative_predictions.length} Candidate Predictions (Below Threshold)
                  </p>
                  {ar.alternative_predictions.map((alt, idx) => (
                    <div
                      key={idx}
                      className="rounded-xl border border-warm-200 bg-warm-50/50 px-3.5 py-2 text-xs space-y-1.5"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-medium text-charcoal-900">
                          {idx + 1}. {alt.condition}
                        </span>
                        <span className="font-semibold text-amber-800 tabular-nums">
                          {(alt.confidence * 100).toFixed(1)}%
                        </span>
                      </div>
                      <div className="h-1.5 w-full rounded-full bg-warm-200 overflow-hidden">
                        <div
                          className="h-full rounded-full bg-amber-500 transition-all"
                          style={{ width: `${Math.min(100, Math.max(2, alt.confidence * 100))}%` }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          ) : ar?.model_status === 'model_unavailable' ? (
            <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 space-y-1.5">
              <p className="text-sm font-semibold text-amber-900 flex items-center gap-2">
                <AlertTriangle className="h-4 w-4 text-amber-700" />
                Skin Classification Model Not Connected
              </p>
              <p className="text-xs text-amber-950 leading-relaxed">{ar.limitations_note}</p>
            </div>
          ) : (
            <div className="rounded-xl border border-sage-200 bg-sage-50/70 p-4 space-y-1.5">
              <p className="text-sm font-semibold text-charcoal-900">
                Symptom-Only Assessment Recorded
              </p>
              <p className="text-xs text-charcoal-700 leading-relaxed">
                {ar?.limitations_note ||
                  'No image was uploaded. Review the educational information below or consult a dermatologist.'}
              </p>
            </div>
          )}

          {ar && (
            <p className="text-xs text-charcoal-500 border-t border-warm-200 pt-3">
              <strong>Model Limitations:</strong> {ar.limitations_note}
            </p>
          )}

          {result.alignment && (
            <div className="rounded-xl border border-warm-200 bg-warm-50/70 p-4 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="text-xs font-semibold uppercase tracking-wide text-charcoal-700">
                  Image &amp; Symptom Alignment
                </h3>
                <span className="rounded-full bg-white border border-warm-200 px-2.5 py-0.5 text-[11px] font-semibold text-charcoal-800 capitalize">
                  {result.alignment.alignment_status.replace(/_/g, ' ')}
                </span>
              </div>
              <p className="text-xs text-charcoal-800">{result.alignment.summary}</p>

              {result.alignment.candidates.length > 0 && (
                <div className="space-y-1.5">
                  {result.alignment.candidates.map((c) => (
                    <div
                      key={`${c.role}-${c.condition_label}`}
                      className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-warm-200 bg-white px-3 py-2 text-xs"
                    >
                      <span className="font-medium text-charcoal-900">
                        {c.condition_label}{' '}
                        <span className="text-[11px] font-normal text-charcoal-500">({c.role})</span>
                      </span>
                      <span className="text-[11px] font-medium text-charcoal-700 capitalize">
                        {c.supported ? c.alignment_status.replace(/_/g, ' ') : 'Unsupported'}
                      </span>
                    </div>
                  ))}
                </div>
              )}

              {result.alignment.medical_warnings.length > 0 && (
                <div className="rounded-lg border border-rose-200 bg-rose-50 p-3 space-y-1">
                  <p className="text-xs font-semibold text-rose-900">Medical Warnings</p>
                  <ul className="list-disc pl-4 space-y-0.5 text-[11px] text-rose-900">
                    {result.alignment.medical_warnings.map((w, i) => (
                      <li key={i}>{w}</li>
                    ))}
                  </ul>
                </div>
              )}

              <p className="text-[11px] text-charcoal-500">{result.alignment.uncertainty_note}</p>
            </div>
          )}

          {/* Action Buttons */}
          <div className="flex flex-wrap gap-2.5 pt-1">
            <button
              type="button"
              disabled={pdfLoading}
              onClick={handleDownloadPdf}
              className="dv-btn-primary text-xs"
            >
              {pdfLoading ? (
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
              ) : (
                <Download className="h-3.5 w-3.5" />
              )}
              Download PDF Report
            </button>
            <button
              type="button"
              onClick={() =>
                result.concern_category === 'Wound or injury'
                  ? setView('wound-tracking')
                  : openTreatmentForCondition(ar?.predicted_condition || result.concern_category)
              }
              className="dv-btn-secondary text-xs"
            >
              <Bandage className="h-3.5 w-3.5" />
              Track This Condition
            </button>
            <button
              type="button"
              onClick={() => setView('find-doctors')}
              className="dv-btn-outline text-xs"
            >
              <MapPin className="h-3.5 w-3.5" /> Find Dermatologists
            </button>
          </div>

          {pdfStatus && (
            <p className="text-xs text-sage-700 font-medium">{pdfStatus}</p>
          )}
        </div>
      </section>

      {/* User-Reported Symptoms */}
      <section className="dv-card p-6 space-y-3">
        <h3 className="text-base font-semibold text-charcoal-900">User-Reported Symptoms</h3>
        <p className="text-xs text-charcoal-500">
          Affected Location: <strong>{result.body_part || 'Not specified'}</strong> · Duration:{' '}
          <strong>{result.duration || 'Not specified'}</strong>
        </p>

        {symptomPairs.length === 0 && !result.symptoms?.other_symptoms ? (
          <p className="text-xs text-charcoal-500">No optional symptom answers were selected.</p>
        ) : (
          <div className="flex flex-wrap gap-2">
            {symptomPairs.map(([label, val]) => (
              <span
                key={String(label)}
                className="rounded-xl border border-warm-200 bg-warm-50 px-3 py-1.5 text-xs text-charcoal-800"
              >
                <strong>{label}:</strong> {val}
              </span>
            ))}
          </div>
        )}
        {result.symptoms?.other_symptoms && (
          <p className="text-xs text-charcoal-700">
            <strong>Other Notes:</strong> {result.symptoms.other_symptoms}
          </p>
        )}
      </section>

      {/* Educational Information, Next Steps & When to Consult */}
      {knowledge && (
        <section className="dv-card p-6 space-y-5">
          <div className="flex flex-wrap items-start justify-between gap-2">
            <div>
              <span className="text-xs font-semibold uppercase tracking-wider text-tealcare-700">
                Educational Care Guidance · {knowledge.category}
              </span>
              <h3 className="mt-1 text-lg font-semibold text-charcoal-900">{knowledge.name}</h3>
            </div>
            <a
              href={knowledge.source_url}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1 text-xs font-medium text-tealcare-700 hover:underline"
            >
              Source: {knowledge.source_name} <ExternalLink className="h-3 w-3" />
            </a>
          </div>

          <p className="text-sm text-charcoal-700 leading-relaxed">{knowledge.overview}</p>

          {knowledge.is_cancer_or_precancerous && (
            <div className="rounded-xl border border-red-200 bg-red-50 p-4 flex items-start gap-3">
              <ShieldAlert className="h-5 w-5 text-red-700 shrink-0 mt-0.5" />
              <p className="text-xs sm:text-sm text-red-900">
                <strong>Recommended Next Step:</strong> This result may require prompt professional
                evaluation by a dermatologist. Home remedies cannot treat cancerous or precancerous
                skin lesions.
              </p>
            </div>
          )}

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
            <div className="rounded-xl border border-warm-200 bg-warm-50/50 p-4 space-y-1.5">
              <p className="font-semibold text-charcoal-900">Recommended Next Steps</p>
              <ul className="list-disc pl-4 space-y-1 text-charcoal-700">
                {(knowledge.treatment?.basic_skincare ?? []).map((s, idx) => (
                  <li key={idx}>{s}</li>
                ))}
                <li>Share your PDF summary report with a healthcare clinician.</li>
              </ul>
            </div>

            <div className="rounded-xl border border-amber-200 bg-amber-50/50 p-4 space-y-1.5">
              <p className="font-semibold text-amber-900">When to Consult a Dermatologist</p>
              <ul className="list-disc pl-4 space-y-1 text-amber-950">
                {knowledge.warning_signs.map((w, idx) => (
                  <li key={idx}>{w}</li>
                ))}
              </ul>
            </div>
          </div>

          <div className="flex flex-wrap gap-3">
            <button
              type="button"
              onClick={() => openTreatmentForCondition(knowledge.name)}
              className="dv-btn-secondary text-xs"
            >
              <ClipboardPlus className="h-3.5 w-3.5" /> Full Treatment & Care Guide
            </button>
          </div>
        </section>
      )}

      {/* Natural Remedies & Self-Care (Expandable Accordion) */}
      <section className="dv-card overflow-hidden">
        <button
          type="button"
          aria-expanded={remediesOpen}
          aria-controls="remedies-accordion-panel"
          onClick={() => setRemediesOpen((prev) => !prev)}
          className="w-full p-5 flex items-center justify-between gap-3 text-left hover:bg-warm-50/60 transition-colors"
        >
          <div className="flex items-center gap-2.5 min-w-0">
            <Leaf className="h-4 w-4 text-sage-600 shrink-0" />
            <div className="min-w-0">
              <h3 className="text-base font-semibold text-charcoal-900">
                Natural Remedies &amp; Self-Care
              </h3>
              {ar?.predicted_condition && (
                <p className="text-xs text-charcoal-500 truncate">
                  For top predicted condition: {ar.predicted_condition}
                </p>
              )}
            </div>
          </div>
          {remediesOpen ? (
            <ChevronUp className="h-4 w-4 text-charcoal-500 shrink-0" />
          ) : (
            <ChevronDown className="h-4 w-4 text-charcoal-500 shrink-0" />
          )}
        </button>

        {remediesOpen && (
          <div
            id="remedies-accordion-panel"
            className="px-5 pb-5 pt-1 space-y-4 border-t border-warm-200"
          >
            {!ar?.predicted_condition ? (
          <p className="text-xs text-charcoal-600">
            No primary condition prediction is available for this assessment, so no condition-specific home remedies are shown.
          </p>
        ) : knowledgeLoading ? (
          <p className="text-xs text-charcoal-600">Loading supportive care information...</p>
        ) : knowledgeError || !knowledge ? (
          <p className="text-xs text-charcoal-600">
            Condition-specific natural remedy information is unavailable for this assessment. Please consult a qualified dermatologist before trying any home remedies.
          </p>
        ) : knowledge.remedy_safety?.safety_blocked ||
          knowledge.is_cancer_or_precancerous ||
          ar?.requires_urgent_care ? (
          <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-xs text-rose-900 space-y-1">
            <p className="font-semibold">Medical Evaluation Required</p>
            <p>
              {knowledge.remedy_safety?.message ||
                `Home or natural remedies are not appropriate for ${knowledge.name} or potentially high-risk lesions. Please seek prompt evaluation by a qualified dermatologist or healthcare professional.`}
            </p>
          </div>
        ) : knowledge.remedies.filter((r) => r.is_appropriate).length === 0 ? (
          <p className="text-xs text-charcoal-600">
            No appropriate home remedies are listed for {knowledge.name}. Follow standard medical guidance.
          </p>
        ) : (
          <div className="space-y-3">
            {knowledge.remedies
              .filter((r) => r.is_appropriate)
              .map((rem) => (
                <div
                  key={rem.id}
                  className="rounded-xl border border-warm-200 bg-warm-50/50 p-4 space-y-2 text-xs"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <h4 className="font-semibold text-charcoal-900">{rem.remedy_name}</h4>
                    <span className="rounded-full bg-sage-50 border border-sage-200 px-2.5 py-0.5 text-[11px] font-medium text-sage-800">
                      {rem.evidence_level}
                    </span>
                  </div>
                  <p className="text-charcoal-700">
                    <strong>May help with:</strong> {rem.helps_with}
                  </p>
                  <p className="text-charcoal-700">
                    <strong>General usage:</strong> {rem.general_usage}
                  </p>
                  <p className="text-charcoal-700">
                    <strong>Irritation / allergy risks:</strong> {rem.irritation_allergy_risks}
                  </p>
                  <p className="text-charcoal-700">
                    <strong>Who should avoid:</strong> {rem.who_should_avoid}
                  </p>
                  <p className="text-amber-900">
                    <strong>When to seek medical attention:</strong> {rem.when_to_seek_medical_attention}
                  </p>
                  <p className="text-[11px] text-charcoal-500">
                    Source:{' '}
                    <a
                      href={rem.source_url}
                      target="_blank"
                      rel="noreferrer"
                      className="underline hover:text-sage-700"
                    >
                      {rem.source_name}
                    </a>
                  </p>
                </div>
              ))}
          </div>
        )}
          </div>
        )}
      </section>

      {/* Optional Feedback */}
      <section className="dv-card p-5 space-y-3">
        <h4 className="text-sm font-semibold text-charcoal-900">Assessment Experience Feedback</h4>
        {feedbackSent ? (
          <p className="text-xs text-sage-700 font-medium">
            Thank you — your feedback has been saved.
          </p>
        ) : (
          <form onSubmit={handleSendFeedback} className="flex flex-col sm:flex-row gap-3 items-start sm:items-center">
            <div className="flex items-center gap-1">
              {[1, 2, 3, 4, 5].map((n) => (
                <button
                  key={n}
                  type="button"
                  onClick={() => setRating(n)}
                  className="p-1"
                  aria-label={`Rate ${n} stars`}
                >
                  <Star
                    className={`h-4 w-4 ${
                      n <= rating ? 'fill-sage-500 text-sage-500' : 'text-warm-200'
                    }`}
                  />
                </button>
              ))}
            </div>
            <input
              type="text"
              value={comments}
              onChange={(e) => setComments(e.target.value)}
              placeholder="Optional comment about clarity or ease of use..."
              className="dv-input flex-1 text-xs"
            />
            <button type="submit" className="dv-btn-outline text-xs shrink-0">
              Submit Feedback
            </button>
          </form>
        )}
      </section>
    </div>
  );
};
