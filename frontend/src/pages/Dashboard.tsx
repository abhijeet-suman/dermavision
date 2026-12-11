import React from 'react';
import {
  ArrowRight,
  Bandage,
  ClipboardPlus,
  FileText,
  Leaf,
  MapPin,
  ScanLine,
} from 'lucide-react';
import { useApp } from '../context/AppContext';
import { MedicalDisclaimer } from '../components/MedicalDisclaimer';
import { NavSection } from '../types/dermavision';

interface DashboardFeature {
  view: NavSection;
  title: string;
  description: string;
  icon: React.FC<{ className?: string }>;
  accentClass: string;
}

const PRIMARY_FEATURES: DashboardFeature[] = [
  {
    view: 'skin-assessment',
    title: 'Skin Assessment',
    description: 'Upload a skin photo for visual pattern screening and record your symptoms.',
    icon: ScanLine,
    accentClass: 'bg-sage-50 text-sage-700 border-sage-200',
  },
  {
    view: 'wound-tracking',
    title: 'Wound Tracking',
    description: 'Log wound photos, body location, and healing progress over time.',
    icon: Bandage,
    accentClass: 'bg-tealcare-50 text-tealcare-700 border-tealcare-200',
  },
  {
    view: 'treatment-care',
    title: 'Treatment & Care',
    description: 'Review general care guidance, precautions, and when to see a doctor.',
    icon: ClipboardPlus,
    accentClass: 'bg-sage-50 text-sage-700 border-sage-200',
  },
  {
    view: 'natural-remedies',
    title: 'Natural Remedies',
    description: 'Explore gentle, evidence-informed home care and soothing practices.',
    icon: Leaf,
    accentClass: 'bg-tealcare-50 text-tealcare-700 border-tealcare-200',
  },
  {
    view: 'find-doctors',
    title: 'Find Doctors',
    description: 'Locate nearby dermatologists and skin clinics in your area.',
    icon: MapPin,
    accentClass: 'bg-sage-50 text-sage-700 border-sage-200',
  },
  {
    view: 'my-reports',
    title: 'My Reports',
    description: 'View and download PDF summaries of your saved skin assessments.',
    icon: FileText,
    accentClass: 'bg-tealcare-50 text-tealcare-700 border-tealcare-200',
  },
];

export const Dashboard: React.FC = () => {
  const { user, navigateSection } = useApp();
  const firstName = user?.full_name.split(' ')[0] || 'there';

  return (
    <div className="space-y-6 max-w-5xl mx-auto">
      <section className="dv-card p-6 sm:p-8">
        <p className="text-xs font-semibold uppercase tracking-wider text-sage-700">
          DermaVision Care Hub
        </p>
        <h1 className="mt-1 text-2xl sm:text-3xl font-semibold text-charcoal-900">
          Welcome back, {firstName}
        </h1>
        <p className="mt-2 text-sm text-charcoal-600 max-w-2xl">
          Choose a section below to start a new skin assessment, track wound healing, explore care
          guidance, or find a dermatologist.
        </p>
      </section>

      <MedicalDisclaimer />

      <section className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {PRIMARY_FEATURES.map((feature) => {
          const Icon = feature.icon;
          return (
            <button
              key={feature.view}
              type="button"
              onClick={() => navigateSection(feature.view)}
              className="dv-card p-6 text-left flex flex-col justify-between gap-5 hover:border-sage-300 hover:shadow-md transition-all group"
            >
              <div className="space-y-4">
                <div
                  className={`h-11 w-11 rounded-xl border flex items-center justify-center ${feature.accentClass}`}
                >
                  <Icon className="h-5 w-5" />
                </div>
                <div>
                  <h2 className="text-base font-semibold text-charcoal-900 group-hover:text-sage-800 transition-colors">
                    {feature.title}
                  </h2>
                  <p className="mt-1.5 text-xs text-charcoal-600 leading-relaxed">
                    {feature.description}
                  </p>
                </div>
              </div>

              <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-sage-700 group-hover:translate-x-0.5 transition-transform">
                Open {feature.title} <ArrowRight className="h-3.5 w-3.5" />
              </span>
            </button>
          );
        })}
      </section>
    </div>
  );
};
