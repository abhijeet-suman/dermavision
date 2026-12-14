import React, { useEffect, useMemo, useState } from 'react';
import {
  AlertTriangle,
  Bandage,
  Calendar,
  Columns2,
  Eye,
  History,
  Info,
  Loader2,
  Plus,
  Trash2,
  Upload,
} from 'lucide-react';
import { useApp } from '../context/AppContext';
import { BodyDiagram, BODY_REGIONS } from '../components/BodyDiagram';
import { AuthImage } from '../components/AuthImage';
import { MedicalDisclaimer } from '../components/MedicalDisclaimer';
import {
  addWoundEntry,
  createWound,
  deleteWound,
  deleteWoundEntry,
  fetchWounds,
} from '../services/backendApi';
import { BodySide, WoundRecord } from '../types/dermavision';

const WOUND_TYPES = [
  'Abrasions',
  'Bruises',
  'Burns',
  'Cut',
  'Surgical Wounds',
  'Diabetic Wounds',
  'Pressure Wounds',
  'Venous Wounds',
  'Laceration',
  'Other',
];

export function getWoundProgressStatus(images: WoundRecord['images']): string {
  if (images.length < 2) {
    return 'Not enough reliable measurements to determine wound progress.';
  }
  const prev = images[images.length - 2]?.measurement;
  const curr = images[images.length - 1]?.measurement;

  const isReliable = (m?: WoundRecord['images'][number]['measurement']) =>
    Boolean(
      m &&
        m.segmentation_model_status === 'segmented' &&
        m.is_calibrated === true &&
        typeof m.area_cm2 === 'number' &&
        Number.isFinite(m.area_cm2) &&
        m.area_cm2 > 0,
    );

  if (!isReliable(prev) || !isReliable(curr)) {
    return 'Not enough reliable measurements to determine wound progress.';
  }

  const previousArea = prev!.area_cm2 as number;
  const currentArea = curr!.area_cm2 as number;
  const delta = currentArea - previousArea;
  const tolerance = Math.max(previousArea * 0.05, 0.1);

  if (delta < -tolerance) {
    return 'Your wound appears to be healing.';
  }
  if (delta > tolerance) {
    return 'Your wound appears to be worsening.';
  }
  return 'Your wound appears stable.';
}

