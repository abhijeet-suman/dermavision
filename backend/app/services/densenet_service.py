import json
import logging
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from PIL import Image
import torch
import torch.nn as nn
from torchvision import models, transforms

from ..core.config import settings

logger = logging.getLogger("dermavision.densenet")

DEFAULT_CLASS_CATEGORIES = {
    "melanoma": "Skin Cancer & Suspicious Lesions",
    "mel": "Skin Cancer & Suspicious Lesions",
    "basal cell carcinoma": "Skin Cancer & Suspicious Lesions",
    "bcc": "Skin Cancer & Suspicious Lesions",
    "squamous cell carcinoma": "Skin Cancer & Suspicious Lesions",
    "scc": "Skin Cancer & Suspicious Lesions",
    "actinic keratosis": "Precancerous Skin Lesions",
    "akiec": "Precancerous Skin Lesions",
    "acne": "Sebaceous & Acneiform Disorders",
    "eczema": "Inflammatory & Barrier Dermatoses",
    "atopic dermatitis": "Inflammatory & Barrier Dermatoses",
    "contact dermatitis": "Inflammatory & Barrier Dermatoses",
    "psoriasis": "Inflammatory Papulosquamous Disorders",
    "tinea corporis": "Superficial Fungal Infections",
    "tinea cruris": "Superficial Fungal Infections",
    "tinea faciei": "Superficial Fungal Infections",
    "vitiligo": "Pigmentary Disorders",
    "melasma": "Pigmentary Disorders",
}

URGENT_PATTERNS = ("melanoma", "basal cell", "squamous cell", "actinic keratosis", "carcinoma", "akiec", "bcc", "scc", "mel")


