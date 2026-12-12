"""Model 1: DermFM-Zero INT8 TorchScript skin condition classifier.

Inference pipeline ported directly from `predict_int8.py`.
Model weights licence: CC-BY-NC-4.0 (non-commercial use only).
"""

import json
import logging
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from PIL import Image
import torch
import torch.nn.functional as F
import torchvision.transforms as T

from ..core.config import settings

logger = logging.getLogger("dermavision.model1")

MODEL_IDENTIFIER = "final_int8_torchscript"
MODEL_DISPLAY_NAME = "DermFM-Zero INT8 (TorchScript)"
MODEL_LICENCE = "CC-BY-NC-4.0 (non-commercial)"

URGENT_PATTERNS = (
    "melanoma",
    "basal cell",
    "squamous cell",
    "actinic keratosis",
    "kaposi sarcoma",
    "mycosis fungoides",
    "carcinoma",
)

# Exact preprocessing from predict_int8.py:
# shorter side -> 224 (bicubic), centre crop 224x224, ToTensor, mean/std 0.5
INFERENCE_TRANSFORM = T.Compose([
    T.Resize(224, interpolation=T.InterpolationMode.BICUBIC),
    T.CenterCrop(224),
    T.ToTensor(),
    T.Normalize([0.5, 0.5, 0.5], [0.5, 0.5, 0.5]),
])


def _categorize_condition(name: str) -> str:
    low = name.lower()
    if any(k in low for k in URGENT_PATTERNS):
        return "Skin Cancer / Precancerous Lesion"
    if any(
        k in low
        for k in (
            "tinea",
            "candid",
            "impetigo",
            "cellulitis",
            "herpes",
            "chickenpox",
            "scabies",
            "myiasis",
            "tungiasis",
            "nematode",
            "molluscum",
            "wart",
        )
    ):
        return "Infectious / Parasitic Skin Condition"
    if any(k in low for k in ("wound", "abrasion", "burn", "cut", "laceration", "bruise")):
        return "Wound / Injury"
    if any(k in low for k in ("acne", "folliculitis", "hidradenitis", "furuncle")):
        return "Sebaceous / Follicular Disorder"
    if any(k in low for k in ("vitiligo", "melasma", "hyperpigmentation", "hypopigmentation", "nevus", "acanthosis")):
        return "Pigmentary / Nevus Condition"
    return "Inflammatory / Dermatological Condition"