export const WoundTracking: React.FC = () => {
  const { selectedWoundId, setSelectedWoundId } = useApp();

  const [wounds, setWounds] = useState<WoundRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [bodySide, setBodySide] = useState<BodySide>('front');
  const [selectedRegionId, setSelectedRegionId] = useState<string>('front-left-forearm');

  // New Wound Form
  const [showNewForm, setShowNewForm] = useState(false);
  const [newTitle, setNewTitle] = useState('');
  const [newType, setNewType] = useState(WOUND_TYPES[0]);
  const [newDate, setNewDate] = useState(new Date().toISOString().slice(0, 10));
  const [newNotes, setNewNotes] = useState('');
  const [newPain, setNewPain] = useState(false);
  const [newRedness, setNewRedness] = useState(false);
  const [newSwelling, setNewSwelling] = useState(false);
  const [newDischarge, setNewDischarge] = useState(false);
  const [newPxPerCm, setNewPxPerCm] = useState('');
  const [newFile, setNewFile] = useState<File | null>(null);
  const [saving, setSaving] = useState(false);

  // Follow-up Form
  const [showFollowUp, setShowFollowUp] = useState(false);
  const [fuDate, setFuDate] = useState(new Date().toISOString().slice(0, 10));
  const [fuNotes, setFuNotes] = useState('');
  const [fuStatus, setFuStatus] = useState('Active Monitoring');
  const [fuPain, setFuPain] = useState(false);
  const [fuRedness, setFuRedness] = useState(false);
  const [fuSwelling, setFuSwelling] = useState(false);
  const [fuDischarge, setFuDischarge] = useState(false);
  const [fuPxPerCm, setFuPxPerCm] = useState('');
  const [fuFile, setFuFile] = useState<File | null>(null);

  // Side-by-side & Overlay Toggle
  const [leftIdx, setLeftIdx] = useState(0);
  const [rightIdx, setRightIdx] = useState(1);
  const [confirmDeleteWoundId, setConfirmDeleteWoundId] = useState<number | null>(null);
  const [confirmDeletePhoto, setConfirmDeletePhoto] = useState<{
    woundId: number;
    imageId: number;
  } | null>(null);
  const [deleting, setDeleting] = useState(false);
  const [showOverlay, setShowOverlay] = useState(false);

  const loadWounds = async () => {
    setLoading(true);
    try {
      const list = await fetchWounds();
      setWounds(list);
      if (list.length > 0 && (!selectedWoundId || !list.some((w) => w.id === selectedWoundId))) {
        setSelectedWoundId(list[0].id);
        setRightIdx(Math.max(0, list[0].images.length - 1));
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load wound records.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadWounds();
  }, []);

  const activeWound = useMemo(
    () => wounds.find((w) => w.id === selectedWoundId) || wounds[0] || null,
    [wounds, selectedWoundId]
  );

  const handleCreateWound = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newTitle.trim() || !newFile) return;
    setSaving(true);
    setError(null);
    try {
      const region = BODY_REGIONS.find((r) => r.id === selectedRegionId) || BODY_REGIONS[0];
      const fd = new FormData();
      fd.append('title', newTitle.trim());
      fd.append('wound_type', newType);
      fd.append('body_location', region.label);
      fd.append('captured_date', newDate);
      fd.append('pain_reported', String(newPain));
      fd.append('redness_reported', String(newRedness));
      fd.append('swelling_reported', String(newSwelling));
      fd.append('discharge_reported', String(newDischarge));
      if (newNotes.trim()) fd.append('notes', newNotes.trim());
      if (newPxPerCm.trim()) fd.append('pixels_per_cm', newPxPerCm.trim());
      fd.append('file', newFile);

      const created = await createWound(fd);
      await loadWounds();
      setSelectedWoundId(created.id);
      setShowNewForm(false);
      setNewTitle('');
      setNewNotes('');
      setNewFile(null);
      setNewPxPerCm('');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not save wound record.');
    } finally {
      setSaving(false);
    }
  };

  const handleAddFollowUp = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeWound || !fuFile) return;
    setSaving(true);
    setError(null);
    try {
      const fd = new FormData();
      fd.append('captured_date', fuDate);
      fd.append('status_update', fuStatus);
      fd.append('pain_reported', String(fuPain));
      fd.append('redness_reported', String(fuRedness));
      fd.append('swelling_reported', String(fuSwelling));
      fd.append('discharge_reported', String(fuDischarge));
      if (fuNotes.trim()) fd.append('notes', fuNotes.trim());
      if (fuPxPerCm.trim()) fd.append('pixels_per_cm', fuPxPerCm.trim());
      fd.append('file', fuFile);

      const updated = await addWoundEntry(activeWound.id, fd);
      await loadWounds();
      setSelectedWoundId(updated.id);
      setLeftIdx(Math.max(0, updated.images.length - 2));
      setRightIdx(Math.max(0, updated.images.length - 1));
      setShowFollowUp(false);
      setFuNotes('');
      setFuFile(null);
      setFuPxPerCm('');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to upload follow-up.');
    } finally {
      setSaving(false);
    }
  };

  const handleDeleteWound = (id: number) => {
    setConfirmDeleteWoundId(id);
  };

  const confirmDeleteWoundAction = async () => {
    if (confirmDeleteWoundId === null || deleting) return;
    setDeleting(true);
    setError(null);
    try {
      await deleteWound(confirmDeleteWoundId);
      setConfirmDeleteWoundId(null);
      await loadWounds();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Delete failed.');
    } finally {
      setDeleting(false);
    }
  };

  const confirmDeletePhotoAction = async () => {
    if (!confirmDeletePhoto || deleting) return;
    setDeleting(true);
    setError(null);
    try {
      const updated = await deleteWoundEntry(
        confirmDeletePhoto.woundId,
        confirmDeletePhoto.imageId,
      );
      setConfirmDeletePhoto(null);
      await loadWounds();
      const remainingCount = updated.images.length;
      if (remainingCount <= 1) {
        setLeftIdx(0);
        setRightIdx(0);
      } else {
        setLeftIdx((prev) => Math.min(prev, remainingCount - 1));
        setRightIdx((prev) => Math.min(prev, remainingCount - 1));
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not delete photograph.');
    } finally {
      setDeleting(false);
    }
  };

  const images = activeWound?.images ?? [];
  const prevImg = images.length >= 2 ? images[Math.min(leftIdx, images.length - 1)] : images[0];
  const currImg =
    images.length >= 2 ? images[Math.min(rightIdx, images.length - 1)] : images[images.length - 1];

  const hasUrgentWoundSymptoms = images.some(
    (im) => im.redness_reported && im.swelling_reported && im.discharge_reported
  );

  if (loading) {
    return (
      <div className="dv-card p-12 text-center space-y-3">
        <Loader2 className="h-8 w-8 text-sage-500 animate-spin mx-auto" />
        <p className="text-sm text-charcoal-600">Loading your wound records...</p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <MedicalDisclaimer
        compact
        message="Wound tracking documents photographs and symptoms over time. It does NOT automatically determine healing or infection. Seek urgent care for spreading redness, warmth, pus, foul odor, or fever."
      />

      {error && (
        <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-xs text-red-800">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Left: Anatomical Selector & Saved Wounds */}
        <section className="dv-card p-5 space-y-5 lg:col-span-4">
          <BodyDiagram
            side={bodySide}
            onSideChange={setBodySide}
            selectedRegionId={selectedRegionId}
            onSelectRegion={(reg) => setSelectedRegionId(reg.id)}
            wounds={wounds}
          />

          <button
            type="button"
            onClick={() => setShowNewForm((v) => !v)}
            className="w-full dv-btn-primary"
          >
            <Plus className="h-4 w-4" /> Register New Wound
          </button>

          <div className="pt-2 border-t border-warm-200 space-y-2.5">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-charcoal-500">
              Your Wound Records ({wounds.length})
            </h3>
            {wounds.length === 0 ? (
              <p className="text-xs text-charcoal-500">
                No wound records yet. Register a new wound to store a baseline image.
              </p>
            ) : (
              wounds.map((w) => {
                const selected = activeWound?.id === w.id;
                return (
                  <button
                    key={w.id}
                    type="button"
                    onClick={() => {
                      setSelectedWoundId(w.id);
                      setLeftIdx(0);
                      setRightIdx(Math.max(0, w.images.length - 1));
                    }}
                    className={`w-full text-left rounded-xl border p-3 transition-colors ${
                      selected
                        ? 'bg-sage-50 border-sage-300'
                        : 'bg-white border-warm-200 hover:bg-warm-50'
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-sm font-semibold text-charcoal-900 truncate">
                        {w.title}
                      </span>
                      <span className="text-[10px] font-mono text-sage-700 bg-sage-50 border border-sage-200 rounded px-1.5 py-0.5">
                        {w.wound_uid}
                      </span>
                    </div>
                    <p className="text-xs text-charcoal-500 mt-0.5">{w.body_location}</p>
                    <p className="text-[11px] text-charcoal-400 mt-1">
                      {w.wound_type} · {w.images.length} photo(s)
                    </p>
                  </button>
                );
              })
            )}
          </div>
        </section>

        {/* Right: New Form / Active Wound Detail */}
        <section className="lg:col-span-8 space-y-6">
          {showNewForm && (
            <form onSubmit={handleCreateWound} className="dv-card p-6 space-y-4">
              <div className="flex items-center justify-between border-b border-warm-200 pb-3">
                <h3 className="text-base font-semibold text-charcoal-900">
                  Register New Wound (Baseline Entry)
                </h3>
                <span className="text-xs font-medium text-sage-700 bg-sage-50 border border-sage-200 rounded-full px-3 py-1">
                  {BODY_REGIONS.find((r) => r.id === selectedRegionId)?.label}
                </span>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-medium text-charcoal-700 mb-1">
                    Wound Title *
                  </label>
                  <input
                    type="text"
                    required
                    value={newTitle}
                    onChange={(e) => setNewTitle(e.target.value)}
                    placeholder="e.g., Left Forearm Scrape"
                    className="dv-input"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-charcoal-700 mb-1">
                    Wound Type
                  </label>
                  <select
                    value={newType}
                    onChange={(e) => setNewType(e.target.value)}
                    className="dv-input"
                  >
                    {WOUND_TYPES.map((wt) => (
                      <option key={wt} value={wt}>
                        {wt}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-medium text-charcoal-700 mb-1">
                    Baseline Date *
                  </label>
                  <input
                    type="date"
                    required
                    value={newDate}
                    onChange={(e) => setNewDate(e.target.value)}
                    className="dv-input"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-charcoal-700 mb-1">
                    Calibration Scale (Optional px/cm)
                  </label>
                  <input
                    type="number"
                    step="0.1"
                    min="1"
                    value={newPxPerCm}
                    onChange={(e) => setNewPxPerCm(e.target.value)}
                    placeholder="e.g., 45.0 (only if ruler used)"
                    className="dv-input"
                  />
                </div>
              </div>

              <div className="flex flex-wrap gap-3 text-xs">
                {([
                  ['Pain', newPain, setNewPain],
                  ['Redness', newRedness, setNewRedness],
                  ['Swelling', newSwelling, setNewSwelling],
                  ['Discharge', newDischarge, setNewDischarge],
                ] as Array<[string, boolean, React.Dispatch<React.SetStateAction<boolean>>]>).map(
                  ([label, val, setter]) => (
                    <label
                      key={label}
                      className="inline-flex items-center gap-1.5 rounded-lg border border-warm-200 px-3 py-1.5 cursor-pointer"
                    >
                      <input
                        type="checkbox"
                        checked={val}
                        onChange={(e) => setter(e.target.checked)}
                      />
                      <span>{label}</span>
                    </label>
                  )
                )}
              </div>

              <div>
                <label className="dv-btn-secondary text-xs cursor-pointer">
                  <Upload className="h-3.5 w-3.5" />
                  {newFile ? `Selected: ${newFile.name}` : 'Upload Baseline Wound Image *'}
                  <input
                    type="file"
                    accept="image/jpeg,image/png,image/webp"
                    className="hidden"
                    onChange={(e) => setNewFile(e.target.files?.[0] || null)}
                  />
                </label>
              </div>

              <textarea
                rows={2}
                value={newNotes}
                onChange={(e) => setNewNotes(e.target.value)}
                placeholder="Baseline wound notes..."
                className="dv-input"
              />

              <div className="flex justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setShowNewForm(false)}
                  className="dv-btn-outline text-xs"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={saving || !newFile || !newTitle.trim()}
                  className="dv-btn-primary text-xs"
                >
                  {saving ? 'Saving...' : 'Save Baseline Wound'}
                </button>
              </div>
            </form>
          )}

          {!activeWound ? (
            <div className="dv-card p-10 text-center space-y-2">
              <Bandage className="h-9 w-9 text-charcoal-400 mx-auto" />
              <h3 className="text-base font-semibold text-charcoal-900">No Wound Selected</h3>
              <p className="text-xs text-charcoal-500">
                Select a body region and click Register New Wound to save your baseline image and
                start chronological tracking.
              </p>
            </div>
          ) : (
            <>
              <div className="dv-card p-6 space-y-5">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <h2 className="text-lg font-semibold text-charcoal-900">
                        {activeWound.title}
                      </h2>
                      <span className="rounded-full bg-sage-50 border border-sage-200 px-2.5 py-0.5 text-xs font-medium text-sage-700">
                        {activeWound.wound_uid}
                      </span>
                      <span className="rounded-full bg-tealcare-50 border border-tealcare-200 px-2.5 py-0.5 text-xs font-medium text-tealcare-700">
                        {activeWound.status}
                      </span>
                    </div>
                    <p className="text-xs text-charcoal-500 mt-1">
                      {activeWound.body_location} · {activeWound.wound_type}
                    </p>
                    <p className="text-xs font-medium text-charcoal-700 mt-1">
                      {getWoundProgressStatus(images)}
                    </p>
                  </div>

                  <div className="flex flex-wrap gap-2">
                    <button
                      type="button"
                      onClick={() => setShowFollowUp((v) => !v)}
                      className="dv-btn-secondary text-xs py-2 px-3"
                    >
                      <Plus className="h-3.5 w-3.5" /> Add Follow-Up
                    </button>
                    <button
                      type="button"
                      onClick={() => handleDeleteWound(activeWound.id)}
                      className="inline-flex items-center gap-1 rounded-xl border border-red-200 bg-red-50 px-3 py-2 text-xs font-medium text-red-700 hover:bg-red-100"
                    >
                      <Trash2 className="h-3.5 w-3.5" /> Delete
                    </button>
                  </div>
                </div>

                {hasUrgentWoundSymptoms && (
                  <div className="rounded-xl border border-amber-200 bg-amber-50 p-3.5 text-xs text-amber-950 flex items-start gap-2.5">
                    <AlertTriangle className="h-4 w-4 text-amber-700 shrink-0 mt-0.5" />
                    <span>
                      Concerning symptoms (redness, swelling, and discharge) were logged for this
                      wound. Please arrange prompt clinical evaluation by a doctor or wound-care
                      clinic.
                    </span>
                  </div>
                )}

                {showFollowUp && (
                  <form
                    onSubmit={handleAddFollowUp}
                    className="rounded-xl border border-sage-200 bg-sage-50/40 p-4 space-y-3"
                  >
                    <h4 className="text-sm font-semibold text-charcoal-900">
                      Upload Follow-Up Wound Photo
                    </h4>
                    <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                      <div>
                        <label className="block text-xs font-medium text-charcoal-700 mb-1">
                          Date *
                        </label>
                        <input
                          type="date"
                          required
                          value={fuDate}
                          onChange={(e) => setFuDate(e.target.value)}
                          className="dv-input"
                        />
                      </div>
                      <div>
                        <label className="block text-xs font-medium text-charcoal-700 mb-1">
                          Status
                        </label>
                        <select
                          value={fuStatus}
                          onChange={(e) => setFuStatus(e.target.value)}
                          className="dv-input"
                        >
                          <option value="Active Monitoring">Active Monitoring</option>
                          <option value="Follow-up Needed">Follow-up Needed</option>
                          <option value="Resolved">Resolved</option>
                        </select>
                      </div>
                      <div>
                        <label className="block text-xs font-medium text-charcoal-700 mb-1">
                          Scale (px/cm opt.)
                        </label>
                        <input
                          type="number"
                          step="0.1"
                          value={fuPxPerCm}
                          onChange={(e) => setFuPxPerCm(e.target.value)}
                          className="dv-input"
                        />
                      </div>
                    </div>

                    <div className="flex flex-wrap gap-3 text-xs">
                      {([
                        ['Pain', fuPain, setFuPain],
                        ['Redness', fuRedness, setFuRedness],
                        ['Swelling', fuSwelling, setFuSwelling],
                        ['Discharge', fuDischarge, setFuDischarge],
                      ] as Array<[string, boolean, React.Dispatch<React.SetStateAction<boolean>>]>).map(
                        ([label, val, setter]) => (
                          <label key={label} className="inline-flex items-center gap-1.5">
                            <input
                              type="checkbox"
                              checked={val}
                              onChange={(e) => setter(e.target.checked)}
                            />
                            <span>{label}</span>
                          </label>
                        )
                      )}
                    </div>

                    <label className="dv-btn-outline text-xs cursor-pointer">
                      <Upload className="h-3.5 w-3.5" />
                      {fuFile ? `Selected: ${fuFile.name}` : 'Choose Follow-up Photo *'}
                      <input
                        type="file"
                        accept="image/jpeg,image/png,image/webp"
                        className="hidden"
                        onChange={(e) => setFuFile(e.target.files?.[0] || null)}
                      />
                    </label>

                    <textarea
                      rows={2}
                      value={fuNotes}
                      onChange={(e) => setFuNotes(e.target.value)}
                      placeholder="Follow-up notes..."
                      className="dv-input"
                    />

                    <div className="flex justify-end gap-2">
                      <button
                        type="button"
                        onClick={() => setShowFollowUp(false)}
                        className="dv-btn-outline text-xs"
                      >
                        Cancel
                      </button>
                      <button
                        type="submit"
                        disabled={saving || !fuFile}
                        className="dv-btn-primary text-xs"
                      >
                        {saving ? 'Uploading...' : 'Save Follow-Up'}
                      </button>
                    </div>
                  </form>
                )}

                {/* Side-by-Side Previous vs Current + Segmentation Overlay Toggle */}
                <div className="pt-3 border-t border-warm-200 space-y-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <h3 className="text-sm font-semibold text-charcoal-900 flex items-center gap-2">
                      <Columns2 className="h-4 w-4 text-tealcare-600" />
                      Side-by-Side Comparison
                    </h3>
                    <button
                      type="button"
                      onClick={() => setShowOverlay((v) => !v)}
                      className={`rounded-xl px-3 py-1.5 text-xs font-medium border inline-flex items-center gap-1.5 ${
                        showOverlay
                          ? 'bg-tealcare-50 border-tealcare-200 text-tealcare-700'
                          : 'bg-white border-warm-200 text-charcoal-700'
                      }`}
                    >
                      <Eye className="h-3.5 w-3.5" />
                      {showOverlay ? 'Showing Wound Overlay (If Available)' : 'Show Segmentation Overlay'}
                    </button>
                  </div>

                  {images.length < 2 ? (
                    <div className="rounded-xl border border-dashed border-warm-200 bg-warm-50 p-4 text-xs text-charcoal-500">
                      Add at least one follow-up photo to compare previous vs current images side by
                      side.
                    </div>
                  ) : (
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                      {[
                        { label: 'Previous', idx: leftIdx, setIdx: setLeftIdx, img: prevImg },
                        { label: 'Current', idx: rightIdx, setIdx: setRightIdx, img: currImg },
                      ].map((panel, pIdx) => (
                        <div
                          key={pIdx}
                          className="rounded-xl border border-warm-200 bg-warm-50/50 p-3.5 space-y-2"
                        >
                          <div className="flex items-center justify-between">
                            <span className="text-xs font-semibold text-charcoal-700">
                              {panel.label}
                            </span>
                            <select
                              value={Math.min(panel.idx, images.length - 1)}
                              onChange={(e) => panel.setIdx(Number(e.target.value))}
                              className="rounded-lg border border-warm-200 bg-white px-2 py-1 text-xs"
                            >
                              {images.map((im, i) => (
                                <option key={im.id} value={i}>
                                  {im.captured_date} {im.is_baseline ? '(Baseline)' : `(#${i + 1})`}
                                </option>
                              ))}
                            </select>
                          </div>

                          <AuthImage
                            srcPath={
                              showOverlay && panel.img.overlay_url
                                ? panel.img.overlay_url
                                : panel.img.image_url
                            }
                            alt={panel.label}
                            className="w-full h-48 object-cover rounded-lg border border-warm-200 bg-white"
                          />
                          <p className="text-xs text-charcoal-700">{panel.img.notes || 'No notes'}</p>
                          {panel.img.measurement && (
                            <div className="space-y-1.5">
                              <p className="text-[11px] text-charcoal-500 flex items-start gap-1">
                                <Info className="h-3.5 w-3.5 text-sage-600 shrink-0 mt-0.5" />
                                <span>
                                  {panel.img.measurement.segmentation_model_status === 'segmented'
                                    ? `Mask coverage: ${panel.img.measurement.mask_coverage_pct}%${
                                        panel.img.measurement.area_cm2 !== null
                                          ? ` · Area: ${panel.img.measurement.area_cm2} cm²`
                                          : ' (Un-calibrated pixel measurement)'
                                      }`
                                    : panel.img.measurement.calibration_note}
                                </span>
                              </p>
                              {panel.img.measurement.tissue_breakdown &&
                                panel.img.measurement.tissue_breakdown.length > 0 && (
                                  <div className="flex flex-wrap gap-1.5">
                                    {panel.img.measurement.tissue_breakdown.map((tb) => (
                                      <span
                                        key={tb.class_id}
                                        className="inline-flex items-center gap-1 rounded-full border border-warm-200 bg-white px-2 py-0.5 text-[10px] font-medium text-charcoal-700"
                                      >
                                        <span
                                          className="h-2 w-2 rounded-full shrink-0"
                                          style={{ backgroundColor: tb.hex }}
                                        />
                                        {tb.name}: {tb.pct_of_image}%
                                      </span>
                                    ))}
                                  </div>
                                )}
                            </div>
                          )}
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>

              {/* Chronological Progress Timeline */}
              <div className="dv-card p-6">
                <h3 className="text-sm font-semibold text-charcoal-900 flex items-center gap-2 mb-4">
                  <History className="h-4 w-4 text-sage-600" />
                  Chronological Progress Timeline
                </h3>
                <div className="relative pl-5 border-l-2 border-sage-200 space-y-4">
                  {images.map((im, idx) => {
                    const flags = [
                      im.pain_reported && 'Pain',
                      im.redness_reported && 'Redness',
                      im.swelling_reported && 'Swelling',
                      im.discharge_reported && 'Discharge',
                    ].filter(Boolean);
                    return (
                      <div key={im.id} className="relative">
                        <span className="absolute -left-[25px] top-1.5 h-3 w-3 rounded-full bg-sage-500 border-2 border-white" />
                        <div className="rounded-xl border border-warm-200 bg-warm-50/40 p-3.5 flex flex-col sm:flex-row gap-3.5">
                          <AuthImage
                            srcPath={im.image_url}
                            alt={`Wound entry ${idx + 1}`}
                            className="h-20 w-24 rounded-lg object-cover border border-warm-200 shrink-0"
                          />
                          <div className="flex-1 text-xs space-y-1">
                            <div className="flex flex-wrap items-center justify-between gap-2">
                              <span className="font-semibold text-charcoal-900 flex items-center gap-1.5">
                                <Calendar className="h-3.5 w-3.5 text-charcoal-400" />
                                {im.captured_date} {im.is_baseline ? '· Baseline' : `· Entry #${idx + 1}`}
                              </span>
                              <div className="flex items-center gap-2">
                                {flags.length > 0 && (
                                  <span className="rounded-full bg-amber-50 border border-amber-200 px-2.5 py-0.5 text-[11px] font-medium text-amber-800">
                                    Symptoms: {flags.join(', ')}
                                  </span>
                                )}
                                <button
                                  type="button"
                                  onClick={() =>
                                    setConfirmDeletePhoto({
                                      woundId: activeWound.id,
                                      imageId: im.id,
                                    })
                                  }
                                  className="inline-flex items-center gap-1 rounded-lg border border-rose-200 bg-white px-2 py-1 text-[11px] font-medium text-rose-700 hover:bg-rose-50"
                                >
                                  <Trash2 className="h-3 w-3" /> Delete
                                </button>
                              </div>
                            </div>
                            <p className="text-charcoal-700">{im.notes || 'Logged photo observation.'}</p>
                            {im.measurement?.area_cm2 !== null && im.measurement?.area_cm2 !== undefined && (
                              <p className="text-sage-700 font-medium tabular-nums">
                                Calibrated wound area: {im.measurement.area_cm2} cm²
                              </p>
                            )}
                          </div>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            </>
          )}
        </section>
      </div>
      {confirmDeletePhoto && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-charcoal-900/40 p-4">
          <div className="w-full max-w-sm rounded-2xl border border-warm-200 bg-white p-5 shadow-xl space-y-4">
            <h3 className="text-sm font-semibold text-charcoal-900">Delete Photograph</h3>
            <p className="text-xs text-charcoal-700">
              Are you sure you want to delete this photograph?
            </p>
            <div className="flex justify-end gap-2">
              <button
                type="button"
                disabled={deleting}
                onClick={() => setConfirmDeletePhoto(null)}
                className="dv-btn-secondary text-xs"
              >
                Cancel
              </button>
              <button
                type="button"
                disabled={deleting}
                onClick={() => void confirmDeletePhotoAction()}
                className="rounded-xl bg-rose-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-rose-700 disabled:opacity-50"
              >
                {deleting ? 'Deleting...' : 'Delete'}
              </button>
            </div>
          </div>
        </div>
      )}

      {confirmDeleteWoundId !== null && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-charcoal-900/40 p-4">
          <div className="w-full max-w-sm rounded-2xl border border-warm-200 bg-white p-5 shadow-xl space-y-4">
            <h3 className="text-sm font-semibold text-charcoal-900">Delete Wound Record</h3>
            <p className="text-xs text-charcoal-700">
              Are you sure you want to delete this entire wound record and all its photographs?
            </p>
            <div className="flex justify-end gap-2">
              <button
                type="button"
                disabled={deleting}
                onClick={() => setConfirmDeleteWoundId(null)}
                className="dv-btn-secondary text-xs"
              >
                Cancel
              </button>
              <button
                type="button"
                disabled={deleting}
                onClick={() => void confirmDeleteWoundAction()}
                className="rounded-xl bg-rose-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-rose-700 disabled:opacity-50"
              >
                {deleting ? 'Deleting...' : 'Delete'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
