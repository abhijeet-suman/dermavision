import React, { useEffect, useRef, useState } from 'react';
import {
  AlertTriangle,
  ArrowLeft,
  ArrowRight,
  Camera,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  ClipboardPlus,
  HeartPulse,
  Info,
  Leaf,
  Loader2,
  ScanLine,
  Trash2,
  Upload,
  X,
} from 'lucide-react';
import { useApp } from '../context/AppContext';
import {
  createAssessment,
  fetchAdaptiveStep,
  fetchConditionKnowledge,
  updateAssessmentSymptoms,
} from '../services/backendApi';
import { MedicalDisclaimer } from '../components/MedicalDisclaimer';
import { BODY_PART_OPTIONS, DURATION_OPTIONS } from '../data/symptomQuestionnaire';
import {
  AdaptiveAnswerIn,
  AdaptiveStepResponse,
  DiseaseKnowledge,
  SkinAssessmentRecord,
} from '../types/dermavision';

const CONCERN_CHOICES = [
  'Skin disease or infection',
  'Rash or allergy',
  'Acne or pimples',
  'Pigmentation or spots',
  'Wound or injury',
  'Other skin concern',
  "I'm not sure — help me identify it",
];

const SYMPTOM_QUESTIONS = [
  { key: 'itching', label: 'Are you experiencing itching?' },
  { key: 'pain', label: 'Is there pain or tenderness?' },
  { key: 'redness_swelling', label: 'Is there redness or swelling?' },
  { key: 'discharge', label: 'Is there any bleeding or discharge?' },
  { key: 'size_increase', label: 'Is the affected area spreading or increasing in size?' },
  { key: 'recurrent', label: 'Have you experienced this before?' },
] as const;


const ALLOWED_IMAGE_TYPES = ['image/jpeg', 'image/png', 'image/webp'];

interface SkinAssessmentPageProps {
  isFirstTimeFlow?: boolean;
}

