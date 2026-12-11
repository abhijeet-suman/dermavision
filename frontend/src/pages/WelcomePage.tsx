import React from 'react';
import {
  ArrowRight,
  Bandage,
  ClipboardCheck,
  FileText,
  HeartPulse,
  Leaf,
  Lock,
  MapPin,
  ShieldCheck,
  Stethoscope,
} from 'lucide-react';
import { useApp } from '../context/AppContext';

const STEPS = [
  {
    step: '01',
    title: 'Create Your Private Account',
    desc: 'Register with verified details, grant informed photo consent, and add your location for local care access.',
  },
  {
    step: '02',
    title: 'Complete Guided Skin Intake',
    desc: 'Share what you would like to check, answer optional symptom questions, and optionally upload a photograph.',
  },
  {
    step: '03',
    title: 'Review Clear Clinical Context',
    desc: 'View image-model insights (when connected), confidence limitations, educational care guides, and red-flag warnings.',
  },
  {
    step: '04',
    title: 'Track Progress & Share PDFs',
    desc: 'Monitor wounds chronologically, find verified nearby dermatologists, and download structured PDF visit summaries.',
  },
];

const FEATURES = [
  {
    icon: ClipboardCheck,
    title: 'Guided Skin Assessment',
    desc: 'Structured symptom intake paired cleanly with our DenseNet121 image classification endpoint.',
  },
  {
    icon: Bandage,
    title: 'Wound Tracking Over Time',
    desc: 'Maintain unique wound logs with baseline photos, side-by-side comparisons, and segmentation overlays.',
  },
  {
    icon: Stethoscope,
    title: 'Treatment & Care Education',
    desc: 'Medically attributed guidance from DermNet NZ clearly distinguishing home hygiene from medical care.',
  },
  {
    icon: Leaf,
    title: 'Evidence-Aware Home Care',
    desc: 'Safe supportive remedies only where evidence applies, with strict safeguards against unsafe mixtures or serious lesions.',
  },
  {
    icon: MapPin,
    title: 'Nearby Clinics & Doctors',
    desc: 'Search verified local dermatologists, general physicians, hospitals, and wound clinics using your PIN code or location.',
  },
  {
    icon: FileText,
    title: 'Clinical PDF Visit Reports',
    desc: 'Export clean PDF summaries containing your reported symptoms, images, care notes, and wound history.',
  },
];

