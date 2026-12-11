import React, { useState } from 'react';
import { ArrowRight, HeartPulse, Loader2, MapPin } from 'lucide-react';
import { useApp } from '../context/AppContext';
import { updateProfile } from '../services/backendApi';

export const ProfileOnboardingPage: React.FC = () => {
  const { user, refreshUser, setView, logout } = useApp();

  const [age, setAge] = useState<string>(user?.profile.age ? String(user.profile.age) : '');
  const [dob, setDob] = useState<string>(user?.profile.date_of_birth || '');
  const [locality, setLocality] = useState<string>(user?.profile.locality || '');
  const [city, setCity] = useState<string>(user?.profile.city || '');
  const [stateName, setStateName] = useState<string>(user?.profile.state || '');
  const [pinCode, setPinCode] = useState<string>(user?.profile.pin_code || '');
  const [allergies, setAllergies] = useState<string>(user?.profile.allergies || '');

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (!age && !dob) {
      setError('Please enter either your age or date of birth.');
      return;
    }
    setLoading(true);
    try {
      await updateProfile({
        age: age ? Number(age) : null,
        date_of_birth: dob || null,
        locality: locality.trim(),
        city: city.trim(),
        state: stateName.trim(),
        pin_code: pinCode.trim(),
        allergies: allergies.trim(),
      });
      await refreshUser();
      setView('first-assessment');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to save profile details.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-warm-50 py-10 px-4 sm:px-6 flex flex-col justify-center">
      <div className="max-w-xl w-full mx-auto space-y-5">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="h-9 w-9 rounded-xl bg-sage-500 text-white flex items-center justify-center">
              <HeartPulse className="h-5 w-5" />
            </div>
            <span className="font-semibold text-charcoal-900">DermaVision</span>
          </div>
          <button
            type="button"
            onClick={logout}
            className="text-xs font-medium text-charcoal-500 hover:underline"
          >
            Sign Out
          </button>
        </div>

        <form onSubmit={handleSubmit} className="dv-card p-6 sm:p-8 space-y-5">
          <div>
            <span className="text-xs font-semibold uppercase tracking-wider text-sage-700">
              Step 2 of 3 · Personal Details
            </span>
            <h1 className="mt-1 text-xl font-semibold text-charcoal-900">
              Complete Your Health & Location Profile
            </h1>
            <p className="mt-1 text-xs sm:text-sm text-charcoal-500">
              Your location helps tailor nearby dermatologist and hospital searches, while your
              details populate your clinical PDF reports securely.
            </p>
          </div>

          {error && (
            <div className="rounded-xl border border-red-200 bg-red-50 px-3.5 py-2.5 text-xs text-red-800">
              {error}
            </div>
          )}

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium text-charcoal-700 mb-1">Age</label>
              <input
                type="number"
                min={1}
                max={120}
                value={age}
                onChange={(e) => setAge(e.target.value)}
                placeholder="e.g., 28"
                className="dv-input"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-charcoal-700 mb-1">
                Date of Birth (Optional if Age entered)
              </label>
              <input
                type="date"
                value={dob}
                onChange={(e) => setDob(e.target.value)}
                className="dv-input"
              />
            </div>
          </div>

          <div className="pt-2 border-t border-warm-200 space-y-3">
            <h2 className="text-xs font-semibold uppercase tracking-wider text-tealcare-700 flex items-center gap-1.5">
              <MapPin className="h-3.5 w-3.5" /> Residential Location (For Nearby Doctors)
            </h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-medium text-charcoal-700 mb-1">
                  Area / Locality *
                </label>
                <input
                  type="text"
                  required
                  value={locality}
                  onChange={(e) => setLocality(e.target.value)}
                  placeholder="e.g., Indiranagar"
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
                  placeholder="e.g., Bengaluru"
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
                  placeholder="e.g., Karnataka"
                  className="dv-input"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-charcoal-700 mb-1">
                  PIN Code *
                </label>
                <input
                  type="text"
                  required
                  value={pinCode}
                  onChange={(e) => setPinCode(e.target.value)}
                  placeholder="e.g., 560038"
                  className="dv-input"
                />
              </div>
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium text-charcoal-700 mb-1">
              Known Skin Allergies / Sensitivities (Optional)
            </label>
            <input
              type="text"
              value={allergies}
              onChange={(e) => setAllergies(e.target.value)}
              placeholder="e.g., Fragrance, nickel, latex, or None"
              className="dv-input"
            />
          </div>

          <button type="submit" disabled={loading} className="w-full dv-btn-primary py-3">
            {loading ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <>
                Save & Continue to First Skin Assessment <ArrowRight className="h-4 w-4" />
              </>
            )}
          </button>
        </form>
      </div>
    </div>
  );
};