export const SkinAssessmentPage: React.FC<SkinAssessmentPageProps> = ({
  isFirstTimeFlow = false,
}) => {
  const {
    setActiveAssessmentResult,
    setView,
    refreshUser,
    logout,
    openTreatmentForCondition,
  } = useApp();

  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const streamRef = useRef<MediaStream | null>(null);

  const [step, setStep] = useState<1 | 2 | 3 | 4 | 5>(1);
  const [concernCategory, setConcernCategory] = useState<string>(CONCERN_CHOICES[0]);

  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string>('');
  const [imageValidation, setImageValidation] = useState<string | null>(null);
  const [cameraOpen, setCameraOpen] = useState(false);
  const [cameraError, setCameraError] = useState<string | null>(null);

  const [assessmentRecord, setAssessmentRecord] = useState<SkinAssessmentRecord | null>(null);
  const [selectedCondition, setSelectedCondition] = useState<string>('');

  const [bodyPart, setBodyPart] = useState<string>(BODY_PART_OPTIONS[0]);
  const [duration, setDuration] = useState<string>(DURATION_OPTIONS[1]);
  const [answers] = useState<Record<string, string>>({});
  const [conditionalAnswers, setConditionalAnswers] = useState<Record<string, string>>({});
  const [remediesOpen, setRemediesOpen] = useState(false);
  const [remedyKnowledge, setRemedyKnowledge] = useState<DiseaseKnowledge | null>(null);
  const [candidateKnowledgeMap, setCandidateKnowledgeMap] = useState<Record<string, DiseaseKnowledge>>({});
  const [remedyLoading, setRemedyLoading] = useState(false);
  const [remedyError, setRemedyError] = useState<string | null>(null);

  useEffect(() => {
    const rank1 = assessmentRecord?.analysis_result?.predicted_condition;
    if (step !== 5 || !rank1) {
      setRemedyKnowledge(null);
      setRemedyError(null);
      setRemedyLoading(false);
      return;
    }
    if (candidateKnowledgeMap[rank1]) {
      setRemedyKnowledge(candidateKnowledgeMap[rank1]);
      setRemedyError(null);
      setRemedyLoading(false);
      return;
    }
    setRemedyLoading(true);
    setRemedyError(null);
    fetchConditionKnowledge(rank1)
      .then((data) => setRemedyKnowledge(data))
      .catch((err) => {
        setRemedyKnowledge(null);
        setRemedyError(err instanceof Error ? err.message : 'Unable to load condition knowledge.');
      })
      .finally(() => setRemedyLoading(false));
  }, [step, assessmentRecord?.analysis_result?.predicted_condition]);
  const [otherSymptoms] = useState<string>('');

  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    return () => {
      stopCamera();
    };
  }, []);

  const stopCamera = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop());
      streamRef.current = null;
    }
  };

  const handleFilePicked = (file: File | null) => {
    setError(null);
    setImageValidation(null);
    if (!file) return;

    if (!ALLOWED_IMAGE_TYPES.includes(file.type)) {
      setError('Unsupported image format. Please upload a JPEG, PNG, or WebP photograph.');
      return;
    }
    if (file.size > 10 * 1024 * 1024) {
      setError('Image file is too large (max 10 MB). Please choose a smaller photograph.');
      return;
    }
    if (file.size < 10 * 1024) {
      setImageValidation('This file is very small and may be low resolution. A clear close-up works best.');
    }

    setSelectedFile(file);
    const reader = new FileReader();
    reader.onload = () => setPreviewUrl(typeof reader.result === 'string' ? reader.result : '');
    reader.readAsDataURL(file);
  };

  const openCamera = async () => {
    setCameraError(null);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' } });
      streamRef.current = stream;
      setCameraOpen(true);
      setTimeout(() => {
        if (videoRef.current) {
          videoRef.current.srcObject = stream;
          videoRef.current.play().catch(() => {});
        }
      }, 80);
    } catch {
      setCameraError('Camera access was unavailable or denied. You can upload an image from your device.');
    }
  };

  const capturePhoto = () => {
    const video = videoRef.current;
    if (!video) return;
    const canvas = document.createElement('canvas');
    canvas.width = video.videoWidth || 640;
    canvas.height = video.videoHeight || 480;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
    canvas.toBlob(
      (blob) => {
        if (!blob) return;
        const file = new File([blob], `camera-skin-${Date.now()}.jpg`, { type: 'image/jpeg' });
        handleFilePicked(file);
        stopCamera();
        setCameraOpen(false);
      },
      'image/jpeg',
      0.92,
    );
  };

  const handleAnalyseImage = async () => {
    if (!selectedFile) {
      setError('Please upload or capture a skin photograph before analysing.');
      return;
    }
    setSubmitting(true);
    setError(null);
    try {
      const formData = new FormData();
      formData.append('concern_category', concernCategory);
      formData.append('is_first_assessment', String(isFirstTimeFlow));
      formData.append('file', selectedFile);

      const created = await createAssessment(formData);
      setAssessmentRecord(created);
      setActiveAssessmentResult(created);
      const topCond =
        created.analysis_result?.predicted_condition ||
        created.analysis_result?.alternative_predictions?.[0]?.condition ||
        '';
      setSelectedCondition(topCond);

      const candidates: string[] = [];
      if (created.analysis_result?.predicted_condition) {
        candidates.push(created.analysis_result.predicted_condition);
      }
      for (const alt of created.analysis_result?.alternative_predictions || []) {
        if (alt.condition && !candidates.includes(alt.condition)) {
          candidates.push(alt.condition);
        }
        if (candidates.length >= 5) break;
      }
      setConditionalAnswers({});
      setAdaptiveAnswers([]);
      setAdaptiveState(null);
      setAdaptiveError(null);
      setStep4Stage('body_part');
      setCandidateKnowledgeMap({});
      if (candidates.length > 0) {
        void Promise.allSettled([
          ...candidates.map((c) =>
            fetchConditionKnowledge(c)
              .then((data) => {
                setCandidateKnowledgeMap((prev) => ({ ...prev, [c]: data }));
                if (c === topCond) {
                  setRemedyKnowledge(data);
                }
              })
              .catch(() => {}),
          ),
        ]);
      } else {
        setAdaptiveState(null);
      }

      if (isFirstTimeFlow) {
        await refreshUser();
      }
      setStep(3);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not analyse image.');
    } finally {
      setSubmitting(false);
    }
  };

  const [step4Stage, setStep4Stage] = useState<'body_part' | 'duration' | 'adaptive'>('body_part');
  const [adaptiveAnswers, setAdaptiveAnswers] = useState<AdaptiveAnswerIn[]>([]);
  const [adaptiveState, setAdaptiveState] = useState<AdaptiveStepResponse | null>(null);
  const [adaptiveLoading, setAdaptiveLoading] = useState(false);
  const [adaptiveError, setAdaptiveError] = useState<string | null>(null);

  const runAdaptiveStep = async (
    nextAnswers: AdaptiveAnswerIn[],
    predsOverride?: { condition: string; confidence: number }[],
    bodyPartOverride?: string,
    durationOverride?: string,
  ) => {
    const sourcePreds = (predsOverride ?? predictions).slice(0, 5);
    if (sourcePreds.length === 0) return;
    setAdaptiveLoading(true);
    setAdaptiveError(null);
    try {
      const res = await fetchAdaptiveStep({
        candidates: sourcePreds.map((p) => ({
          condition: p.condition,
          score: Number.isFinite(p.confidence) ? p.confidence : 0,
        })),
        answers: nextAnswers,
        body_part: bodyPartOverride ?? bodyPart,
        duration: durationOverride ?? duration,
        max_questions: 15,
        min_answers: 5,
      });
      setAdaptiveState(res);
    } catch (err) {
      setAdaptiveError(
        err instanceof Error ? err.message : 'Could not load adaptive symptom question.',
      );
    } finally {
      setAdaptiveLoading(false);
    }
  };

  const handleAdaptiveAnswer = (
    questionId: string,
    answer: 'Yes' | 'No' | 'Not sure' | 'Skip',
  ) => {
    if (adaptiveLoading) return;
    const nextAnswers = [...adaptiveAnswers, { question_id: questionId, answer }];
    setAdaptiveAnswers(nextAnswers);
    setConditionalAnswers((prev) => ({ ...prev, [questionId]: answer }));
    void runAdaptiveStep(nextAnswers);
  };

  const handleSaveSymptoms = async () => {
    if (!assessmentRecord) {
      setStep(5);
      return;
    }
    setSubmitting(true);
    setError(null);
    try {
      const payload: Record<string, unknown> = {
        body_part: bodyPart,
        duration,
        other_symptoms: otherSymptoms.trim() || null,
      };
      for (const q of SYMPTOM_QUESTIONS) {
        const val = answers[q.key];
        if (val && val !== 'Skip') {
          payload[q.key] = val;
        }
      }
      if (Object.keys(conditionalAnswers).length > 0) {
        payload.conditional_answers = conditionalAnswers;
      }
      const updated = await updateAssessmentSymptoms(assessmentRecord.id, payload);
      setAssessmentRecord(updated);
      setActiveAssessmentResult(updated);
      setStep(5);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not save symptoms.');
    } finally {
      setSubmitting(false);
    }
  };

  const ar = assessmentRecord?.analysis_result;
  const predictions = ar?.alternative_predictions || [];

  return (
    <div className={isFirstTimeFlow ? 'min-h-screen bg-warm-50 py-8 px-4' : 'space-y-6 max-w-4xl mx-auto'}>
      <div className={isFirstTimeFlow ? 'max-w-4xl mx-auto space-y-6' : 'space-y-6'}>
        {isFirstTimeFlow && (
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2.5">
              <div className="h-9 w-9 rounded-xl bg-sage-500 text-white flex items-center justify-center">
                <HeartPulse className="h-5 w-5" />
              </div>
              <div>
                <p className="text-sm font-semibold text-charcoal-900">DermaVision</p>
                <p className="text-[11px] text-charcoal-500">First Skin Assessment</p>
              </div>
            </div>
            <button type="button" onClick={logout} className="text-xs text-charcoal-500 hover:text-charcoal-900">
              Sign out
            </button>
          </div>
        )}

        <div className="dv-card p-6 sm:p-8 space-y-6">
          {/* Header & Stepper */}
          <div className="flex flex-wrap items-center justify-between gap-4 border-b border-warm-200 pb-4">
            <div>
              <h1 className="text-xl font-semibold text-charcoal-900">
                {isFirstTimeFlow ? 'Your First Skin Assessment' : 'New Skin Assessment'}
              </h1>
              <p className="text-xs text-charcoal-500 mt-0.5">
                Step {step} of 5 ·{' '}
                {step === 1
                  ? 'Primary Concern'
                  : step === 2
                    ? 'Upload Skin Photo'
                    : step === 3
                      ? 'Skin Classification Predictions'
                      : step === 4
                        ? 'Ask About Symptoms'
                        : 'Review & Select Prediction'}
              </p>
            </div>
            <div className="flex items-center gap-1.5">
              {[1, 2, 3, 4, 5].map((s) => (
                <div
                  key={s}
                  className={`h-2 w-7 rounded-full transition-colors ${
                    step >= s ? 'bg-sage-600' : 'bg-warm-200'
                  }`}
                />
              ))}
            </div>
          </div>

          <MedicalDisclaimer />

          {error && (
            <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
              {error}
            </div>
          )}

          {/* STEP 1: PRIMARY CONCERN */}
          {step === 1 && (
            <div className="space-y-5">
              <div>
                <h2 className="text-base font-semibold text-charcoal-900">
                  What would you like to examine today?
                </h2>
                <p className="text-xs text-charcoal-500 mt-1">
                  Select the option that best describes your primary skin concern.
                </p>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                {CONCERN_CHOICES.map((c) => {
                  const active = concernCategory === c;
                  return (
                    <button
                      key={c}
                      type="button"
                      onClick={() => setConcernCategory(c)}
                      className={`text-left rounded-xl border p-4 text-sm font-medium transition-all flex items-center justify-between ${
                        active
                          ? 'border-sage-600 bg-sage-50 text-sage-900'
                          : 'border-warm-200 bg-white text-charcoal-700 hover:border-sage-300'
                      }`}
                    >
                      <span>{c}</span>
                      {active && <CheckCircle2 className="h-4 w-4 text-sage-600 shrink-0" />}
                    </button>
                  );
                })}
              </div>

              <div className="flex items-center justify-between pt-2">
                {!isFirstTimeFlow ? (
                  <button type="button" onClick={() => setView('dashboard')} className="dv-btn-secondary">
                    <ArrowLeft className="h-4 w-4" /> Back
                  </button>
                ) : (
                  <span />
                )}
                <button type="button" onClick={() => setStep(2)} className="dv-btn-primary">
                  Continue <ArrowRight className="h-4 w-4" />
                </button>
              </div>
            </div>
          )}

          {/* STEP 2: UPLOAD SKIN PHOTO */}
          {step === 2 && (
            <div className="space-y-5">
              <div className="rounded-xl border border-warm-200 bg-warm-50 p-4 flex gap-3 text-xs text-charcoal-700">
                <Info className="h-4 w-4 text-tealcare-700 shrink-0 mt-0.5" />
                <p>
                  Upload a <strong>clear, well-lit, close-up</strong> photograph of the affected skin
                  area (JPEG, PNG, or WebP, max 10 MB). Avoid blurry or distant shots.
                </p>
              </div>

              {imageValidation && (
                <div className="rounded-xl border border-amber-200 bg-amber-50 px-4 py-2.5 text-xs text-amber-900">
                  {imageValidation}
                </div>
              )}

              {cameraError && (
                <div className="rounded-xl border border-amber-200 bg-amber-50 px-4 py-2.5 text-xs text-amber-900">
                  {cameraError}
                </div>
              )}

              {cameraOpen && (
                <div className="rounded-2xl border border-warm-200 bg-charcoal-900 p-4 space-y-3">
                  <video ref={videoRef} className="w-full max-h-72 rounded-xl object-cover" playsInline muted />
                  <div className="flex justify-end gap-2">
                    <button
                      type="button"
                      onClick={() => {
                        stopCamera();
                        setCameraOpen(false);
                      }}
                      className="dv-btn-secondary text-xs"
                    >
                      <X className="h-4 w-4" /> Cancel
                    </button>
                    <button type="button" onClick={capturePhoto} className="dv-btn-primary text-xs">
                      <Camera className="h-4 w-4" /> Capture Photo
                    </button>
                  </div>
                </div>
              )}

              {previewUrl ? (
                <div className="rounded-2xl border border-warm-200 bg-warm-50 p-4 space-y-3">
                  <img
                    src={previewUrl}
                    alt="Skin concern preview"
                    className="w-full max-h-80 object-contain rounded-xl bg-white"
                  />
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="text-xs text-charcoal-600">{selectedFile?.name}</span>
                    <button
                      type="button"
                      onClick={() => {
                        setSelectedFile(null);
                        setPreviewUrl('');
                        setImageValidation(null);
                      }}
                      className="dv-btn-secondary text-xs text-red-700 border-red-200 hover:bg-red-50"
                    >
                      <Trash2 className="h-3.5 w-3.5" /> Remove & Upload Another
                    </button>
                  </div>
                </div>
              ) : (
                <div className="rounded-2xl border-2 border-dashed border-warm-300 bg-warm-50/50 p-8 text-center space-y-4">
                  <div className="h-12 w-12 rounded-2xl bg-sage-50 text-sage-600 flex items-center justify-center mx-auto">
                    <ScanLine className="h-6 w-6" />
                  </div>
                  <div className="flex flex-wrap justify-center gap-3">
                    <input
                      ref={fileInputRef}
                      type="file"
                      accept="image/jpeg,image/png,image/webp"
                      className="hidden"
                      onChange={(e) => handleFilePicked(e.target.files?.[0] || null)}
                    />
                    <button
                      type="button"
                      onClick={() => fileInputRef.current?.click()}
                      className="dv-btn-primary text-xs sm:text-sm"
                    >
                      <Upload className="h-4 w-4" /> Upload Image
                    </button>
                    <button
                      type="button"
                      onClick={openCamera}
                      className="dv-btn-secondary text-xs sm:text-sm"
                    >
                      <Camera className="h-4 w-4" /> Use Camera
                    </button>
                  </div>
                </div>
              )}

              <div className="flex items-center justify-between pt-2">
                <button type="button" onClick={() => setStep(1)} className="dv-btn-secondary">
                  <ArrowLeft className="h-4 w-4" /> Back
                </button>
                <button
                  type="button"
                  onClick={handleAnalyseImage}
                  disabled={submitting || !selectedFile}
                  className="dv-btn-primary"
                >
                  {submitting ? (
                    <>
                      <Loader2 className="h-4 w-4 animate-spin" /> Analysing Image...
                    </>
                  ) : (
                    <>
                      Analyse Image <ArrowRight className="h-4 w-4" />
                    </>
                  )}
                </button>
              </div>
            </div>
          )}

          {/* STEP 3: SKIN CLASSIFICATION PREDICTIONS */}
          {step === 3 && (
            <div className="space-y-5">
              <div className="grid grid-cols-1 md:grid-cols-12 gap-6 items-start">
                <div className="md:col-span-4 space-y-2">
                  {previewUrl && (
                    <img
                      src={previewUrl}
                      alt="Uploaded skin concern"
                      className="w-full h-56 object-cover rounded-xl border border-warm-200 bg-warm-50"
                    />
                  )}
                  <p className="text-xs text-charcoal-500 text-center">
                    Concern: <strong className="text-charcoal-800">{concernCategory}</strong>
                  </p>
                </div>

                <div className="md:col-span-8 space-y-4">
                  {ar?.model_status === 'classified' ? (
                    <div>
                      <span className="inline-flex items-center rounded-full bg-sage-100 px-2.5 py-0.5 text-[11px] font-semibold text-sage-800">
                        Possible classification
                      </span>
                      <h2 className="mt-1.5 text-xl font-semibold text-charcoal-900">
                        {ar.predicted_condition}
                      </h2>
                      {ar.confidence_score !== null && (
                        <p className="mt-1 text-sm text-charcoal-600 tabular-nums">
                          Top Score:{' '}
                          <strong className="text-sage-700">
                            {(ar.confidence_score * 100).toFixed(1)}%
                          </strong>{' '}
                          <span className="text-xs text-charcoal-500">
                            (relative model score, not a confirmed medical probability)
                          </span>
                        </p>
                      )}
                    </div>
                  ) : (
                    <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 space-y-1.5">
                      <p className="text-sm font-semibold text-amber-900 flex items-center gap-2">
                        <AlertTriangle className="h-4 w-4 text-amber-700" />
                        Inconclusive classification
                      </p>
                      <p className="text-xs text-amber-900 leading-relaxed">
                        {ar?.limitations_note ||
                          'The model could not confidently classify this image. Candidate predictions are shown below for reference.'}
                      </p>
                    </div>
                  )}

                  {predictions.length > 0 && (
                    <div className="space-y-2">
                      <p className="text-xs font-semibold text-charcoal-700">
                        Top {Math.min(5, predictions.length)} Candidate Predictions
                      </p>
                      {predictions.slice(0, 5).map((pred, idx) => (
                        <div
                          key={idx}
                          className="rounded-xl border border-warm-200 bg-warm-50/50 px-3.5 py-2 text-xs space-y-1.5"
                        >
                          <div className="flex items-center justify-between gap-2">
                            <span className="font-medium text-charcoal-900">
                              {idx + 1}. {pred.condition}
                            </span>
                            <span className="font-semibold text-charcoal-800 tabular-nums">
                              {(pred.confidence * 100).toFixed(1)}%
                            </span>
                          </div>
                          <div className="h-1.5 w-full rounded-full bg-warm-200 overflow-hidden">
                            <div
                              className={`h-full rounded-full ${
                                ar?.model_status === 'classified' ? 'bg-sage-600' : 'bg-amber-500'
                              }`}
                              style={{ width: `${Math.min(100, Math.max(2, pred.confidence * 100))}%` }}
                            />
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>

              <div className="flex items-center justify-between pt-2">
                <button type="button" onClick={() => setStep(2)} className="dv-btn-secondary">
                  <ArrowLeft className="h-4 w-4" /> Upload Different Photo
                </button>
                <button type="button" onClick={() => setStep(4)} className="dv-btn-primary">
                  Continue to Symptoms <ArrowRight className="h-4 w-4" />
                </button>
              </div>
            </div>
          )}

          {/* STEP 4: ASK ABOUT SYMPTOMS */}
          {step === 4 && (
            <div className="space-y-5">
              <div className="rounded-xl border border-warm-200 bg-warm-50 p-3.5 text-xs text-charcoal-700 flex gap-2.5">
                <Info className="h-4 w-4 text-tealcare-700 shrink-0 mt-0.5" />
                <p>
                  Your symptom answers are saved with this assessment for your personal record and
                  doctor review. They do <strong>not</strong> alter the raw visual-model prediction,
                  but they contribute to your combined assessment ranking.
                </p>
              </div>

              {step4Stage === 'body_part' && (
                <div className="rounded-xl border border-sage-200 bg-sage-50/40 p-5 space-y-4">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-semibold text-sage-800">Question 1</span>
                  </div>
                  <p className="text-sm font-medium text-charcoal-900">
                    Which body part is affected?
                  </p>
                  <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
                    {BODY_PART_OPTIONS.map((bp) => (
                      <button
                        key={bp}
                        type="button"
                        onClick={() => {
                          setBodyPart(bp);
                          setStep4Stage('duration');
                        }}
                        className={`rounded-lg border px-3 py-2 text-xs text-left transition ${
                          bodyPart === bp
                            ? 'border-sage-600 bg-sage-100 text-sage-900 font-semibold'
                            : 'border-warm-200 bg-white text-charcoal-800 hover:border-sage-300'
                        }`}
                      >
                        {bp}
                      </button>
                    ))}
                  </div>
                </div>
              )}

              {step4Stage === 'duration' && (
                <div className="rounded-xl border border-sage-200 bg-sage-50/40 p-5 space-y-4">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-semibold text-sage-800">Question 2</span>
                    <button
                      type="button"
                      onClick={() => setStep4Stage('body_part')}
                      className="text-xs text-charcoal-600 hover:text-charcoal-900 underline"
                    >
                      Back
                    </button>
                  </div>
                  <p className="text-sm font-medium text-charcoal-900">
                    How long have you noticed the problem?
                  </p>
                  <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
                    {DURATION_OPTIONS.map((d) => (
                      <button
                        key={d}
                        type="button"
                        onClick={() => {
                          setDuration(d);
                          setStep4Stage('adaptive');
                          void runAdaptiveStep(adaptiveAnswers, undefined, bodyPart, d);
                        }}
                        className={`rounded-lg border px-3 py-2 text-xs text-left transition ${
                          duration === d
                            ? 'border-sage-600 bg-sage-100 text-sage-900 font-semibold'
                            : 'border-warm-200 bg-white text-charcoal-800 hover:border-sage-300'
                        }`}
                      >
                        {d}
                      </button>
                    ))}
                  </div>
                </div>
              )}

              {step4Stage === 'adaptive' && (
                <div className="space-y-4">
                  {adaptiveError && (
                    <div className="rounded-xl border border-amber-200 bg-amber-50 p-3.5 text-xs text-amber-900 flex items-center justify-between gap-3">
                      <span>{adaptiveError}</span>
                      <button
                        type="button"
                        onClick={() => void runAdaptiveStep(adaptiveAnswers)}
                        className="dv-btn-secondary py-1 px-2.5 text-xs shrink-0"
                      >
                        Retry
                      </button>
                    </div>
                  )}

                  {adaptiveLoading && !adaptiveState && (
                    <div className="rounded-xl border border-sage-200 bg-sage-50/40 p-5 flex items-center gap-2.5 text-xs text-charcoal-700">
                      <Loader2 className="h-4 w-4 animate-spin text-sage-600" />
                      Preparing your next symptom question...
                    </div>
                  )}

                  {adaptiveState && (
                    <div className="rounded-xl border border-sage-200 bg-sage-50/40 p-5 space-y-4">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="text-xs font-semibold text-sage-800">
                          {adaptiveState.is_complete
                            ? adaptiveState.stop_reason === 'insufficient_knowledge' ||
                              adaptiveState.knowledge_coverage === 'insufficient'
                              ? 'Insufficient symptom knowledge to narrow further'
                              : 'Symptom assessment complete'
                            : `Question ${3 + adaptiveState.questions_asked}`}
                        </span>
                        <button
                          type="button"
                          disabled={adaptiveLoading}
                          onClick={() => {
                            if (adaptiveAnswers.length > 0) {
                              const prevAnswers = adaptiveAnswers.slice(0, -1);
                              setAdaptiveAnswers(prevAnswers);
                              void runAdaptiveStep(prevAnswers);
                            } else {
                              setStep4Stage('duration');
                            }
                          }}
                          className="text-xs text-charcoal-600 hover:text-charcoal-900 underline disabled:opacity-50"
                        >
                          Back
                        </button>
                      </div>

                      {!adaptiveState.is_complete && adaptiveState.next_question ? (
                        <div className="space-y-3">
                          <p className="text-sm font-medium text-charcoal-900">
                            {adaptiveState.next_question.prompt}
                          </p>
                          {adaptiveState.next_question.is_red_flag && (
                            <span className="inline-block rounded-full bg-rose-100 px-2 py-0.5 text-[10px] font-semibold text-rose-800">
                              Important safety question
                            </span>
                          )}
                          <div className="flex flex-wrap gap-2">
                            {(['Yes', 'No', 'Not sure', 'Skip'] as const).map((opt) => (
                              <button
                                key={opt}
                                type="button"
                                disabled={adaptiveLoading}
                                onClick={() =>
                                  handleAdaptiveAnswer(adaptiveState.next_question!.id, opt)
                                }
                                className="dv-btn-secondary py-1.5 px-3 text-xs disabled:opacity-50"
                              >
                                {opt}
                              </button>
                            ))}
                          </div>
                        </div>
                      ) : (
                        <div className="space-y-2">
                          {adaptiveState.stop_reason === 'insufficient_knowledge' ||
                          adaptiveState.knowledge_coverage === 'insufficient' ? (
                            <p className="text-xs text-amber-900">
                              There is insufficient documented symptom knowledge to narrow down these candidates further. Click <strong>Save &amp; Continue</strong> below to review your results.
                            </p>
                          ) : (
                            <p className="text-xs text-charcoal-700">
                              Thank you. Click <strong>Save &amp; Continue</strong> below to review your combined visual and symptom summary.
                            </p>
                          )}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              )}

              <div className="flex items-center justify-between pt-2">
                <button type="button" onClick={() => setStep(3)} className="dv-btn-secondary">
                  <ArrowLeft className="h-4 w-4" /> Back
                </button>
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={() => setStep(5)}
                    className="dv-btn-outline text-xs sm:text-sm"
                  >
                    Skip to Results
                  </button>
                  <button
                    type="button"
                    onClick={handleSaveSymptoms}
                    disabled={submitting}
                    className="dv-btn-primary"
                  >
                  {submitting ? (
                    <>
                      <Loader2 className="h-4 w-4 animate-spin" /> Saving...
                    </>
                  ) : (
                    <>
                      Review Assessment <ArrowRight className="h-4 w-4" />
                    </>
                  )}
                </button>
                </div>
              </div>
            </div>
          )}

          {/* STEP 5: REVIEW AND SELECT A PREDICTION */}
          {step === 5 && (
            <div className="space-y-5">
              <div>
                <h2 className="text-base font-semibold text-charcoal-900">
                  Review Predictions & Recorded Symptoms
                </h2>
                <p className="text-xs text-charcoal-500 mt-1">
                  Select a candidate condition below to explore general care guidance or natural remedies.
                </p>
              </div>

              {adaptiveState && adaptiveState.ranked_candidates.length > 0 && (
                <div className="rounded-xl border border-sage-200 bg-sage-50/50 p-4 space-y-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <h3 className="text-xs font-semibold uppercase tracking-wide text-sage-800">
                      Combined Visual &amp; Symptom Summary
                    </h3>
                    <span className="text-[11px] text-charcoal-500">
                      Not a confirmed diagnosis
                    </span>
                  </div>

                  {(adaptiveState.reported_red_flags?.length ?? 0) > 0 && (
                    <div className="rounded-lg border border-rose-200 bg-rose-50 p-3 space-y-1">
                      <p className="text-xs font-semibold text-rose-900 flex items-center gap-1.5">
                        <AlertTriangle className="h-3.5 w-3.5 text-rose-700" />
                        Red Flags You Reported
                      </p>
                      <ul className="list-disc pl-4 text-xs text-rose-900 space-y-0.5">
                        {adaptiveState.reported_red_flags!.map((w, i) => (
                          <li key={i}>{w}</li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {(adaptiveState.candidate_watch_warnings?.length ?? 0) > 0 && (
                    <div className="rounded-lg border border-amber-200 bg-amber-50 p-3 space-y-1">
                      <p className="text-xs font-semibold text-amber-900 flex items-center gap-1.5">
                        <AlertTriangle className="h-3.5 w-3.5 text-amber-700" />
                        Warning Signs to Watch For
                      </p>
                      <ul className="list-disc pl-4 text-xs text-amber-900 space-y-0.5">
                        {adaptiveState.candidate_watch_warnings!.map((w, i) => (
                          <li key={i}>{w}</li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {adaptiveState.knowledge_coverage === 'insufficient' && (
                    <div className="rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-900">
                      Symptom knowledge is incomplete for one or more candidates. Please consult a healthcare professional.
                    </div>
                  )}

                  <div className="rounded-lg border border-sage-200 bg-white p-4 space-y-2">
                    <p className="text-[11px] font-semibold uppercase tracking-wide text-sage-700">
                      Top Predicted Condition
                    </p>
                    <p className="text-[21px] leading-snug font-bold text-charcoal-900">
                      {adaptiveState.ranked_candidates[0].condition}
                    </p>
                    <p className="text-[11px] text-charcoal-500">
                      AI prediction — not a confirmed medical diagnosis.
                    </p>
                    {adaptiveState.ranked_candidates[0].supporting_question_ids.length > 0 && (
                      <p className="text-xs text-emerald-800">
                        <strong>Supporting symptom answers:</strong>{' '}
                        {adaptiveState.ranked_candidates[0].supporting_question_ids.length}
                      </p>
                    )}
                    {adaptiveState.ranked_candidates[0].conflicting_question_ids.length > 0 && (
                      <p className="text-xs text-amber-800">
                        <strong>Conflicting symptom answers:</strong>{' '}
                        {adaptiveState.ranked_candidates[0].conflicting_question_ids.length}
                      </p>
                    )}
                  </div>

                  {adaptiveState.ranked_candidates.length > 1 && (
                    <div className="space-y-1">
                      <p className="text-[11px] font-semibold text-charcoal-700">
                        Other Plausible Candidates:
                      </p>
                      <div className="flex flex-wrap gap-1.5">
                        {adaptiveState.ranked_candidates.slice(1).map((c) => (
                          <span
                            key={c.condition}
                            className="rounded-full border border-warm-200 bg-white px-2.5 py-0.5 text-[11px] text-charcoal-700"
                          >
                            {c.condition}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              )}

              {assessmentRecord?.alignment && (
                <div className="rounded-xl border border-warm-200 bg-warm-50/70 p-4 space-y-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <h3 className="text-xs font-semibold uppercase tracking-wide text-charcoal-700">
                      Image &amp; Symptom Alignment
                    </h3>
                    <span className="rounded-full bg-white border border-warm-200 px-2.5 py-0.5 text-[11px] font-semibold text-charcoal-800 capitalize">
                      {assessmentRecord.alignment.alignment_status.replace(/_/g, ' ')}
                    </span>
                  </div>
                  <p className="text-xs text-charcoal-800">{assessmentRecord.alignment.summary}</p>

                  {assessmentRecord.alignment.candidates.length > 0 && (
                    <div className="space-y-1.5">
                      {assessmentRecord.alignment.candidates.map((c) => (
                        <div
                          key={`${c.role}-${c.condition_label}`}
                          className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-warm-200 bg-white px-3 py-2 text-xs"
                        >
                          <span className="font-medium text-charcoal-900">
                            {c.condition_label}{' '}
                            <span className="text-[11px] font-normal text-charcoal-500">
                              ({c.role})
                            </span>
                          </span>
                          <span className="text-[11px] font-medium text-charcoal-700 capitalize">
                            {c.supported
                              ? c.alignment_status.replace(/_/g, ' ')
                              : 'Unsupported'}
                          </span>
                        </div>
                      ))}
                    </div>
                  )}

                  {assessmentRecord.alignment.medical_warnings.length > 0 && (
                    <div className="rounded-lg border border-rose-200 bg-rose-50 p-3 space-y-1">
                      <p className="text-xs font-semibold text-rose-900">Medical Warnings</p>
                      <ul className="list-disc pl-4 space-y-0.5 text-[11px] text-rose-900">
                        {assessmentRecord.alignment.medical_warnings.map((w, i) => (
                          <li key={i}>{w}</li>
                        ))}
                      </ul>
                    </div>
                  )}

                  <p className="text-[11px] text-charcoal-500">
                    {assessmentRecord.alignment.uncertainty_note}
                  </p>
                </div>
              )}

              {predictions.length > 0 && (
                <div className="space-y-2">
                  {predictions.map((pred, idx) => {
                    const isSelected = selectedCondition === pred.condition;
                    return (
                      <button
                        key={idx}
                        type="button"
                        onClick={() => setSelectedCondition(pred.condition)}
                        className={`w-full text-left rounded-xl border p-3.5 text-xs space-y-1.5 transition-all ${
                          isSelected
                            ? 'border-sage-600 bg-sage-50'
                            : 'border-warm-200 bg-white hover:border-sage-300'
                        }`}
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-semibold text-charcoal-900">
                            {idx + 1}. {pred.condition}
                          </span>
                          <span className="font-semibold text-sage-700 tabular-nums">
                            {(pred.confidence * 100).toFixed(1)}%
                          </span>
                        </div>
                        <div className="h-1.5 w-full rounded-full bg-warm-200 overflow-hidden">
                          <div
                            className="h-full rounded-full bg-sage-600"
                            style={{ width: `${Math.min(100, Math.max(2, pred.confidence * 100))}%` }}
                          />
                        </div>
                      </button>
                    );
                  })}
                </div>
              )}

              <div className="rounded-xl border border-warm-200 bg-warm-50 p-4 text-xs space-y-1.5">
                <p className="font-semibold text-charcoal-800">Recorded Context</p>
                <p className="text-charcoal-600">
                  Concern: <strong>{concernCategory}</strong> · Body Part: <strong>{bodyPart}</strong> · Duration:{' '}
                  <strong>{duration}</strong>
                </p>
                {Object.entries(answers).filter(([, v]) => v && v !== 'Skip').length > 0 && (
                  <p className="text-charcoal-600">
                    Symptoms:{' '}
                    {Object.entries(answers)
                      .filter(([, v]) => v && v !== 'Skip')
                      .map(([k, v]) => `${k.replace('_', ' ')}: ${v}`)
                      .join(' · ')}
                  </p>
                )}
              </div>

              {/* Natural Remedies & Self-Care (Expandable Accordion for Rank 1) */}
              <div className="rounded-xl border border-warm-200 bg-white overflow-hidden">
                <button
                  type="button"
                  aria-expanded={remediesOpen}
                  aria-controls="step5-remedies-accordion-panel"
                  onClick={() => setRemediesOpen((prev) => !prev)}
                  className="w-full p-4 flex items-center justify-between gap-3 text-left hover:bg-warm-50/60 transition-colors"
                >
                  <div className="flex items-center gap-2.5 min-w-0">
                    <Leaf className="h-4 w-4 text-sage-600 shrink-0" />
                    <div className="min-w-0">
                      <h3 className="text-sm font-semibold text-charcoal-900">
                        Natural Remedies &amp; Self-Care
                      </h3>
                      {ar?.predicted_condition && (
                        <p className="text-xs text-charcoal-500 truncate">
                          For top predicted condition: {ar.predicted_condition}
                        </p>
                      )}
                    </div>
                  </div>
                  {remediesOpen ? (
                    <ChevronUp className="h-4 w-4 text-charcoal-500 shrink-0" />
                  ) : (
                    <ChevronDown className="h-4 w-4 text-charcoal-500 shrink-0" />
                  )}
                </button>

                {remediesOpen && (
                  <div
                    id="step5-remedies-accordion-panel"
                    className="px-4 pb-4 pt-2 space-y-3 border-t border-warm-200"
                  >
                    {!ar?.predicted_condition ? (
                      <p className="text-xs text-charcoal-600">
                        No primary condition prediction is available for this assessment, so no condition-specific home remedies are shown.
                      </p>
                    ) : remedyLoading ? (
                      <p className="text-xs text-charcoal-600">Loading supportive care information...</p>
                    ) : remedyError || !remedyKnowledge ? (
                      <p className="text-xs text-charcoal-600">
                        Condition-specific natural remedy information is unavailable for this assessment. Please consult a qualified dermatologist before trying any home remedies.
                      </p>
                    ) : remedyKnowledge.remedy_safety?.safety_blocked ||
                      remedyKnowledge.is_cancer_or_precancerous ||
                      ar?.requires_urgent_care ? (
                      <div className="rounded-xl border border-rose-200 bg-rose-50 p-3.5 text-xs text-rose-900 space-y-1">
                        <p className="font-semibold">Medical Evaluation Required</p>
                        <p>
                          {remedyKnowledge.remedy_safety?.message ||
                            `Home or natural remedies are not appropriate for ${remedyKnowledge.name} or potentially high-risk lesions. Please seek prompt evaluation by a qualified dermatologist or healthcare professional.`}
                        </p>
                      </div>
                    ) : remedyKnowledge.remedies.filter((r) => r.is_appropriate).length === 0 ? (
                      <p className="text-xs text-charcoal-600">
                        No appropriate home remedies are listed for {remedyKnowledge.name}. Follow standard medical guidance.
                      </p>
                    ) : (
                      <div className="space-y-2.5">
                        {remedyKnowledge.remedies
                          .filter((r) => r.is_appropriate)
                          .map((rem) => (
                            <div
                              key={rem.id}
                              className="rounded-xl border border-warm-200 bg-warm-50/50 p-3.5 space-y-1.5 text-xs"
                            >
                              <div className="flex flex-wrap items-center justify-between gap-2">
                                <h4 className="font-semibold text-charcoal-900">{rem.remedy_name}</h4>
                                <span className="rounded-full bg-sage-50 border border-sage-200 px-2.5 py-0.5 text-[11px] font-medium text-sage-800">
                                  {rem.evidence_level}
                                </span>
                              </div>
                              <p className="text-charcoal-700">
                                <strong>May help with:</strong> {rem.helps_with}
                              </p>
                              <p className="text-charcoal-700">
                                <strong>General usage:</strong> {rem.general_usage}
                              </p>
                              <p className="text-charcoal-700">
                                <strong>Irritation / allergy risks:</strong> {rem.irritation_allergy_risks}
                              </p>
                              <p className="text-charcoal-700">
                                <strong>Who should avoid:</strong> {rem.who_should_avoid}
                              </p>
                              <p className="text-amber-900">
                                <strong>When to seek medical attention:</strong> {rem.when_to_seek_medical_attention}
                              </p>
                              <p className="text-[11px] text-charcoal-500">
                                Source:{' '}
                                <a
                                  href={rem.source_url}
                                  target="_blank"
                                  rel="noreferrer"
                                  className="underline hover:text-sage-700"
                                >
                                  {rem.source_name}
                                </a>
                              </p>
                            </div>
                          ))}
                      </div>
                    )}
                  </div>
                )}
              </div>

              <div className="flex flex-wrap items-center justify-between gap-3 pt-2">
                <div className="flex flex-wrap gap-2">
                  <button
                    type="button"
                    onClick={() => setStep(4)}
                    className="dv-btn-secondary text-xs"
                  >
                    <ArrowLeft className="h-4 w-4" /> Back to Symptoms
                  </button>
                  {selectedCondition && (
                    <button
                      type="button"
                      onClick={() => openTreatmentForCondition(selectedCondition)}
                      className="dv-btn-secondary text-xs"
                    >
                      <ClipboardPlus className="h-4 w-4" /> Treatment & Care
                    </button>
                  )}
                </div>
                <button
                  type="button"
                  onClick={() => setView('assessment-results')}
                  className="dv-btn-primary text-xs sm:text-sm"
                >
                  View Full Summary & PDF <ArrowRight className="h-4 w-4" />
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
