import React, { useEffect, useState } from 'react';
import {
  Activity,
  CheckCircle2,
  Loader2,
  Save,
  Trash2,
  User,
} from 'lucide-react';
import { useApp } from '../context/AppContext';
import {
  deleteAccount,
  fetchSystemHealth,
  updateProfile,
} from '../services/backendApi';

export const ProfileSettings: React.FC = () => {
  const { user, refreshUser, logout } = useApp();

  const [fullName, setFullName] = useState(user?.full_name || '');
  const [age, setAge] = useState(user?.profile.age ? String(user.profile.age) : '');
  const [dob, setDob] = useState(user?.profile.date_of_birth || '');
  const [locality, setLocality] = useState(user?.profile.locality || '');
  const [city, setCity] = useState(user?.profile.city || '');
  const [stateName, setStateName] = useState(user?.profile.state || '');
  const [pinCode, setPinCode] = useState(user?.profile.pin_code || '');
  const [allergies, setAllergies] = useState(user?.profile.allergies || '');
  const [skinNotes, setSkinNotes] = useState(user?.profile.skin_notes || '');

  const [saving, setSaving] = useState(false);
  const [toast, setToast] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [health, setHealth] = useState<Awaited<ReturnType<typeof fetchSystemHealth>> | null>(null);
  const [confirmDelete, setConfirmDelete] = useState(false);

  useEffect(() => {
    fetchSystemHealth().then(setHealth).catch(() => setHealth(null));
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    setToast(null);
    try {
      await updateProfile({
        full_name: fullName.trim(),
        age: age ? Number(age) : null,
        date_of_birth: dob || null,
        locality: locality.trim(),
        city: city.trim(),
        state: stateName.trim(),
        pin_code: pinCode.trim(),
        allergies: allergies.trim(),
        skin_notes: skinNotes.trim(),
      });
      await refreshUser();
      setToast('Profile updated in database.');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Save failed.');
    } finally {
      setSaving(false);
    }
  };

  const handleDeleteAccount = async () => {
    try {
      await deleteAccount();
      await logout();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not delete account.');
    }
  };

  return (
    <div className="space-y-6 max-w-4xl">
      {toast && (
        <div className="rounded-xl border border-sage-200 bg-sage-50 px-4 py-3 text-xs text-sage-800 flex items-center gap-2">
          <CheckCircle2 className="h-4 w-4 text-sage-600" />
          <span>{toast}</span>
        </div>
      )}
      {error && (
        <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-xs text-red-800">
          {error}
        </div>
      )}

      <form onSubmit={handleSave} className="dv-card p-6 space-y-4">
        <div className="flex items-center gap-2.5 border-b border-warm-200 pb-3">
          <User className="h-5 w-5 text-sage-600" />
          <div>
            <h2 className="text-base font-semibold text-charcoal-900">
              Personal Profile & Location
            </h2>
            <p className="text-xs text-charcoal-500">
              {user?.email} · {user?.phone}
            </p>
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-medium text-charcoal-700 mb-1">Full Name</label>
            <input
              type="text"
              required
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              className="dv-input"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-charcoal-700 mb-1">Age</label>
            <input
              type="number"
              min={1}
              max={120}
              value={age}
              onChange={(e) => setAge(e.target.value)}
              className="dv-input"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-charcoal-700 mb-1">
              Date of Birth
            </label>
            <input
              type="date"
              value={dob}
              onChange={(e) => setDob(e.target.value)}
              className="dv-input"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-charcoal-700 mb-1">
              Area / Locality *
            </label>
            <input
              type="text"
              required
              value={locality}
              onChange={(e) => setLocality(e.target.value)}
              className="dv-input"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-charcoal-700 mb-1">City *</label>
            <input
              type="text"
              required
              value={city}
              onChange={(e) => setCity(e.target.value)}
              className="dv-input"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-charcoal-700 mb-1">State *</label>
            <input
              type="text"
              required
              value={stateName}
              onChange={(e) => setStateName(e.target.value)}
              className="dv-input"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-charcoal-700 mb-1">PIN Code *</label>
            <input
              type="text"
              required
              value={pinCode}
              onChange={(e) => setPinCode(e.target.value)}
              className="dv-input"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-charcoal-700 mb-1">Allergies</label>
            <input
              type="text"
              value={allergies}
              onChange={(e) => setAllergies(e.target.value)}
              className="dv-input"
            />
          </div>
        </div>

        <div>
          <label className="block text-xs font-medium text-charcoal-700 mb-1">
            General Skin History Notes
          </label>
          <textarea
            rows={2}
            value={skinNotes}
            onChange={(e) => setSkinNotes(e.target.value)}
            className="dv-input"
          />
        </div>

        <div className="flex justify-end">
          <button type="submit" disabled={saving} className="dv-btn-primary text-xs">
            {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />}
            Save Profile Changes
          </button>
        </div>
      </form>

      {/* Backend Model & Service Diagnostics */}
      <section className="dv-card p-6 space-y-3">
        <h3 className="text-base font-semibold text-charcoal-900 flex items-center gap-2">
          <Activity className="h-4 w-4 text-tealcare-600" />
          Backend AI & Service Status
        </h3>
        {!health ? (
          <p className="text-xs text-charcoal-500">Checking backend health...</p>
        ) : (
          <div className="space-y-2 text-xs text-charcoal-700">
            <p>
              <strong>Skin Classification Model:</strong>{' '}
              {health.skin_classifier.loaded
                ? `${health.skin_classifier.model_name} loaded (${health.skin_classifier.classes_count} classes on ${health.skin_classifier.device})`
                : `Not loaded — ${health.skin_classifier.error}`}
            </p>
            <p>
              <strong>Wound Segmentation Model:</strong>{' '}
              {health.wound_segmentation.loaded
                ? `${health.wound_segmentation.model_name || 'UNet-MiT-B3'} loaded on ${health.wound_segmentation.device}`
                : `Not loaded — ${health.wound_segmentation.error}`}
            </p>
            <p>
              <strong>Maps / Clinic Directory Provider:</strong> {health.maps_provider}
            </p>
          </div>
        )}
      </section>

      {/* Privacy & Data Deletion */}
      <section className="dv-card p-6 border-red-200 space-y-3">
        <h3 className="text-base font-semibold text-red-900">Privacy & Account Data Control</h3>
        <p className="text-xs text-charcoal-600">
          You may permanently delete your DermaVision account along with all uploaded skin images,
          wound logs, symptom records, and PDF reports.
        </p>
        {!confirmDelete ? (
          <button
            type="button"
            onClick={() => setConfirmDelete(true)}
            className="inline-flex items-center gap-1.5 rounded-xl border border-red-200 bg-red-50 px-3.5 py-2 text-xs font-medium text-red-700 hover:bg-red-100"
          >
            <Trash2 className="h-3.5 w-3.5" /> Delete My Account & All Stored Data
          </button>
        ) : (
          <div className="flex flex-wrap items-center gap-3">
            <button
              type="button"
              onClick={handleDeleteAccount}
              className="rounded-xl bg-red-700 px-4 py-2 text-xs font-medium text-white hover:bg-red-800"
            >
              Confirm Permanent Deletion
            </button>
            <button
              type="button"
              onClick={() => setConfirmDelete(false)}
              className="dv-btn-outline text-xs py-2 px-3"
            >
              Cancel
            </button>
          </div>
        )}
      </section>
    </div>
  );
};