class SkinClassifierService:
    def __init__(self) -> None:
        self._loaded = False
        self._load_error: Optional[str] = None
        self._model: Optional[torch.jit.ScriptModule] = None
        self._classes: List[str] = []
        self._device = torch.device("cpu")
        self._try_load_model()

    def _try_load_model(self) -> None:
        weights_path = settings.resolve_path(settings.MODEL_1_WEIGHTS_PATH)
        classes_path = settings.resolve_path(settings.MODEL_1_CLASSES_PATH)

        if weights_path is None:
            self._load_error = "MODEL_1_WEIGHTS_PATH is not configured in backend/.env."
            return
        if not weights_path.is_file():
            self._load_error = f"Model 1 TorchScript checkpoint not found at: {weights_path}"
            return

        if classes_path is None:
            self._load_error = "MODEL_1_CLASSES_PATH is not configured in backend/.env."
            return
        if not classes_path.is_file():
            self._load_error = f"Model 1 classes JSON not found at: {classes_path}"
            return

        try:
            with open(classes_path, "r", encoding="utf-8") as f:
                obj = json.load(f)
            classes = obj["classes"] if isinstance(obj, dict) else obj
            if not isinstance(classes, list) or not all(isinstance(c, str) and c.strip() for c in classes):
                self._load_error = f"Invalid class mapping format in {classes_path}."
                return

            if (
                torch.backends.quantized.engine == "none"
                and "qnnpack" in torch.backends.quantized.supported_engines
            ):
                torch.backends.quantized.engine = "qnnpack"

            model = torch.jit.load(str(weights_path), map_location="cpu")
            model.eval()

            with torch.inference_mode():
                dummy = torch.zeros(1, 3, 224, 224, dtype=torch.float32)
                out = model(dummy)
            n_out = int(out.shape[1])

            if len(classes) != n_out:
                self._load_error = (
                    f"Class mapping mismatch: {classes_path} has {len(classes)} classes, "
                    f"but model outputs {n_out} classes."
                )
                self._loaded = False
                self._model = None
                return

            self._classes = [c.strip() for c in classes]
            self._model = model
            self._loaded = True
            self._load_error = None
            logger.info(
                "Loaded %s (%d classes) from %s [Licence: %s]",
                MODEL_DISPLAY_NAME,
                len(self._classes),
                weights_path,
                MODEL_LICENCE,
            )
        except Exception as exc:
            self._load_error = f"Failed to load Model 1 TorchScript checkpoint: {exc}"
            self._loaded = False
            self._model = None
            logger.exception("Model 1 load failure")

    @property
    def status_info(self) -> Dict[str, object]:
        return {
            "loaded": self._loaded,
            "model_id": MODEL_IDENTIFIER,
            "model_name": MODEL_DISPLAY_NAME,
            "device": "cpu",
            "classes_count": len(self._classes),
            "licence": MODEL_LICENCE,
            "tta_enabled": bool(settings.MODEL_1_TTA),
            "error": self._load_error,
        }

    def validate_image(self, image_path: Path) -> Tuple[int, int]:
        with Image.open(image_path) as img:
            img.verify()
        with Image.open(image_path) as img:
            return img.convert("RGB").size

    @torch.inference_mode()
    def predict(self, image_path: Path) -> Dict[str, object]:
        t0 = time.perf_counter()
        width, height = self.validate_image(image_path)
        if width < 64 or height < 64:
            return {
                "model_status": "inconclusive",
                "model_name": MODEL_DISPLAY_NAME,
                "predicted_category": None,
                "predicted_condition": None,
                "confidence_score": None,
                "alternative_predictions": [],
                "requires_urgent_care": False,
                "processing_time_ms": round((time.perf_counter() - t0) * 1000, 1),
                "limitations_note": (
                    f"Image resolution ({width}x{height} px) is too low for reliable classification. "
                    "Please upload a clear close-up photograph at least 224x224 px."
                ),
            }

        if not self._loaded or self._model is None:
            return {
                "model_status": "model_unavailable",
                "model_name": MODEL_DISPLAY_NAME,
                "predicted_category": None,
                "predicted_condition": None,
                "confidence_score": None,
                "alternative_predictions": [],
                "requires_urgent_care": False,
                "processing_time_ms": round((time.perf_counter() - t0) * 1000, 1),
                "limitations_note": (
                    f"Skin classification model is unavailable ({self._load_error}). "
                    "Your image and symptoms have been safely stored."
                ),
            }

        with Image.open(image_path) as img:
            x = INFERENCE_TRANSFORM(img.convert("RGB")).unsqueeze(0)

        logits = self._model(x)
        if settings.MODEL_1_TTA:
            logits = (
                logits
                + self._model(torch.flip(x, dims=[3]))
                + self._model(torch.flip(x, dims=[2]))
            ) / 3.0

        probs = F.softmax(logits.float(), dim=1).squeeze(0)
        top_k = min(5, probs.shape[0])
        values, indices = torch.topk(probs, k=top_k)

        predictions = []
        for score, idx in zip(values.tolist(), indices.tolist()):
            cond = self._classes[idx]
            predictions.append({
                "condition": cond,
                "category": _categorize_condition(cond),
                "confidence": round(float(score), 4),
            })

        elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)
        top = predictions[0]
        threshold = settings.MODEL_1_CONFIDENCE_THRESHOLD
        if top["confidence"] < threshold:
            return {
                "model_status": "inconclusive",
                "model_name": MODEL_DISPLAY_NAME,
                "predicted_category": None,
                "predicted_condition": None,
                "confidence_score": top["confidence"],
                "alternative_predictions": predictions,
                "requires_urgent_care": False,
                "processing_time_ms": elapsed_ms,
                "limitations_note": (
                    f"Top score ({top['confidence']*100:.1f}%) is below the provisional reliability threshold "
                    f"({threshold*100:.0f}%). Softmax scores are not medically calibrated probabilities, and the model "
                    f"cannot detect all out-of-distribution images across its {len(self._classes)} supported classes. "
                    "Please consult a dermatologist."
                ),
            }

        is_urgent = any(p in top["condition"].lower() for p in URGENT_PATTERNS)
        return {
            "model_status": "classified",
            "model_name": MODEL_DISPLAY_NAME,
            "predicted_category": top["category"],
            "predicted_condition": top["condition"],
            "confidence_score": top["confidence"],
            "alternative_predictions": predictions,
            "requires_urgent_care": is_urgent,
            "processing_time_ms": elapsed_ms,
            "limitations_note": (
                f"{MODEL_DISPLAY_NAME} evaluates visual image patterns only across {len(self._classes)} classes "
                "and does NOT incorporate your symptom answers. Softmax scores are provisional and NOT confirmed medical diagnoses."
            ),
        }


skin_classifier_service = SkinClassifierService()
