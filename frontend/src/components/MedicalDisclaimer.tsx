import React from 'react';
import { ShieldAlert } from 'lucide-react';

interface MedicalDisclaimerProps {
  compact?: boolean;
  message?: string;
}

export const MedicalDisclaimer: React.FC<MedicalDisclaimerProps> = ({ compact = false, message }) => {
  return (
    <div
      className={`flex items-start gap-3 rounded-xl border border-sage-200 bg-sage-50/80 ${
        compact ? 'px-3.5 py-2.5 text-xs' : 'p-4 text-sm'
      } text-charcoal-700`}
      role="note"
    >
      <ShieldAlert className={`${compact ? 'h-4 w-4' : 'h-5 w-5'} shrink-0 text-sage-600 mt-0.5`} />
      <div>
        <span className="font-semibold text-charcoal-900">Clinical Notice: </span>
        {message ||
          'Model predictions and care guides are informational only and are NOT confirmed medical diagnoses or prescriptions. Always consult a qualified dermatologist for clinical evaluation.'}
      </div>
    </div>
  );
};
