import React from 'react';
import { BodyRegionDef, BodySide, WoundRecord } from '../types/dermavision';

export const BODY_REGIONS: BodyRegionDef[] = [
  // Front regions
  { id: 'front-head', label: 'Head / Face (Front)', side: 'front' },
  { id: 'front-neck', label: 'Neck (Front)', side: 'front' },
  { id: 'front-chest', label: 'Chest / Upper Torso', side: 'front' },
  { id: 'front-abdomen', label: 'Abdomen / Pelvis', side: 'front' },
  { id: 'front-right-arm', label: 'Right Upper Arm (Front)', side: 'front' },
  { id: 'front-right-forearm', label: 'Right Forearm / Hand (Front)', side: 'front' },
  { id: 'front-left-arm', label: 'Left Upper Arm (Front)', side: 'front' },
  { id: 'front-left-forearm', label: 'Left Forearm / Hand (Front)', side: 'front' },
  { id: 'front-right-thigh', label: 'Right Thigh (Front)', side: 'front' },
  { id: 'front-left-thigh', label: 'Left Thigh (Front)', side: 'front' },
  { id: 'front-right-leg', label: 'Right Lower Leg / Foot (Front)', side: 'front' },
  { id: 'front-left-leg', label: 'Left Lower Leg / Foot (Front)', side: 'front' },

  // Back regions
  { id: 'back-head', label: 'Scalp / Head (Back)', side: 'back' },
  { id: 'back-neck', label: 'Neck / Nape (Back)', side: 'back' },
  { id: 'back-upper', label: 'Upper Back / Shoulders', side: 'back' },
  { id: 'back-lower', label: 'Lower Back / Gluteal', side: 'back' },
  { id: 'back-left-arm', label: 'Left Arm / Forearm (Back)', side: 'back' },
  { id: 'back-right-arm', label: 'Right Arm / Forearm (Back)', side: 'back' },
  { id: 'back-left-thigh', label: 'Left Thigh (Back)', side: 'back' },
  { id: 'back-right-thigh', label: 'Right Thigh (Back)', side: 'back' },
  { id: 'back-left-leg', label: 'Left Calf / Heel (Back)', side: 'back' },
  { id: 'back-right-leg', label: 'Right Calf / Heel (Back)', side: 'back' },
];

interface BodyDiagramProps {
  side: BodySide;
  onSideChange: (side: BodySide) => void;
  selectedRegionId: string;
  onSelectRegion: (region: BodyRegionDef) => void;
  wounds: WoundRecord[];
}