class DenseNetClassifierService:
    def __init__(self) -> None:
        self._loaded = False
        self._load_error: Optional[str] = None
        self._model: Optional[nn.Module] = None
        self._classes: List[str] = []
        self._device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self._transform = transforms.Compose([
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
        ])
        self._try_load_model()

    def _try_load_model(self) -> None:
        weights_str = (settings.DENSENET_WEIGHTS_PATH or "").strip()
        if not weights_str:
            self._load_error = (
                "DENSENET_WEIGHTS_PATH is not configured in backend/.env. "
                "Predictions are disabled rather than fabricated."
            )
            return

        weights_path = Path(weights_str)
        if not weights_path.is_file():
            self._load_error = (
                f"Configured DenseNet121 weights file not found at: {weights_path}"
            )
            logger.warning(self._load_error)
            return

        try:
            checkpoint = torch.load(weights_path, map_location=self._device, weights_only=False)

            class_map_path = (settings.DENSENET_CLASS_MAP_PATH or "").strip()
            if class_map_path and Path(class_map_path).is_file():
                raw_map = json.loads(Path(class_map_path).read_text(encoding="utf-8"))
                if isinstance(raw_map, list):
                    self._classes = [str(c) for c in raw_map]
                elif isinstance(raw_map, dict):
                    self._classes = [str(raw_map[k]) for k in sorted(raw_map.keys(), key=lambda x: int(x) if str(x).isdigit() else str(x))]

            if isinstance(checkpoint, nn.Module):
                self._model = checkpoint.to(self._device)
                self._model.eval()
                self._loaded = True
                return

            state_dict = checkpoint
            if isinstance(checkpoint, dict):
                if "class_names" in checkpoint and not self._classes:
                    self._classes = [str(c) for c in checkpoint["class_names"]]
                elif "classes" in checkpoint and not self._classes:
                    self._classes = [str(c) for c in checkpoint["classes"]]
                for key in ("model_state_dict", "state_dict", "model"):
                    if key in checkpoint and isinstance(checkpoint[key], dict):
                        state_dict = checkpoint[key]
                        break

            # Infer output classes from classifier weight
            num_classes = len(self._classes)
            if num_classes == 0:
                for k, v in state_dict.items():
                    if k.endswith("classifier.weight") or k.endswith("classifier.1.weight"):
                        num_classes = int(v.shape[0])
                        break
            if num_classes <= 0:
                raise ValueError("Unable to determine number of classes from checkpoint.")

            model = models.densenet121(weights=None)
            model.classifier = nn.Linear(model.classifier.in_features, num_classes)
            cleaned_sd = {k.replace("module.", ""): v for k, v in state_dict.items()}
            model.load_state_dict(cleaned_sd, strict=False)
            model.to(self._device)
            model.eval()
            self._model = model
            if not self._classes:
                self._classes = [f"Class_{i}" for i in range(num_classes)]
            self._loaded = True
            self._load_error = None
            logger.info("Loaded DenseNet121 weights from %s (%d classes)", weights_path, num_classes)
        except Exception as exc:
            self._load_error = f"Failed to load DenseNet121 checkpoint: {exc}"
            self._loaded = False
            logger.exception("DenseNet121 load failure")

    @property
    def status_info(self) -> Dict[str, object]:
        return {
            "loaded": self._loaded,
            "model_name": "DenseNet121",
            "device": str(self._device),
            "classes_count": len(self._classes),
            "error": self._load_error,
        }

    def validate_image(self, image_path: Path) -> Tuple[int, int]:
        with Image.open(image_path) as img:
            img.verify()
        with Image.open(image_path) as img:
            rgb = img.convert("RGB")
            return rgb.size

    def predict(self, image_path: Path) -> Dict[str, object]:
        width, height = self.validate_image(image_path)
        if width < 64 or height < 64:
            return {
                "model_status": "inconclusive",
                "predicted_category": None,
                "predicted_condition": None,
                "confidence_score": None,
                "alternative_predictions": [],
                "requires_urgent_care": False,
                "limitations_note": (
                    f"Image resolution ({width}x{height} px) is too small for reliable classification. "
                    "Please upload a clear, well-lit close-up photograph at least 224x224 px."
                ),
            }

        if not self._loaded or self._model is None:
            return {
                "model_status": "model_unavailable",
                "predicted_category": None,
                "predicted_condition": None,
                "confidence_score": None,
                "alternative_predictions": [],
                "requires_urgent_care": False,
                "limitations_note": (
                    f"DenseNet121 inference service is not connected ({self._load_error}). "
                    "Your image and symptom intake have been safely saved, and no fake prediction was generated."
                ),
            }

        with Image.open(image_path) as img:
            tensor = self._transform(img.convert("RGB")).unsqueeze(0).to(self._device)

        with torch.no_grad():
            logits = self._model(tensor)
            probs = torch.softmax(logits, dim=1).squeeze(0)

        top_k = min(3, probs.shape[0])
        values, indices = torch.topk(probs, k=top_k)

        predictions = []
        for score, idx in zip(values.tolist(), indices.tolist()):
            cond = self._classes[idx] if idx < len(self._classes) else f"Class_{idx}"
            cat = DEFAULT_CLASS_CATEGORIES.get(cond.lower(), "Dermatological Condition")
            predictions.append({
                "condition": cond,
                "category": cat,
                "confidence": round(float(score), 4),
            })

        top = predictions[0]
        threshold = settings.DENSENET_CONFIDENCE_THRESHOLD
        if top["confidence"] < threshold:
            return {
                "model_status": "inconclusive",
                "predicted_category": None,
                "predicted_condition": None,
                "confidence_score": top["confidence"],
                "alternative_predictions": predictions,
                "requires_urgent_care": False,
                "limitations_note": (
                    f"Top confidence ({top['confidence']*100:.1f}%) is below the reliability threshold "
                    f"({threshold*100:.0f}%). The model cannot confidently classify this image; please consult a dermatologist."
                ),
            }

        is_urgent = any(p in top["condition"].lower() for p in URGENT_PATTERNS)
        return {
            "model_status": "classified",
            "predicted_category": top["category"],
            "predicted_condition": top["condition"],
            "confidence_score": top["confidence"],
            "alternative_predictions": predictions,
            "requires_urgent_care": is_urgent,
            "limitations_note": (
                "DenseNet121 evaluates visual image patterns only and does NOT incorporate your symptom "
                "answers or medical history. This result is informational and NOT a confirmed medical diagnosis."
            ),
        }


densenet_service = DenseNetClassifierService()
