import React, { useState } from 'react';
import { ArrowLeft, HeartPulse, Loader2, ShieldCheck } from 'lucide-react';
import { useApp } from '../context/AppContext';
import {
  confirmPasswordReset,
  loginUser,
  registerUser,
  requestPasswordReset,
} from '../services/backendApi';

export const AuthPage: React.FC = () => {
  const { view, setView, handleAuthSuccess } = useApp();

  // Register state
  const [fullName, setFullName] = useState('');
  const [phone, setPhone] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [consent, setConsent] = useState(false);

  // Recovery state
  const [resetToken, setResetToken] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [devResetInfo, setDevResetInfo] = useState<string | null>(null);
  const [recoveryStep, setRecoveryStep] = useState<'request' | 'confirm'>('request');

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [infoMsg, setInfoMsg] = useState<string | null>(null);

  const handleSubmitLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const res = await loginUser({ email: email.trim(), password });
      handleAuthSuccess(res.access_token, res.user);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Login failed.');
    } finally {
      setLoading(false);
    }
  };

  const handleSubmitRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (password !== confirmPassword) {
      setError('Passwords do not match.');
      return;
    }
    if (!consent) {
      setError('You must provide informed consent before storing skin photos and health data.');
      return;
    }
    setLoading(true);
    try {
      const res = await registerUser({
        full_name: fullName.trim(),
        phone: phone.trim(),
        email: email.trim(),
        password,
        confirm_password: confirmPassword,
        consent_photo_storage: consent,
      });
      handleAuthSuccess(res.access_token, res.user);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Registration failed.');
    } finally {
      setLoading(false);
    }
  };

  const handleRequestReset = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setInfoMsg(null);
    setLoading(true);
    try {
      const res = await requestPasswordReset(email.trim());
      setInfoMsg(res.message);
      if (res.dev_reset_token) {
        setResetToken(res.dev_reset_token);
        setDevResetInfo(
          `Development mode recovery token issued: ${res.dev_reset_token} (${res.note})`
        );
      }
      setRecoveryStep('confirm');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not initiate password recovery.');
    } finally {
      setLoading(false);
    }
  };

  const handleConfirmReset = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const res = await confirmPasswordReset({
        email: email.trim(),
        token: resetToken.trim(),
        new_password: newPassword,
      });
      setInfoMsg(res.message);
      setView('login');
      setRecoveryStep('request');
      setDevResetInfo(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Reset failed.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-warm-50 flex flex-col justify-center py-10 px-4 sm:px-6">
      <div className="max-w-md w-full mx-auto space-y-6">
        <button
          type="button"
          onClick={() => setView('welcome')}
          className="inline-flex items-center gap-1.5 text-xs font-medium text-charcoal-500 hover:text-charcoal-900"
        >
          <ArrowLeft className="h-3.5 w-3.5" /> Back to DermaVision Home
        </button>

        <div className="dv-card p-6 sm:p-8 space-y-6">
          <div className="flex items-center gap-3">
            <div className="h-10 w-10 rounded-xl bg-sage-500 text-white flex items-center justify-center">
              <HeartPulse className="h-5 w-5" />
            </div>
            <div>
              <h1 className="text-xl font-semibold text-charcoal-900">
                {view === 'register'
                  ? 'Create Your Account'
                  : view === 'forgot-password'
                    ? 'Password Recovery'
                    : 'Sign In to DermaVision'}
              </h1>
              <p className="text-xs text-charcoal-500">Your Skin. Your Care. Your Progress.</p>
            </div>
          </div>

          {error && (
            <div className="rounded-xl border border-red-200 bg-red-50 px-3.5 py-2.5 text-xs text-red-800">
              {error}
            </div>
          )}

          {infoMsg && (
            <div className="rounded-xl border border-sage-200 bg-sage-50 px-3.5 py-2.5 text-xs text-sage-800">
              {infoMsg}
            </div>
          )}

          {devResetInfo && (
            <div className="rounded-xl border border-tealcare-200 bg-tealcare-50 px-3.5 py-2.5 text-xs text-tealcare-700 break-all">
              {devResetInfo}
            </div>
          )}

          {view === 'login' && (
            <form onSubmit={handleSubmitLogin} className="space-y-4">
              <div>
                <label className="block text-xs font-medium text-charcoal-700 mb-1">
                  Email Address
                </label>
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="you@example.com"
                  className="dv-input"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-charcoal-700 mb-1">
                  Password
                </label>
                <input
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Enter your password"
                  className="dv-input"
                />
              </div>

              <div className="flex items-center justify-between text-xs">
                <button
                  type="button"
                  onClick={() => {
                    setError(null);
                    setView('forgot-password');
                  }}
                  className="text-tealcare-600 font-medium hover:underline"
                >
                  Forgot password?
                </button>
              </div>

              <button type="submit" disabled={loading} className="w-full dv-btn-primary py-2.5">
                {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : 'Login'}
              </button>

              <p className="text-center text-xs text-charcoal-500">
                New to DermaVision?{' '}
                <button
                  type="button"
                  onClick={() => {
                    setError(null);
                    setView('register');
                  }}
                  className="text-sage-700 font-semibold hover:underline"
                >
                  Create an account
                </button>
              </p>
            </form>
          )}

          {view === 'register' && (
            <form onSubmit={handleSubmitRegister} className="space-y-3.5">
              <div>
                <label className="block text-xs font-medium text-charcoal-700 mb-1">
                  Full Name *
                </label>
                <input
                  type="text"
                  required
                  minLength={2}
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="Enter your full name"
                  className="dv-input"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-charcoal-700 mb-1">
                  Phone Number *
                </label>
                <input
                  type="tel"
                  required
                  value={phone}
                  onChange={(e) => setPhone(e.target.value)}
                  placeholder="+91 9876543210"
                  className="dv-input"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-charcoal-700 mb-1">
                  Email Address *
                </label>
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="you@example.com"
                  className="dv-input"
                />
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-charcoal-700 mb-1">
                    Password (min 8 chars) *
                  </label>
                  <input
                    type="password"
                    required
                    minLength={8}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    className="dv-input"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-charcoal-700 mb-1">
                    Confirm Password *
                  </label>
                  <input
                    type="password"
                    required
                    minLength={8}
                    value={confirmPassword}
                    onChange={(e) => setConfirmPassword(e.target.value)}
                    className="dv-input"
                  />
                </div>
              </div>

              <label className="flex items-start gap-2.5 rounded-xl border border-sage-200 bg-sage-50/70 p-3 text-xs text-charcoal-700 cursor-pointer">
                <input
                  type="checkbox"
                  checked={consent}
                  onChange={(e) => setConsent(e.target.checked)}
                  className="mt-0.5 rounded border-sage-300 text-sage-600 focus:ring-sage-500"
                />
                <span>
                  <strong className="text-charcoal-900 flex items-center gap-1">
                    <ShieldCheck className="h-3.5 w-3.5 text-sage-600" />
                    Informed Privacy Consent
                  </strong>
                  I consent to DermaVision securely storing my profile details, symptom entries,
                  and skin/wound photographs strictly for my personal health records. My images will
                  not be shared or used for model training without separate permission.
                </span>
              </label>

              <button type="submit" disabled={loading} className="w-full dv-btn-primary py-2.5">
                {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : 'Create Account'}
              </button>

              <p className="text-center text-xs text-charcoal-500">
                Already have an account?{' '}
                <button
                  type="button"
                  onClick={() => {
                    setError(null);
                    setView('login');
                  }}
                  className="text-sage-700 font-semibold hover:underline"
                >
                  Login
                </button>
              </p>
            </form>
          )}

          {view === 'forgot-password' && (
            <>
              {recoveryStep === 'request' ? (
                <form onSubmit={handleRequestReset} className="space-y-4">
                  <p className="text-xs text-charcoal-600">
                    Enter your registered email address to receive a password recovery token.
                  </p>
                  <div>
                    <label className="block text-xs font-medium text-charcoal-700 mb-1">
                      Registered Email
                    </label>
                    <input
                      type="email"
                      required
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                      className="dv-input"
                    />
                  </div>
                  <button type="submit" disabled={loading} className="w-full dv-btn-primary py-2.5">
                    {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : 'Send Recovery Token'}
                  </button>
                </form>
              ) : (
                <form onSubmit={handleConfirmReset} className="space-y-4">
                  <div>
                    <label className="block text-xs font-medium text-charcoal-700 mb-1">
                      Recovery Token
                    </label>
                    <input
                      type="text"
                      required
                      value={resetToken}
                      onChange={(e) => setResetToken(e.target.value)}
                      className="dv-input font-mono text-xs"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-charcoal-700 mb-1">
                      New Password (min 8 chars)
                    </label>
                    <input
                      type="password"
                      required
                      minLength={8}
                      value={newPassword}
                      onChange={(e) => setNewPassword(e.target.value)}
                      className="dv-input"
                    />
                  </div>
                  <button type="submit" disabled={loading} className="w-full dv-btn-primary py-2.5">
                    {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : 'Reset Password'}
                  </button>
                </form>
              )}

              <p className="text-center text-xs text-charcoal-500">
                <button
                  type="button"
                  onClick={() => {
                    setError(null);
                    setView('login');
                  }}
                  className="text-sage-700 font-semibold hover:underline"
                >
                  Return to Login
                </button>
              </p>
            </>
          )}
        </div>
      </div>
    </div>
  );
};
