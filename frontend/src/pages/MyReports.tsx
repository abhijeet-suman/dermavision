import React, { useEffect, useState } from 'react';
import { Download, FileText, Loader2, Plus, Trash2 } from 'lucide-react';
import {
  deleteReport,
  downloadAuthorizedPdf,
  fetchAssessments,
  fetchReports,
  fetchWounds,
  generateBackendReport,
} from '../services/backendApi';
import { PdfReportItem, SkinAssessmentRecord, WoundRecord } from '../types/dermavision';
import { MedicalDisclaimer } from '../components/MedicalDisclaimer';

export const MyReports: React.FC = () => {
  const [reports, setReports] = useState<PdfReportItem[]>([]);
  const [assessments, setAssessments] = useState<SkinAssessmentRecord[]>([]);
  const [wounds, setWounds] = useState<WoundRecord[]>([]);

  const [selectedAssessmentId, setSelectedAssessmentId] = useState<string>('');
  const [selectedWoundId, setSelectedWoundId] = useState<string>('');
  const [customTitle, setCustomTitle] = useState('');

  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  const loadAll = async () => {
    setLoading(true);
    try {
      const [repList, assList, wList] = await Promise.all([
        fetchReports(),
        fetchAssessments(),
        fetchWounds(),
      ]);
      setReports(repList);
      setAssessments(assList);
      setWounds(wList);
      if (assList[0] && !selectedAssessmentId) setSelectedAssessmentId(String(assList[0].id));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    setGenerating(true);
    setStatusMsg(null);
    try {
      const created = await generateBackendReport({
        assessment_id: selectedAssessmentId ? Number(selectedAssessmentId) : undefined,
        wound_id: selectedWoundId ? Number(selectedWoundId) : undefined,
        title: customTitle.trim() || undefined,
      });
      await downloadAuthorizedPdf(created.download_url, `${created.report_uid}_DermaVision_Report.pdf`);
      setStatusMsg(`Generated and downloaded ${created.report_uid}.`);
      setCustomTitle('');
      await loadAll();
    } catch (err) {
      setStatusMsg(err instanceof Error ? err.message : 'PDF generation failed.');
    } finally {
      setGenerating(false);
    }
  };

  const handleDelete = async (id: number) => {
    await deleteReport(id);
    await loadAll();
  };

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
        message="Every generated PDF is informational only and clearly marked as not a confirmed medical diagnosis or prescription."
      />

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        <form onSubmit={handleGenerate} className="dv-card p-6 lg:col-span-5 space-y-4">
          <h2 className="text-base font-semibold text-charcoal-900">
            Generate New Clinical Summary PDF
          </h2>

          <div>
            <label className="block text-xs font-medium text-charcoal-700 mb-1">
              Include Skin Assessment (Optional)
            </label>
            <select
              value={selectedAssessmentId}
              onChange={(e) => setSelectedAssessmentId(e.target.value)}
              className="dv-input"
            >
              <option value="">None</option>
              {assessments.map((a) => (
                <option key={a.id} value={a.id}>
                  #{a.id} · {a.analysis_result?.predicted_condition || a.concern_category} (
                  {new Date(a.created_at).toLocaleDateString()})
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-medium text-charcoal-700 mb-1">
              Include Wound Tracking History (Optional)
            </label>
            <select
              value={selectedWoundId}
              onChange={(e) => setSelectedWoundId(e.target.value)}
              className="dv-input"
            >
              <option value="">None</option>
              {wounds.map((w) => (
                <option key={w.id} value={w.id}>
                  {w.title} ({w.wound_uid} · {w.images.length} entries)
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-medium text-charcoal-700 mb-1">
              Report Title (Optional)
            </label>
            <input
              type="text"
              value={customTitle}
              onChange={(e) => setCustomTitle(e.target.value)}
              placeholder="e.g., Dermatology Visit Summary"
              className="dv-input"
            />
          </div>

          {statusMsg && (
            <p className="text-xs font-medium text-sage-700">{statusMsg}</p>
          )}

          <button type="submit" disabled={generating} className="w-full dv-btn-primary py-2.5">
            {generating ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <>
                <Plus className="h-4 w-4" /> Generate & Download PDF
              </>
            )}
          </button>
        </form>

        <section className="dv-card p-6 lg:col-span-7 space-y-4">
          <h3 className="text-base font-semibold text-charcoal-900">
            Saved PDF Reports ({reports.length})
          </h3>

          {reports.length === 0 ? (
            <div className="rounded-xl border border-dashed border-warm-200 bg-warm-50 p-8 text-center">
              <FileText className="h-7 w-7 text-charcoal-400 mx-auto" />
              <p className="mt-2 text-xs text-charcoal-600">
                No PDF reports saved yet. Generate your first summary on the left.
              </p>
            </div>
          ) : (
            <div className="space-y-3">
              {reports.map((r) => (
                <div
                  key={r.id}
                  className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 rounded-xl border border-warm-200 bg-warm-50/40 p-3.5"
                >
                  <div className="min-w-0">
                    <p className="text-sm font-semibold text-charcoal-900 truncate">{r.title}</p>
                    <p className="text-xs text-charcoal-500">
                      {r.report_uid} · {new Date(r.created_at).toLocaleString()}
                    </p>
                  </div>
                  <div className="flex items-center gap-2 shrink-0">
                    <button
                      type="button"
                      onClick={() =>
                        downloadAuthorizedPdf(r.download_url, `${r.report_uid}_DermaVision_Report.pdf`)
                      }
                      className="dv-btn-secondary text-xs py-1.5 px-3"
                    >
                      <Download className="h-3.5 w-3.5" /> Download PDF
                    </button>
                    <button
                      type="button"
                      onClick={() => handleDelete(r.id)}
                      className="rounded-lg p-1.5 text-charcoal-400 hover:text-red-600 hover:bg-red-50"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </section>
      </div>
    </div>
  );
};