export const BodyDiagram: React.FC<BodyDiagramProps> = ({
  side,
  onSideChange,
  selectedRegionId,
  onSelectRegion,
  wounds,
}) => {
  const countByRegion = wounds.reduce<Record<string, number>>((acc, w) => {
    const match = BODY_REGIONS.find((r) => r.label === w.body_location);
    if (match) acc[match.id] = (acc[match.id] || 0) + 1;
    return acc;
  }, {});

  const getRegion = (id: string) => BODY_REGIONS.find((r) => r.id === id)!;

  const regionStyle = (id: string) => {
    const isSelected = selectedRegionId === id;
    const hasWound = (countByRegion[id] || 0) > 0;
    if (isSelected) {
      return 'fill-sage-500/45 stroke-sage-700 stroke-[2] cursor-pointer transition-colors';
    }
    if (hasWound) {
      return 'fill-tealcare-500/30 stroke-tealcare-600 stroke-[1.5] cursor-pointer hover:fill-tealcare-500/45 transition-colors';
    }
    return 'fill-warm-100 stroke-sage-300 stroke-[1.2] cursor-pointer hover:fill-sage-100 transition-colors';
  };

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <span className="text-xs font-semibold uppercase tracking-wider text-charcoal-500">
          Anatomical Selector
        </span>
        <div className="inline-flex rounded-xl border border-warm-200 bg-warm-50 p-1">
          {(['front', 'back'] as BodySide[]).map((view) => (
            <button
              key={view}
              type="button"
              onClick={() => onSideChange(view)}
              className={`rounded-lg px-3 py-1 text-xs font-medium capitalize transition-colors ${
                side === view
                  ? 'bg-white text-sage-700 shadow-sm border border-warm-200'
                  : 'text-charcoal-500 hover:text-charcoal-900'
              }`}
            >
              {view} View
            </button>
          ))}
        </div>
      </div>

      <div className="rounded-2xl border border-warm-200 bg-warm-50/70 p-4 flex flex-col items-center">
        <svg viewBox="0 0 240 430" className="w-full max-w-[230px] h-auto select-none">
          {side === 'front' ? (
            <g>
              {/* Head */}
              <ellipse
                cx="120"
                cy="42"
                rx="24"
                ry="29"
                className={regionStyle('front-head')}
                onClick={() => onSelectRegion(getRegion('front-head'))}
              />
              {/* Neck */}
              <rect
                x="108"
                y="72"
                width="24"
                height="20"
                rx="4"
                className={regionStyle('front-neck')}
                onClick={() => onSelectRegion(getRegion('front-neck'))}
              />
              {/* Chest */}
              <path
                d="M78,94 L162,94 L158,158 L82,158 Z"
                className={regionStyle('front-chest')}
                onClick={() => onSelectRegion(getRegion('front-chest'))}
              />
              {/* Abdomen */}
              <path
                d="M82,160 L158,160 L155,228 L85,228 Z"
                className={regionStyle('front-abdomen')}
                onClick={() => onSelectRegion(getRegion('front-abdomen'))}
              />
              {/* Right Upper Arm (viewer left) */}
              <path
                d="M75,96 L53,104 L46,162 L66,166 L76,120 Z"
                className={regionStyle('front-right-arm')}
                onClick={() => onSelectRegion(getRegion('front-right-arm'))}
              />
              {/* Right Forearm/Hand */}
              <path
                d="M46,165 L66,168 L56,232 L36,228 Z"
                className={regionStyle('front-right-forearm')}
                onClick={() => onSelectRegion(getRegion('front-right-forearm'))}
              />
              {/* Left Upper Arm (viewer right) */}
              <path
                d="M165,96 L187,104 L194,162 L174,166 L164,120 Z"
                className={regionStyle('front-left-arm')}
                onClick={() => onSelectRegion(getRegion('front-left-arm'))}
              />
              {/* Left Forearm/Hand */}
              <path
                d="M174,168 L194,165 L204,228 L184,232 Z"
                className={regionStyle('front-left-forearm')}
                onClick={() => onSelectRegion(getRegion('front-left-forearm'))}
              />
              {/* Right Thigh */}
              <path
                d="M85,231 L118,231 L114,316 L82,316 Z"
                className={regionStyle('front-right-thigh')}
                onClick={() => onSelectRegion(getRegion('front-right-thigh'))}
              />
              {/* Left Thigh */}
              <path
                d="M122,231 L155,231 L158,316 L126,316 Z"
                className={regionStyle('front-left-thigh')}
                onClick={() => onSelectRegion(getRegion('front-left-thigh'))}
              />
              {/* Right Lower Leg / Foot */}
              <path
                d="M83,319 L114,319 L111,406 L79,406 Z"
                className={regionStyle('front-right-leg')}
                onClick={() => onSelectRegion(getRegion('front-right-leg'))}
              />
              {/* Left Lower Leg / Foot */}
              <path
                d="M126,319 L157,319 L161,406 L129,406 Z"
                className={regionStyle('front-left-leg')}
                onClick={() => onSelectRegion(getRegion('front-left-leg'))}
              />
            </g>
          ) : (
            <g>
              {/* Back Head */}
              <ellipse
                cx="120"
                cy="42"
                rx="24"
                ry="29"
                className={regionStyle('back-head')}
                onClick={() => onSelectRegion(getRegion('back-head'))}
              />
              {/* Back Neck */}
              <rect
                x="108"
                y="72"
                width="24"
                height="20"
                rx="4"
                className={regionStyle('back-neck')}
                onClick={() => onSelectRegion(getRegion('back-neck'))}
              />
              {/* Upper Back */}
              <path
                d="M78,94 L162,94 L156,162 L84,162 Z"
                className={regionStyle('back-upper')}
                onClick={() => onSelectRegion(getRegion('back-upper'))}
              />
              {/* Lower Back / Gluteal */}
              <path
                d="M84,164 L156,164 L155,228 L85,228 Z"
                className={regionStyle('back-lower')}
                onClick={() => onSelectRegion(getRegion('back-lower'))}
              />
              {/* Left Arm Back (viewer left on back view) */}
              <path
                d="M75,96 L53,104 L36,228 L56,232 L76,120 Z"
                className={regionStyle('back-left-arm')}
                onClick={() => onSelectRegion(getRegion('back-left-arm'))}
              />
              {/* Right Arm Back (viewer right on back view) */}
              <path
                d="M165,96 L187,104 L204,228 L184,232 L164,120 Z"
                className={regionStyle('back-right-arm')}
                onClick={() => onSelectRegion(getRegion('back-right-arm'))}
              />
              {/* Left Thigh Back */}
              <path
                d="M85,231 L118,231 L114,316 L82,316 Z"
                className={regionStyle('back-left-thigh')}
                onClick={() => onSelectRegion(getRegion('back-left-thigh'))}
              />
              {/* Right Thigh Back */}
              <path
                d="M122,231 L155,231 L158,316 L126,316 Z"
                className={regionStyle('back-right-thigh')}
                onClick={() => onSelectRegion(getRegion('back-right-thigh'))}
              />
              {/* Left Calf / Heel */}
              <path
                d="M83,319 L114,319 L111,406 L79,406 Z"
                className={regionStyle('back-left-leg')}
                onClick={() => onSelectRegion(getRegion('back-left-leg'))}
              />
              {/* Right Calf / Heel */}
              <path
                d="M126,319 L157,319 L161,406 L129,406 Z"
                className={regionStyle('back-right-leg')}
                onClick={() => onSelectRegion(getRegion('back-right-leg'))}
              />
            </g>
          )}
        </svg>

        <div className="mt-2 flex flex-wrap items-center justify-center gap-4 text-[11px] text-charcoal-500">
          <span className="inline-flex items-center gap-1.5">
            <span className="h-2.5 w-2.5 rounded-full bg-sage-500" /> Selected
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="h-2.5 w-2.5 rounded-full bg-tealcare-500/60" /> Has Wound Record
          </span>
        </div>
      </div>

      {/* Quick Dropdown Sync for Accessibility */}
      <div>
        <label className="block text-xs font-medium text-charcoal-700 mb-1">
          Selected Body Region
        </label>
        <select
          value={selectedRegionId}
          onChange={(e) => {
            const found = BODY_REGIONS.find((r) => r.id === e.target.value);
            if (found) {
              onSideChange(found.side);
              onSelectRegion(found);
            }
          }}
          className="dv-input"
        >
          {BODY_REGIONS.map((r) => (
            <option key={r.id} value={r.id}>
              {r.label}
              {countByRegion[r.id] ? ` (${countByRegion[r.id]})` : ''}
            </option>
          ))}
        </select>
      </div>
    </div>
  );
};
