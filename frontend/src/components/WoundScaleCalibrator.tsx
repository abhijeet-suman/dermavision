import React, { useEffect, useMemo, useRef, useState } from 'react';
import { CircleDot, Loader2, RotateCcw, Ruler } from 'lucide-react';
import { CoinScaleDetectionResult, detectWoundScale } from '../services/backendApi';

type CalibrationMode = 'none' | 'ruler' | 'coin' | 'manual';

interface Point {
  x: number;
  y: number;
}

interface WoundScaleCalibratorProps {
  file: File | null;
  value: string;
  onChange: (pxPerCm: string) => void;
}

const COIN_OPTIONS = [
  { id: 'INR_10', label: '₹10 Coin (2.70 cm)' },
  { id: 'INR_5', label: '₹5 Coin (2.30 cm)' },
  { id: 'INR_2', label: '₹2 Coin (2.50 cm)' },
  { id: 'INR_1', label: '₹1 Coin (2.19 cm)' },
];

export const WoundScaleCalibrator: React.FC<WoundScaleCalibratorProps> = ({
  file,
  value,
  onChange,
}) => {
  const [mode, setMode] = useState<CalibrationMode>('none');
  const [coinType, setCoinType] = useState<string>('INR_10');
  const [detecting, setDetecting] = useState(false);
  const [coinResult, setCoinResult] = useState<CoinScaleDetectionResult | null>(null);
  const [coinError, setCoinError] = useState<string | null>(null);

  // 2-Point Ruler state (coordinates in natural image pixels)
  const [points, setPoints] = useState<Point[]>([]);
  const [rulerCm, setRulerCm] = useState<string>('5');
  const [naturalSize, setNaturalSize] = useState<{ w: number; h: number } | null>(null);
  const imgRef = useRef<HTMLImageElement | null>(null);

  const previewUrl = useMemo(() => (file ? URL.createObjectURL(file) : null), [file]);

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  // Reset image-specific measurements when file changes
  useEffect(() => {
    setPoints([]);
    setCoinResult(null);
    setCoinError(null);
    setNaturalSize(null);
  }, [file]);

  const handleModeChange = (next: CalibrationMode) => {
    setMode(next);
    setCoinError(null);
    if (next === 'none') {
      onChange('');
      setPoints([]);
      setCoinResult(null);
    }
  };

  // Recompute px/cm whenever 2 ruler points or rulerCm change
  useEffect(() => {
    if (mode !== 'ruler' || points.length !== 2) return;
    const distCm = parseFloat(rulerCm);
    if (!Number.isFinite(distCm) || distCm <= 0) return;
    const dx = points[1].x - points[0].x;
    const dy = points[1].y - points[0].y;
    const distPx = Math.hypot(dx, dy);
    if (distPx > 0) {
      onChange((distPx / distCm).toFixed(2));
    }
  }, [mode, points, rulerCm, onChange]);

  const handleImageClick = (e: React.MouseEvent<HTMLImageElement>) => {
    if (mode !== 'ruler' || !imgRef.current) return;
    const rect = imgRef.current.getBoundingClientRect();
    const natW = imgRef.current.naturalWidth || rect.width;
    const natH = imgRef.current.naturalHeight || rect.height;
    setNaturalSize({ w: natW, h: natH });

    const x = ((e.clientX - rect.left) / rect.width) * natW;
    const y = ((e.clientY - rect.top) / rect.height) * natH;

    setPoints((prev) => (prev.length >= 2 ? [{ x, y }] : [...prev, { x, y }]));
  };

  const runCoinDetection = async (selectedCoin = coinType) => {
    if (!file) return;
    setDetecting(true);
    setCoinError(null);
    try {
      const res = await detectWoundScale(file, selectedCoin);
      setCoinResult(res);
      if (res.detected && res.pixels_per_cm) {
        onChange(String(res.pixels_per_cm));
      } else {
        setCoinError(res.message);
      }
    } catch (err) {
      setCoinError(err instanceof Error ? err.message : 'Coin detection failed.');
    } finally {
      setDetecting(false);
    }
  };

  const svgWidth = coinResult?.image_width || naturalSize?.w || 1000;
  const svgHeight = coinResult?.image_height || naturalSize?.h || 1000;

  return (
    <div className="rounded-xl border border-warm-200 bg-warm-50/60 p-3.5 space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="text-xs font-semibold text-charcoal-800 flex items-center gap-1.5">
          <Ruler className="h-3.5 w-3.5 text-tealcare-600" />
          Scale Calibration (Optional)
        </span>
        {value && (
          <span className="text-[11px] font-medium text-sage-800 bg-sage-100 border border-sage-200 rounded-full px-2.5 py-0.5">
            Active Scale: {value} px/cm
          </span>
        )}
      </div>

      {/* Mode Selector */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-1.5 text-xs">
        {(
          [
            ['none', 'None (Pixels)'],
            ['ruler', 'Ruler (2-Point)'],
            ['coin', 'Rupee Coin (Auto)'],
            ['manual', 'Manual px/cm'],
          ] as Array<[CalibrationMode, string]>
        ).map(([m, label]) => (
          <button
            key={m}
            type="button"
            onClick={() => handleModeChange(m)}
            className={`px-2.5 py-1.5 rounded-lg border text-center font-medium transition ${
              mode === m
                ? 'bg-tealcare-600 text-white border-tealcare-600'
                : 'bg-white text-charcoal-700 border-warm-200 hover:border-tealcare-400'
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      {mode === 'manual' && (
        <div>
          <input
            type="number"
            step="0.1"
            min="1"
            value={value}
            onChange={(e) => onChange(e.target.value)}
            placeholder="e.g., 45.0 (pixels per cm)"
            className="dv-input"
          />
        </div>
      )}

      {mode === 'coin' && (
        <div className="space-y-2.5">
          <div className="flex flex-wrap items-center gap-2">
            <select
              value={coinType}
              onChange={(e) => setCoinType(e.target.value)}
              className="dv-input flex-1 min-w-[160px]"
            >
              {COIN_OPTIONS.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.label}
                </option>
              ))}
            </select>
            <button
              type="button"
              disabled={!file || detecting}
              onClick={() => runCoinDetection()}
              className="dv-btn-secondary text-xs"
            >
              {detecting ? (
                <>
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                  Detecting...
                </>
              ) : (
                <>
                  <CircleDot className="h-3.5 w-3.5" />
                  Detect Coin
                </>
              )}
            </button>
          </div>
          {!file && (
            <p className="text-[11px] text-charcoal-500">
              Upload a wound photo with an Indian Rupee coin placed flat next to the wound, then click Detect Coin.
            </p>
          )}
          {coinError && (
            <p className="text-[11px] text-amber-800 bg-amber-50 border border-amber-200 rounded-lg px-2.5 py-1.5">
              {coinError}
            </p>
          )}
          {coinResult?.detected && (
            <p className="text-[11px] text-sage-800 bg-sage-50 border border-sage-200 rounded-lg px-2.5 py-1.5">
              {coinResult.message} Verify the green ring on the preview below matches the coin.
            </p>
          )}
        </div>
      )}

      {mode === 'ruler' && (
        <div className="space-y-2">
          <div className="flex flex-wrap items-center gap-2">
            <label className="text-[11px] font-medium text-charcoal-700">
              Distance between 2 clicks (cm):
            </label>
            <input
              type="number"
              step="0.1"
              min="0.5"
              value={rulerCm}
              onChange={(e) => setRulerCm(e.target.value)}
              className="dv-input w-24 py-1 text-xs"
            />
            {points.length > 0 && (
              <button
                type="button"
                onClick={() => {
                  setPoints([]);
                  onChange('');
                }}
                className="dv-btn-outline text-[11px] py-1 px-2"
              >
                <RotateCcw className="h-3 w-3" />
                Reset Points
              </button>
            )}
          </div>
          <p className="text-[11px] text-charcoal-500">
            {!file
              ? 'Upload a wound photo with a ruler beside the wound to mark 2 points.'
              : points.length === 0
              ? 'Click the start mark (e.g., 0 cm) on the ruler in the image below.'
              : points.length === 1
              ? `Click the end mark (e.g., ${rulerCm} cm) on the ruler.`
              : `2 points marked (${rulerCm} cm) -> ${value} px/cm. Click anywhere to re-measure.`}
          </p>
        </div>
      )}

      {/* Interactive Image Preview for Ruler / Coin */}
      {previewUrl && (mode === 'ruler' || mode === 'coin') && (
        <div className="relative inline-block max-w-full overflow-hidden rounded-lg border border-warm-300 bg-charcoal-900">
          <img
            ref={imgRef}
            src={previewUrl}
            alt="Calibration preview"
            onLoad={(e) =>
              setNaturalSize({
                w: e.currentTarget.naturalWidth,
                h: e.currentTarget.naturalHeight,
              })
            }
            onClick={handleImageClick}
            className={`max-h-72 w-auto object-contain block ${
              mode === 'ruler' ? 'cursor-crosshair' : ''
            }`}
          />
          <svg
            viewBox={`0 0 ${svgWidth} ${svgHeight}`}
            className="pointer-events-none absolute inset-0 h-full w-full"
            preserveAspectRatio="none"
          >
            {mode === 'coin' &&
              coinResult?.detected &&
              coinResult.cx !== null &&
              coinResult.cy !== null &&
              coinResult.radius_px !== null && (
                <circle
                  cx={coinResult.cx}
                  cy={coinResult.cy}
                  r={coinResult.radius_px}
                  fill="rgba(16, 185, 129, 0.15)"
                  stroke="#10b981"
                  strokeWidth={Math.max(3, svgWidth * 0.005)}
                />
              )}
            {mode === 'ruler' &&
              points.map((pt, idx) => (
                <circle
                  key={idx}
                  cx={pt.x}
                  cy={pt.y}
                  r={Math.max(5, svgWidth * 0.008)}
                  fill="#0d9488"
                  stroke="#ffffff"
                  strokeWidth={Math.max(2, svgWidth * 0.003)}
                />
              ))}
            {mode === 'ruler' && points.length === 2 && (
              <line
                x1={points[0].x}
                y1={points[0].y}
                x2={points[1].x}
                y2={points[1].y}
                stroke="#0d9488"
                strokeWidth={Math.max(3, svgWidth * 0.004)}
                strokeDasharray={`${Math.max(6, svgWidth * 0.01)},${Math.max(4, svgWidth * 0.006)}`}
              />
            )}
          </svg>
        </div>
      )}
    </div>
  );
};
