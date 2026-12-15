import React, { useMemo, useState } from 'react';
import { Search, X } from 'lucide-react';
import { BodyRegionDef, BodySide, WoundRecord } from '../types/dermavision';

export const BODY_REGIONS: BodyRegionDef[] = [
  // Front regions
  { id: 'front-head', label: 'Head / Face (Front)', side: 'front', keywords: ['forehead', 'cheek', 'nose', 'chin', 'lip', 'eyelid', 'face'] },
  { id: 'front-ear-jaw', label: 'Ear / Temple / Jawline', side: 'front', keywords: ['ear', 'temple', 'jaw', 'earlobe'], svgTargetId: 'front-head' },
  { id: 'front-neck', label: 'Neck (Front)', side: 'front', keywords: ['throat', 'collarbone'] },
  { id: 'front-chest', label: 'Chest / Upper Torso', side: 'front', keywords: ['rib', 'sternum', 'pectoral', 'breast'] },
  { id: 'front-abdomen', label: 'Abdomen / Pelvis', side: 'front', keywords: ['stomach', 'belly', 'navel', 'waist', 'groin', 'pelvis'] },
  { id: 'front-right-hip', label: 'Right Hip / Flank', side: 'front', keywords: ['hip', 'flank', 'side'], svgTargetId: 'front-abdomen' },
  { id: 'front-left-hip', label: 'Left Hip / Flank', side: 'front', keywords: ['hip', 'flank', 'side'], svgTargetId: 'front-abdomen' },
  { id: 'front-right-shoulder', label: 'Right Shoulder (Front)', side: 'front', keywords: ['shoulder', 'deltoid', 'axilla', 'armpit'] },
  { id: 'front-left-shoulder', label: 'Left Shoulder (Front)', side: 'front', keywords: ['shoulder', 'deltoid', 'axilla', 'armpit'] },
  { id: 'front-right-arm', label: 'Right Upper Arm (Front)', side: 'front', keywords: ['bicep', 'arm'] },
  { id: 'front-left-arm', label: 'Left Upper Arm (Front)', side: 'front', keywords: ['bicep', 'arm'] },
  { id: 'front-right-elbow', label: 'Right Elbow / Crease (Front)', side: 'front', keywords: ['elbow', 'antecubital', 'crease'] },
  { id: 'front-left-elbow', label: 'Left Elbow / Crease (Front)', side: 'front', keywords: ['elbow', 'antecubital', 'crease'] },
  { id: 'front-right-forearm', label: 'Right Forearm / Hand (Front)', side: 'front', keywords: ['forearm', 'arm'] },
  { id: 'front-left-forearm', label: 'Left Forearm / Hand (Front)', side: 'front', keywords: ['forearm', 'arm'] },
  { id: 'front-right-hand', label: 'Right Wrist / Hand / Fingers (Front)', side: 'front', keywords: ['wrist', 'hand', 'palm', 'finger', 'thumb', 'knuckle'] },
  { id: 'front-left-hand', label: 'Left Wrist / Hand / Fingers (Front)', side: 'front', keywords: ['wrist', 'hand', 'palm', 'finger', 'thumb', 'knuckle'] },
  { id: 'front-right-thigh', label: 'Right Thigh (Front)', side: 'front', keywords: ['thigh', 'quad', 'upper leg'] },
  { id: 'front-left-thigh', label: 'Left Thigh (Front)', side: 'front', keywords: ['thigh', 'quad', 'upper leg'] },
  { id: 'front-right-knee', label: 'Right Knee (Front)', side: 'front', keywords: ['knee', 'kneecap', 'patella'] },
  { id: 'front-left-knee', label: 'Left Knee (Front)', side: 'front', keywords: ['knee', 'kneecap', 'patella'] },
  { id: 'front-right-leg', label: 'Right Lower Leg / Foot (Front)', side: 'front', keywords: ['shin', 'lower leg', 'tibia'] },
  { id: 'front-left-leg', label: 'Left Lower Leg / Foot (Front)', side: 'front', keywords: ['shin', 'lower leg', 'tibia'] },
  { id: 'front-right-foot', label: 'Right Ankle / Foot / Toes (Front)', side: 'front', keywords: ['ankle', 'foot', 'toe', 'instep'] },
  { id: 'front-left-foot', label: 'Left Ankle / Foot / Toes (Front)', side: 'front', keywords: ['ankle', 'foot', 'toe', 'instep'] },

  // Back regions
  { id: 'back-head', label: 'Scalp / Head (Back)', side: 'back', keywords: ['scalp', 'hair', 'occiput', 'head'] },
  { id: 'back-neck', label: 'Neck / Nape (Back)', side: 'back', keywords: ['nape', 'neck'] },
  { id: 'back-upper', label: 'Upper Back / Shoulders', side: 'back', keywords: ['upper back', 'shoulder blade', 'scapula', 'spine'] },
  { id: 'back-lower', label: 'Lower Back / Gluteal', side: 'back', keywords: ['lower back', 'lumbar', 'gluteal', 'buttock', 'tailbone'] },
  { id: 'back-left-arm', label: 'Left Arm / Forearm (Back)', side: 'back', keywords: ['tricep', 'arm', 'forearm'] },
  { id: 'back-right-arm', label: 'Right Arm / Forearm (Back)', side: 'back', keywords: ['tricep', 'arm', 'forearm'] },
  { id: 'back-left-elbow', label: 'Left Elbow (Back)', side: 'back', keywords: ['elbow'] },
  { id: 'back-right-elbow', label: 'Right Elbow (Back)', side: 'back', keywords: ['elbow'] },
  { id: 'back-left-hand', label: 'Left Wrist / Hand (Back)', side: 'back', keywords: ['wrist', 'hand', 'knuckle', 'finger'] },
  { id: 'back-right-hand', label: 'Right Wrist / Hand (Back)', side: 'back', keywords: ['wrist', 'hand', 'knuckle', 'finger'] },
  { id: 'back-left-thigh', label: 'Left Thigh (Back)', side: 'back', keywords: ['hamstring', 'thigh', 'upper leg'] },
  { id: 'back-right-thigh', label: 'Right Thigh (Back)', side: 'back', keywords: ['hamstring', 'thigh', 'upper leg'] },
  { id: 'back-left-knee', label: 'Left Back of Knee / Popliteal', side: 'back', keywords: ['knee', 'popliteal', 'back of knee'] },
  { id: 'back-right-knee', label: 'Right Back of Knee / Popliteal', side: 'back', keywords: ['knee', 'popliteal', 'back of knee'] },
  { id: 'back-left-leg', label: 'Left Calf / Heel (Back)', side: 'back', keywords: ['calf', 'shin', 'lower leg'] },
  { id: 'back-right-leg', label: 'Right Calf / Heel (Back)', side: 'back', keywords: ['calf', 'shin', 'lower leg'] },
  { id: 'back-left-foot', label: 'Left Ankle / Heel / Sole (Back)', side: 'back', keywords: ['ankle', 'heel', 'achilles', 'sole', 'foot', 'toe'] },
  { id: 'back-right-foot', label: 'Right Ankle / Heel / Sole (Back)', side: 'back', keywords: ['ankle', 'heel', 'achilles', 'sole', 'foot', 'toe'] },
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
  const [searchQuery, setSearchQuery] = useState('');

  const countByRegion = useMemo(
    () =>
      wounds.reduce<Record<string, number>>((acc, w) => {
        const match = BODY_REGIONS.find((r) => r.label === w.body_location);
        if (match) acc[match.id] = (acc[match.id] || 0) + 1;
        return acc;
      }, {}),
    [wounds]
  );

  const selectedRegion = useMemo(
    () => BODY_REGIONS.find((r) => r.id === selectedRegionId),
    [selectedRegionId]
  );

  const filteredRegions = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    if (!q) return BODY_REGIONS;
    return BODY_REGIONS.filter(
      (r) =>
        r.label.toLowerCase().includes(q) ||
        r.keywords?.some((kw) => kw.toLowerCase().includes(q))
    );
  }, [searchQuery]);

  const getRegion = (id: string) => BODY_REGIONS.find((r) => r.id === id)!;

  const regionStyle = (id: string) => {
    const isSelected = selectedRegionId === id || selectedRegion?.svgTargetId === id;
    const hasWound = (countByRegion[id] || 0) > 0;
    if (isSelected) {
      return 'fill-sage-500/45 stroke-sage-700 stroke-[2] cursor-pointer transition-colors';
    }
    if (hasWound) {
      return 'fill-tealcare-500/30 stroke-tealcare-600 stroke-[1.5] cursor-pointer hover:fill-tealcare-500/45 transition-colors';
    }
    return 'fill-warm-100 stroke-sage-300 stroke-[1.2] cursor-pointer hover:fill-sage-100 transition-colors';
  };

  const selectRegionAndSync = (region: BodyRegionDef) => {
    onSideChange(region.side);
    onSelectRegion(region);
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
        <svg viewBox="0 0 240 445" className="w-full max-w-[230px] h-auto select-none">
          {side === 'front' ? (
            <g>
              {/* Head */}
              <ellipse
                cx="120"
                cy="42"
                rx="24"
                ry="29"
                className={regionStyle('front-head')}
                onClick={() => selectRegionAndSync(getRegion('front-head'))}
              />
              {/* Neck */}
              <rect
                x="108"
                y="72"
                width="24"
                height="20"
                rx="4"
                className={regionStyle('front-neck')}
                onClick={() => selectRegionAndSync(getRegion('front-neck'))}
              />
              {/* Chest */}
              <path
                d="M78,94 L162,94 L158,158 L82,158 Z"
                className={regionStyle('front-chest')}
                onClick={() => selectRegionAndSync(getRegion('front-chest'))}
              />
              {/* Abdomen */}
              <path
                d="M82,160 L158,160 L155,228 L85,228 Z"
                className={regionStyle('front-abdomen')}
                onClick={() => selectRegionAndSync(getRegion('front-abdomen'))}
              />
              {/* Right Shoulder (viewer left) */}
              <path
                d="M76,94 L54,102 L51,122 L74,120 Z"
                className={regionStyle('front-right-shoulder')}
                onClick={() => selectRegionAndSync(getRegion('front-right-shoulder'))}
              />
              {/* Left Shoulder (viewer right) */}
              <path
                d="M164,94 L186,102 L189,122 L166,120 Z"
                className={regionStyle('front-left-shoulder')}
                onClick={() => selectRegionAndSync(getRegion('front-left-shoulder'))}
              />
              {/* Right Upper Arm */}
              <path
                d="M51,124 L72,122 L66,158 L46,156 Z"
                className={regionStyle('front-right-arm')}
                onClick={() => selectRegionAndSync(getRegion('front-right-arm'))}
              />
              {/* Left Upper Arm */}
              <path
                d="M189,124 L168,122 L174,158 L194,156 Z"
                className={regionStyle('front-left-arm')}
                onClick={() => selectRegionAndSync(getRegion('front-left-arm'))}
              />
              {/* Right Elbow */}
              <rect
                x="44"
                y="158"
                width="23"
                height="16"
                rx="5"
                className={regionStyle('front-right-elbow')}
                onClick={() => selectRegionAndSync(getRegion('front-right-elbow'))}
              />
              {/* Left Elbow */}
              <rect
                x="173"
                y="158"
                width="23"
                height="16"
                rx="5"
                className={regionStyle('front-left-elbow')}
                onClick={() => selectRegionAndSync(getRegion('front-left-elbow'))}
              />
              {/* Right Forearm */}
              <path
                d="M45,176 L66,176 L60,214 L39,212 Z"
                className={regionStyle('front-right-forearm')}
                onClick={() => selectRegionAndSync(getRegion('front-right-forearm'))}
              />
              {/* Left Forearm */}
              <path
                d="M174,176 L195,176 L201,212 L180,214 Z"
                className={regionStyle('front-left-forearm')}
                onClick={() => selectRegionAndSync(getRegion('front-left-forearm'))}
              />
              {/* Right Hand / Wrist */}
              <path
                d="M39,216 L60,217 L56,242 L34,239 Z"
                className={regionStyle('front-right-hand')}
                onClick={() => selectRegionAndSync(getRegion('front-right-hand'))}
              />
              {/* Left Hand / Wrist */}
              <path
                d="M180,217 L201,216 L206,239 L184,242 Z"
                className={regionStyle('front-left-hand')}
                onClick={() => selectRegionAndSync(getRegion('front-left-hand'))}
              />
              {/* Right Thigh */}
              <path
                d="M85,231 L118,231 L115,305 L82,305 Z"
                className={regionStyle('front-right-thigh')}
                onClick={() => selectRegionAndSync(getRegion('front-right-thigh'))}
              />
              {/* Left Thigh */}
              <path
                d="M122,231 L155,231 L158,305 L125,305 Z"
                className={regionStyle('front-left-thigh')}
                onClick={() => selectRegionAndSync(getRegion('front-left-thigh'))}
              />
              {/* Right Knee */}
              <rect
                x="82"
                y="307"
                width="33"
                height="20"
                rx="6"
                className={regionStyle('front-right-knee')}
                onClick={() => selectRegionAndSync(getRegion('front-right-knee'))}
              />
              {/* Left Knee */}
              <rect
                x="125"
                y="307"
                width="33"
                height="20"
                rx="6"
                className={regionStyle('front-left-knee')}
                onClick={() => selectRegionAndSync(getRegion('front-left-knee'))}
              />
              {/* Right Lower Leg / Shin */}
              <path
                d="M83,329 L114,329 L111,394 L80,394 Z"
                className={regionStyle('front-right-leg')}
                onClick={() => selectRegionAndSync(getRegion('front-right-leg'))}
              />
              {/* Left Lower Leg / Shin */}
              <path
                d="M126,329 L157,329 L160,394 L129,394 Z"
                className={regionStyle('front-left-leg')}
                onClick={() => selectRegionAndSync(getRegion('front-left-leg'))}
              />
              {/* Right Ankle / Foot */}
              <path
                d="M80,397 L111,397 L113,424 L74,424 Z"
                className={regionStyle('front-right-foot')}
                onClick={() => selectRegionAndSync(getRegion('front-right-foot'))}
              />
              {/* Left Ankle / Foot */}
              <path
                d="M129,397 L160,397 L166,424 L127,424 Z"
                className={regionStyle('front-left-foot')}
                onClick={() => selectRegionAndSync(getRegion('front-left-foot'))}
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
                onClick={() => selectRegionAndSync(getRegion('back-head'))}
              />
              {/* Back Neck */}
              <rect
                x="108"
                y="72"
                width="24"
                height="20"
                rx="4"
                className={regionStyle('back-neck')}
                onClick={() => selectRegionAndSync(getRegion('back-neck'))}
              />
              {/* Upper Back */}
              <path
                d="M78,94 L162,94 L156,162 L84,162 Z"
                className={regionStyle('back-upper')}
                onClick={() => selectRegionAndSync(getRegion('back-upper'))}
              />
              {/* Lower Back / Gluteal */}
              <path
                d="M84,164 L156,164 L155,228 L85,228 Z"
                className={regionStyle('back-lower')}
                onClick={() => selectRegionAndSync(getRegion('back-lower'))}
              />
              {/* Left Arm Back (viewer left on back view) */}
              <path
                d="M75,96 L53,104 L46,156 L66,158 L76,120 Z"
                className={regionStyle('back-left-arm')}
                onClick={() => selectRegionAndSync(getRegion('back-left-arm'))}
              />
              {/* Right Arm Back (viewer right on back view) */}
              <path
                d="M165,96 L187,104 L194,156 L174,158 L164,120 Z"
                className={regionStyle('back-right-arm')}
                onClick={() => selectRegionAndSync(getRegion('back-right-arm'))}
              />
              {/* Left Elbow Back */}
              <rect
                x="44"
                y="158"
                width="23"
                height="16"
                rx="5"
                className={regionStyle('back-left-elbow')}
                onClick={() => selectRegionAndSync(getRegion('back-left-elbow'))}
              />
              {/* Right Elbow Back */}
              <rect
                x="173"
                y="158"
                width="23"
                height="16"
                rx="5"
                className={regionStyle('back-right-elbow')}
                onClick={() => selectRegionAndSync(getRegion('back-right-elbow'))}
              />
              {/* Left Forearm Back */}
              <path
                d="M45,176 L66,176 L60,214 L39,212 Z"
                className={regionStyle('back-left-arm')}
                onClick={() => selectRegionAndSync(getRegion('back-left-arm'))}
              />
              {/* Right Forearm Back */}
              <path
                d="M174,176 L195,176 L201,212 L180,214 Z"
                className={regionStyle('back-right-arm')}
                onClick={() => selectRegionAndSync(getRegion('back-right-arm'))}
              />
              {/* Left Hand Back */}
              <path
                d="M39,216 L60,217 L56,242 L34,239 Z"
                className={regionStyle('back-left-hand')}
                onClick={() => selectRegionAndSync(getRegion('back-left-hand'))}
              />
              {/* Right Hand Back */}
              <path
                d="M180,217 L201,216 L206,239 L184,242 Z"
                className={regionStyle('back-right-hand')}
                onClick={() => selectRegionAndSync(getRegion('back-right-hand'))}
              />
              {/* Left Thigh Back */}
              <path
                d="M85,231 L118,231 L115,305 L82,305 Z"
                className={regionStyle('back-left-thigh')}
                onClick={() => selectRegionAndSync(getRegion('back-left-thigh'))}
              />
              {/* Right Thigh Back */}
              <path
                d="M122,231 L155,231 L158,305 L125,305 Z"
                className={regionStyle('back-right-thigh')}
                onClick={() => selectRegionAndSync(getRegion('back-right-thigh'))}
              />
              {/* Left Back of Knee / Popliteal */}
              <rect
                x="82"
                y="307"
                width="33"
                height="20"
                rx="6"
                className={regionStyle('back-left-knee')}
                onClick={() => selectRegionAndSync(getRegion('back-left-knee'))}
              />
              {/* Right Back of Knee / Popliteal */}
              <rect
                x="125"
                y="307"
                width="33"
                height="20"
                rx="6"
                className={regionStyle('back-right-knee')}
                onClick={() => selectRegionAndSync(getRegion('back-right-knee'))}
              />
              {/* Left Calf */}
              <path
                d="M83,329 L114,329 L111,394 L80,394 Z"
                className={regionStyle('back-left-leg')}
                onClick={() => selectRegionAndSync(getRegion('back-left-leg'))}
              />
              {/* Right Calf */}
              <path
                d="M126,329 L157,329 L160,394 L129,394 Z"
                className={regionStyle('back-right-leg')}
                onClick={() => selectRegionAndSync(getRegion('back-right-leg'))}
              />
              {/* Left Ankle / Heel / Foot Back */}
              <path
                d="M80,397 L111,397 L113,424 L74,424 Z"
                className={regionStyle('back-left-foot')}
                onClick={() => selectRegionAndSync(getRegion('back-left-foot'))}
              />
              {/* Right Ankle / Heel / Foot Back */}
              <path
                d="M129,397 L160,397 L166,424 L127,424 Z"
                className={regionStyle('back-right-foot')}
                onClick={() => selectRegionAndSync(getRegion('back-right-foot'))}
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

      {/* Searchable Body Region Selector */}
      <div className="space-y-2">
        <label className="block text-xs font-medium text-charcoal-700">
          Selected Body Region
        </label>

        <div className="relative">
          <Search className="h-3.5 w-3.5 text-charcoal-400 absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search body part (e.g., knee, elbow, ankle, wrist)..."
            className="dv-input pl-8 pr-8 text-xs"
          />
          {searchQuery && (
            <button
              type="button"
              onClick={() => setSearchQuery('')}
              aria-label="Clear body part search"
              className="absolute right-2.5 top-1/2 -translate-y-1/2 text-charcoal-400 hover:text-charcoal-700"
            >
              <X className="h-3.5 w-3.5" />
            </button>
          )}
        </div>

        {searchQuery.trim() ? (
          <div className="max-h-44 overflow-y-auto rounded-xl border border-warm-200 bg-white divide-y divide-warm-100">
            {filteredRegions.length === 0 ? (
              <p className="p-3 text-xs text-charcoal-500 text-center">
                No matching body part found.
              </p>
            ) : (
              filteredRegions.map((r) => {
                const isSel = r.id === selectedRegionId;
                return (
                  <button
                    key={r.id}
                    type="button"
                    onClick={() => {
                      selectRegionAndSync(r);
                      setSearchQuery('');
                    }}
                    className={`w-full text-left px-3 py-2 text-xs flex items-center justify-between transition-colors ${
                      isSel
                        ? 'bg-sage-50 text-sage-800 font-semibold'
                        : 'text-charcoal-700 hover:bg-warm-50'
                    }`}
                  >
                    <span>{r.label}</span>
                    {countByRegion[r.id] ? (
                      <span className="rounded-full bg-tealcare-50 border border-tealcare-200 px-2 py-0.5 text-[10px] text-tealcare-700">
                        {countByRegion[r.id]}
                      </span>
                    ) : null}
                  </button>
                );
              })
            )}
          </div>
        ) : (
          <select
            value={selectedRegionId}
            onChange={(e) => {
              const found = BODY_REGIONS.find((r) => r.id === e.target.value);
              if (found) selectRegionAndSync(found);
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
        )}
      </div>
    </div>
  );
};
