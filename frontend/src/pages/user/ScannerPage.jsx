import React, { useState, useRef, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Camera,
  Upload,
  Sparkles,
  ArrowRight,
  AlertTriangle,
  CheckCircle2,
  MapPin,
  PackagePlus,
  RefreshCw,
  Edit3,
} from 'lucide-react';
import { aiAPI, categoriesAPI } from '../../services/api';
import { CATEGORY_ICONS, CATEGORY_LABELS, formatCategoryLabel } from '../../utils/constants';
import { HazardBadge } from '../../components/StatusBadge';
import { ErrorAlert } from '../../components/LoadingState';

export default function ScannerPage() {
  const navigate = useNavigate();
  const [inputMode, setInputMode] = useState('upload'); // 'upload' | 'camera'
  const [selectedFile, setSelectedFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState(null);
  const [smartCrop, setSmartCrop] = useState(false);
  const [photoConsent, setPhotoConsent] = useState(false);
  const [scanning, setScanning] = useState(false);
  const [error, setError] = useState(null);
  const [result, setResult] = useState(null);
  const [showGuidance, setShowGuidance] = useState(false);
  const [categories, setCategories] = useState(Object.keys(CATEGORY_LABELS));
  const [manualCategory, setManualCategory] = useState('');
  const [correcting, setCorrecting] = useState(false);
  const [correctionSaved, setCorrectionSaved] = useState(false);

  // Camera state
  const videoRef = useRef(null);
  const streamRef = useRef(null);
  const [cameraActive, setCameraActive] = useState(false);
  const [cameraError, setCameraError] = useState(null);

  useEffect(() => {
    categoriesAPI
      .list()
      .then(({ data }) => {
        if (Array.isArray(data) && data.length > 0) {
          setCategories(data.map((c) => c.slug));
        }
      })
      .catch(() => {});

    return () => {
      stopCamera();
    };
  }, []);

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  const stopCamera = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop());
      streamRef.current = null;
    }
    setCameraActive(false);
  };

  const startCamera = async () => {
    setCameraError(null);
    if (!navigator.mediaDevices?.getUserMedia) {
      setCameraError('Camera API is unavailable in this browser or context. Please upload an image file instead.');
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: 'environment' },
        audio: false,
      });
      streamRef.current = stream;
      setCameraActive(true);
      setTimeout(() => {
        if (videoRef.current) {
          videoRef.current.srcObject = stream;
        }
      }, 50);
    } catch {
      setCameraError('Unable to access camera (permission denied or no camera detected). Use File Upload instead.');
    }
  };

  const capturePhoto = () => {
    if (!videoRef.current) return;
    const video = videoRef.current;
    const canvas = document.createElement('canvas');
    canvas.width = video.videoWidth || 640;
    canvas.height = video.videoHeight || 480;
    const ctx = canvas.getContext('2d');
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
    canvas.toBlob(
      (blob) => {
        if (!blob) return;
        const file = new File([blob], `camera_capture_${Date.now()}.jpg`, { type: 'image/jpeg' });
        setSelectedFile(file);
        setPreviewUrl(URL.createObjectURL(blob));
        setResult(null);
        setShowGuidance(false);
        setCorrectionSaved(false);
        stopCamera();
      },
      'image/jpeg',
      0.9
    );
  };

  const handleFileChange = (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setError(null);
    setResult(null);
    setShowGuidance(false);
    setCorrectionSaved(false);
    setSelectedFile(file);
    setPreviewUrl(URL.createObjectURL(file));
  };

  const handleAnalyze = async () => {
    if (!selectedFile) {
      setError('Please upload or capture an image first.');
      return;
    }
    setScanning(true);
    setError(null);
    setShowGuidance(false);
    setCorrectionSaved(false);
    try {
      const formData = new FormData();
      formData.append('file', selectedFile);
      const { data } = await aiAPI.predict(formData, {
        center_crop_fraction: smartCrop ? 0.65 : 1.0,
        photo_consent: photoConsent,
        save_scan: true,
      });
      setResult(data);
      setManualCategory(data.category || 'other');
    } catch (err) {
      setError(err.response?.data?.detail || 'AI classification failed. Please try a valid JPG, PNG, or WebP image.');
    } finally {
      setScanning(false);
    }
  };

  const handleManualCorrection = async () => {
    if (!manualCategory || !result) return;
    if (!result.scan_id) {
      // Fallback update in UI if scan wasn't persisted
      setResult((prev) => ({
        ...prev,
        category: manualCategory,
        display_name: formatCategoryLabel(manualCategory),
        requires_manual_selection: false,
      }));
      setCorrectionSaved(true);
      return;
    }
    setCorrecting(true);
    try {
      const { data } = await aiAPI.correctScan(result.scan_id, {
        corrected_category: manualCategory,
      });
      setResult((prev) => ({
        ...prev,
        category: data.category,
        display_name: data.display_name,
        hazard_level: data.hazard_level,
        guidance: data.guidance,
        guidance_obj: data.guidance_obj,
        manual_corrected: true,
        requires_manual_selection: false,
      }));
      setCorrectionSaved(true);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to apply manual correction.');
    } finally {
      setCorrecting(false);
    }
  };

  const guidanceObj = result?.guidance_obj || {};

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold text-slate-900">AI E-Waste Scanner</h1>
        <p className="text-sm text-slate-600">
          Upload or photograph an electronic item to identify its category, safety hazards, and disposal instructions.
        </p>
      </div>

      {error && <ErrorAlert message={error} />}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Left: Input & Controls */}
        <div className="lg:col-span-5 bg-white rounded-2xl border border-slate-200 p-5 shadow-sm space-y-4">
          <div className="grid grid-cols-2 gap-2 p-1 rounded-xl bg-slate-100">
            <button
              type="button"
              onClick={() => {
                stopCamera();
                setInputMode('upload');
              }}
              className={`flex items-center justify-center gap-2 py-2 rounded-lg text-xs font-semibold transition-all ${
                inputMode === 'upload' ? 'bg-white text-forest-900 shadow-sm' : 'text-slate-600'
              }`}
            >
              <Upload className="w-4 h-4" />
              Upload File
            </button>
            <button
              type="button"
              onClick={() => {
                setInputMode('camera');
                startCamera();
              }}
              className={`flex items-center justify-center gap-2 py-2 rounded-lg text-xs font-semibold transition-all ${
                inputMode === 'camera' ? 'bg-white text-forest-900 shadow-sm' : 'text-slate-600'
              }`}
            >
              <Camera className="w-4 h-4" />
              Use Camera
            </button>
          </div>

          {inputMode === 'upload' ? (
            <label className="block cursor-pointer rounded-2xl border-2 border-dashed border-slate-300 hover:border-emerald-500 bg-slate-50 p-6 text-center transition-colors">
              <Upload className="w-8 h-8 text-emerald-600 mx-auto mb-2" />
              <p className="text-sm font-semibold text-slate-800">Click to select an e-waste photo</p>
              <p className="text-xs text-slate-500 mt-1">JPG, PNG, or WebP up to 10 MB</p>
              <input
                type="file"
                accept=".jpg,.jpeg,.png,.webp,image/jpeg,image/png,image/webp"
                onChange={handleFileChange}
                className="hidden"
              />
            </label>
          ) : (
            <div className="space-y-3">
              {cameraError && (
                <div className="rounded-xl bg-amber-50 border border-amber-200 p-3 text-xs text-amber-800">
                  {cameraError}
                </div>
              )}
              {cameraActive ? (
                <div className="space-y-2">
                  <video
                    ref={videoRef}
                    autoPlay
                    playsInline
                    className="w-full rounded-xl bg-slate-900 aspect-video object-cover"
                  />
                  <div className="flex gap-2">
                    <button
                      type="button"
                      onClick={capturePhoto}
                      className="flex-1 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-sm font-semibold"
                    >
                      Capture Photo
                    </button>
                    <button
                      type="button"
                      onClick={stopCamera}
                      className="px-4 py-2.5 rounded-xl border border-slate-300 text-xs font-semibold text-slate-700"
                    >
                      Stop
                    </button>
                  </div>
                </div>
              ) : (
                <button
                  type="button"
                  onClick={startCamera}
                  className="w-full py-3 rounded-xl border border-slate-300 text-sm font-semibold text-slate-700 hover:bg-slate-50"
                >
                  Enable Device Camera
                </button>
              )}
            </div>
          )}

          {previewUrl && (
            <div className="space-y-3">
              <div className="rounded-xl overflow-hidden border border-slate-200 bg-slate-100">
                <img src={previewUrl} alt="Selected e-waste preview" className="w-full max-h-64 object-contain" />
              </div>

              <div className="space-y-2 pt-1 text-xs text-slate-700">
                <label className="flex items-center gap-2 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={smartCrop}
                    onChange={(e) => setSmartCrop(e.target.checked)}
                    className="rounded text-emerald-600 focus:ring-emerald-500"
                  />
                  <span>Focus center crop (65%) for wide table photos</span>
                </label>
                <label className="flex items-center gap-2 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={photoConsent}
                    onChange={(e) => setPhotoConsent(e.target.checked)}
                    className="rounded text-emerald-600 focus:ring-emerald-500"
                  />
                  <span>Consent to temporarily store a metadata-stripped photo for pickup verification (optional)</span>
                </label>
              </div>

              <button
                type="button"
                onClick={handleAnalyze}
                disabled={scanning}
                className="w-full inline-flex items-center justify-center gap-2 py-3 rounded-xl bg-forest-900 hover:bg-forest-800 disabled:opacity-60 text-white font-semibold text-sm shadow-sm transition-colors"
              >
                {scanning ? <RefreshCw className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
                {scanning ? 'Running EfficientNet AI...' : 'Identify E-Waste'}
              </button>
            </div>
          )}
        </div>

        {/* Right: Detection Result & Disposal Guidance */}
        <div className="lg:col-span-7 space-y-5">
          {!result ? (
            <div className="rounded-2xl bg-white border border-slate-200 p-10 text-center">
              <div className="w-12 h-12 rounded-full bg-emerald-50 text-emerald-700 flex items-center justify-center mx-auto mb-3">
                <Sparkles className="w-6 h-6" />
              </div>
              <h2 className="text-base font-bold text-slate-900">Ready for AI Inspection</h2>
              <p className="text-sm text-slate-500 mt-1 max-w-md mx-auto">
                Upload an image or take a photo on the left, then click Identify E-Waste to see the calibrated category prediction and India E-Waste Rules 2022 disposal guidance.
              </p>
            </div>
          ) : (
            <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-5">
              {/* Prediction Header */}
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-slate-100 pb-4">
                <div className="flex items-center gap-3.5">
                  <span className="text-4xl">{CATEGORY_ICONS[result.category] || '📦'}</span>
                  <div>
                    <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                      {result.manual_corrected
                        ? 'Manually Corrected Category'
                        : result.manual_fallback_only
                        ? 'Manual Selection Mode'
                        : 'AI Classification Result'}
                    </p>
                    <h2 className="text-xl font-extrabold text-slate-900">
                      {result.display_name || formatCategoryLabel(result.category)}
                    </h2>
                    <div className="mt-1 flex items-center gap-2 flex-wrap">
                      <HazardBadge level={result.hazard_level} />
                      {!result.manual_fallback_only && (
                        <span className="text-xs font-semibold px-2.5 py-0.5 rounded-full bg-slate-100 text-slate-700">
                          Confidence: {((result.confidence || 0) * 100).toFixed(1)}%
                        </span>
                      )}
                    </div>
                  </div>
                </div>
              </div>

              {/* Low-Confidence or Missing-Model Safeguard Alert */}
              {(result.requires_manual_selection || result.manual_fallback_only) && (
                <div className="rounded-xl bg-amber-50 border border-amber-200 p-4 flex items-start gap-3">
                  <AlertTriangle className="w-5 h-5 text-amber-600 shrink-0 mt-0.5" />
                  <div className="text-sm text-amber-900">
                    <p className="font-bold">
                      {result.manual_fallback_only
                        ? 'AI model weights unavailable — manual selection required'
                        : `Low confidence (< ${Math.round((result.threshold || 0.65) * 100)}% threshold)`}
                    </p>
                    <p className="text-xs mt-1">
                      {result.fallback_reason ||
                        'The photo may have background glare or multiple objects. Please verify or manually select the correct category below.'}
                    </p>
                  </div>
                </div>
              )}

              {/* Top-3 Predictions */}
              {result.top_3?.length > 0 && (
                <details className="rounded-xl border border-slate-200 px-4 py-3">
                  <summary className="cursor-pointer text-xs font-semibold text-slate-700">View other possible categories</summary>
                  <div className="mt-3 space-y-2">
                    {result.top_3.map((candidate) => {
                      const percentage = Math.round((candidate.confidence || 0) * 100);
                      return (
                        <div key={candidate.label} className="flex items-center gap-3 text-xs">
                          <span className="w-36 truncate font-medium text-slate-700">
                            {CATEGORY_ICONS[candidate.label] || '📦'} {formatCategoryLabel(candidate.label)}
                          </span>
                          <div className="h-2 flex-1 overflow-hidden rounded-full bg-slate-100">
                            <div className="h-full rounded-full bg-emerald-500" style={{ width: `${percentage}%` }} />
                          </div>
                          <span className="w-12 text-right font-mono font-semibold text-slate-700">{percentage}%</span>
                        </div>
                      );
                    })}
                  </div>
                </details>
              )}

              {/* Manual Correction Bar */}
              <details className="rounded-xl border border-slate-200 bg-slate-50 px-4 py-3">
                <summary className="cursor-pointer text-xs font-semibold text-slate-800">
                  <Edit3 className="mr-1.5 inline h-3.5 w-3.5 text-emerald-700" />
                  Correct this category
                </summary>
                <div className="mt-3 space-y-2">
                  {correctionSaved && (
                    <span className="flex items-center gap-1 text-xs font-semibold text-emerald-700">
                      <CheckCircle2 className="h-3.5 w-3.5" /> Category updated
                    </span>
                  )}
                  <div className="flex flex-col gap-2 sm:flex-row">
                    <select
                      value={manualCategory}
                      onChange={(e) => setManualCategory(e.target.value)}
                      className="flex-1 rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm"
                    >
                      {categories.map((category) => (
                        <option key={category} value={category}>{formatCategoryLabel(category)}</option>
                      ))}
                    </select>
                    <button
                      type="button"
                      disabled={correcting}
                      onClick={handleManualCorrection}
                      className="rounded-xl bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800 disabled:opacity-60"
                    >
                      {correcting ? 'Saving…' : 'Save correction'}
                    </button>
                  </div>
                </div>
              </details>

              {!showGuidance ? (
                <button
                  type="button"
                  onClick={() => setShowGuidance(true)}
                  className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-forest-900 px-4 py-3 text-sm font-semibold text-white hover:bg-forest-800"
                >
                  Continue to Disposal <ArrowRight className="h-4 w-4" />
                </button>
              ) : (
                <>
                  <section className="space-y-3 rounded-xl border border-emerald-100 bg-[#f6faf6] p-4">
                    <h3 className="text-sm font-bold text-slate-900">Safe handling & disposal</h3>
                    {Array.isArray(result.guidance) && result.guidance.length > 0 && (
                      <ul className="list-disc space-y-1.5 pl-5 text-sm text-slate-700">
                        {result.guidance.map((step) => <li key={step}>{step}</li>)}
                      </ul>
                    )}
                    {guidanceObj.extra_care_notes && (
                      <div className="rounded-xl border border-rose-200 bg-rose-50 p-3 text-xs text-rose-900">
                        <strong>Critical safety note:</strong> {guidanceObj.extra_care_notes}
                      </div>
                    )}
                    {guidanceObj.disclaimer && <p className="text-[11px] text-slate-500">{guidanceObj.disclaimer}</p>}
                  </section>
                  <div className="flex flex-col gap-3 border-t border-slate-100 pt-3 sm:flex-row">
                    <button
                      type="button"
                      onClick={() => navigate(`/user/recyclers?category=${encodeURIComponent(result.category)}`)}
                      className="inline-flex flex-1 items-center justify-center gap-2 rounded-xl border border-forest-900 px-4 py-3 text-sm font-semibold text-forest-900 hover:bg-emerald-50"
                    >
                      <MapPin className="h-4 w-4" /> Find nearby recyclers
                    </button>
                    <button
                      type="button"
                      onClick={() => navigate('/user/pickups/new', {
                        state: {
                          category: result.category,
                          hazardLevel: result.hazard_level,
                          scanId: result.scan_id,
                          photoFilename: result.photo_filename,
                          photoConsent: Boolean(result.photo_filename),
                        },
                      })}
                      className="inline-flex flex-1 items-center justify-center gap-2 rounded-xl bg-emerald-700 px-4 py-3 text-sm font-semibold text-white hover:bg-emerald-800"
                    >
                      <PackagePlus className="h-4 w-4" /> Request pickup
                    </button>
                  </div>
                </>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