export const WelcomePage: React.FC = () => {
  const { setView } = useApp();

  return (
    <div className="min-h-screen flex flex-col bg-warm-50 text-charcoal-900">
      {/* Header */}
      <header className="bg-white border-b border-warm-200 sticky top-0 z-20">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-sage-500 text-white shadow-card">
              <HeartPulse className="h-5 w-5" />
            </div>
            <span className="text-lg font-semibold tracking-tight text-charcoal-900">
              DermaVision
            </span>
          </div>

          <div className="flex items-center gap-2.5">
            <button
              type="button"
              onClick={() => setView('login')}
              className="dv-btn-outline text-xs sm:text-sm py-2 px-4"
            >
              Login
            </button>
            <button
              type="button"
              onClick={() => setView('register')}
              className="dv-btn-primary text-xs sm:text-sm py-2 px-4"
            >
              Sign Up
            </button>
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section className="bg-white border-b border-warm-200">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-14 sm:py-20 grid grid-cols-1 lg:grid-cols-12 gap-10 items-center">
          <div className="lg:col-span-7 space-y-5">
            <span className="inline-flex items-center gap-2 rounded-full bg-sage-50 border border-sage-200 px-3.5 py-1 text-xs font-semibold text-sage-700">
              <ShieldCheck className="h-3.5 w-3.5" />
              Skin & Wound Health Management Platform
            </span>
            <h1 className="text-3xl sm:text-4xl lg:text-5xl font-semibold tracking-tight text-charcoal-900 leading-tight">
              Your Skin. Your Care. Your Progress.
            </h1>
            <p className="text-base sm:text-lg text-charcoal-500 leading-relaxed max-w-2xl">
              DermaVision helps you organize skin observations, document symptoms, track wound
              recovery chronologically, explore evidence-supported care information, and prepare
              clear PDF reports for your dermatologist.
            </p>
            <div className="pt-2 flex flex-wrap gap-3">
              <button
                type="button"
                onClick={() => setView('register')}
                className="dv-btn-primary px-6 py-3 text-sm"
              >
                Get Started — Sign Up <ArrowRight className="h-4 w-4" />
              </button>
              <button
                type="button"
                onClick={() => setView('login')}
                className="dv-btn-outline px-6 py-3 text-sm"
              >
                Sign In to Existing Account
              </button>
            </div>
          </div>

          <div className="lg:col-span-5">
            <div className="dv-card p-6 bg-warm-50/60 space-y-4">
              <div className="flex items-center gap-3">
                <div className="h-10 w-10 rounded-xl bg-tealcare-50 border border-tealcare-200 flex items-center justify-center text-tealcare-700">
                  <Lock className="h-5 w-5" />
                </div>
                <div>
                  <h2 className="text-sm font-semibold text-charcoal-900">
                    Private, Guided & Evidence-First
                  </h2>
                  <p className="text-xs text-charcoal-500">
                    Your records remain private to your account.
                  </p>
                </div>
              </div>
              <ul className="space-y-2.5 text-xs sm:text-sm text-charcoal-700">
                <li className="flex items-start gap-2">
                  <span className="h-1.5 w-1.5 rounded-full bg-sage-500 mt-2 shrink-0" />
                  Consent required before storing any health photographs
                </li>
                <li className="flex items-start gap-2">
                  <span className="h-1.5 w-1.5 rounded-full bg-sage-500 mt-2 shrink-0" />
                  Transparent confidence limits — never presents predictions as confirmed diagnoses
                </li>
                <li className="flex items-start gap-2">
                  <span className="h-1.5 w-1.5 rounded-full bg-sage-500 mt-2 shrink-0" />
                  Built-in clinical safeguards directing suspicious lesions to qualified dermatologists
                </li>
              </ul>
            </div>
          </div>
        </div>
      </section>

      {/* How It Works */}
      <section className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-14 space-y-8 w-full">
        <div>
          <h2 className="text-2xl font-semibold text-charcoal-900">How It Works</h2>
          <p className="text-sm text-charcoal-500 mt-1">
            A calm, structured care journey designed around real clinical preparation.
          </p>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
          {STEPS.map((st) => (
            <div key={st.step} className="dv-card p-5 space-y-2.5">
              <span className="inline-block rounded-lg bg-sage-50 border border-sage-200 px-2.5 py-1 text-xs font-semibold text-sage-700 tabular-nums">
                Step {st.step}
              </span>
              <h3 className="text-base font-semibold text-charcoal-900">{st.title}</h3>
              <p className="text-xs sm:text-sm text-charcoal-500 leading-relaxed">{st.desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Features Overview */}
      <section className="bg-white border-y border-warm-200 py-14">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 space-y-8">
          <div>
            <h2 className="text-2xl font-semibold text-charcoal-900">Platform Features</h2>
            <p className="text-sm text-charcoal-500 mt-1">
              Everything you need to document concerns and collaborate effectively with your doctor.
            </p>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">
            {FEATURES.map((f) => {
              const Icon = f.icon;
              return (
                <div key={f.title} className="dv-card p-5 space-y-2.5 bg-warm-50/40">
                  <div className="h-9 w-9 rounded-xl bg-tealcare-50 border border-tealcare-200 flex items-center justify-center text-tealcare-700">
                    <Icon className="h-4 w-4" />
                  </div>
                  <h3 className="text-base font-semibold text-charcoal-900">{f.title}</h3>
                  <p className="text-xs sm:text-sm text-charcoal-500 leading-relaxed">{f.desc}</p>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* Privacy & Medical Disclaimer */}
      <section className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-10 w-full">
        <div className="rounded-2xl border border-sage-200 bg-sage-50/70 p-6 space-y-2">
          <h2 className="text-sm font-semibold text-charcoal-900">
            Privacy & Medical Disclaimer
          </h2>
          <p className="text-xs sm:text-sm text-charcoal-700 leading-relaxed">
            DermaVision is an educational skin health and documentation platform. Automated image
            analysis and condition summaries do <strong>not</strong> constitute a medical
            diagnosis, prescription, or treatment plan. Your personal health records and uploaded
            photographs are protected per account, stored only with your consent, and never used for
            training without explicit permission. Always seek an in-person consultation with a
            qualified dermatologist or healthcare professional for medical evaluation.
          </p>
        </div>
      </section>

      {/* Footer */}
      <footer className="mt-auto bg-white border-t border-warm-200 py-6">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-col sm:flex-row items-center justify-between gap-3 text-xs text-charcoal-500">
          <span>DermaVision — Your Skin. Your Care. Your Progress.</span>
          <span>Educational Healthcare Platform · Not a Substitute for Clinical Care</span>
        </div>
      </footer>
    </div>
  );
};
