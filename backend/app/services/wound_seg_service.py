import io
import logging
from pathlib import Path
from typing import Dict, List, Optional

import cv2
import numpy as np
from PIL import Image
import segmentation_models_pytorch as smp
import torch
import torch.nn as nn
import torch.nn.functional as F
from torchvision import transforms

from ..core.config import settings

logger = logging.getLogger("dermavision.model2")

SEGMENTATION_CLASSES = [
    {"id": 0, "name": "Background", "rgb": (0, 0, 0), "hex": "#000000"},
    {"id": 1, "name": "Granulation", "rgb": (255, 0, 0), "hex": "#FF0000"},
    {"id": 2, "name": "Slough", "rgb": (255, 255, 0), "hex": "#FFFF00"},
    {"id": 3, "name": "Dark_Tissue", "rgb": (64, 0, 0), "hex": "#400000"},
    {"id": 4, "name": "Callus", "rgb": (0, 128, 255), "hex": "#0080FF"},
    {"id": 5, "name": "Epithelial", "rgb": (0, 255, 128), "hex": "#00FF80"},
    {"id": 6, "name": "Maceration", "rgb": (0, 191, 255), "hex": "#00BFFF"},
    {"id": 7, "name": "Psoriasis", "rgb": (255, 105, 180), "hex": "#FF69B4"},
    {"id": 8, "name": "Ringworm", "rgb": (0, 206, 209), "hex": "#00CED1"},
]

COIN_DIAMETERS_CM: Dict[str, float] = {
    "INR_1": 2.193,
    "INR_2": 2.50,
    "INR_5": 2.30,
    "INR_10": 2.70,
}


class CBAM(nn.Module):
    def __init__(self, channels: int, reduction: int = 16, spatial_kernel: int = 7):
        super().__init__()
        mid = max(channels // reduction, 8)
        self.mlp = nn.Sequential(
            nn.Conv2d(channels, mid, kernel_size=1, bias=False),
            nn.ReLU(inplace=True),
            nn.Conv2d(mid, channels, kernel_size=1, bias=False),
        )
        self.spatial = nn.Conv2d(2, 1, kernel_size=spatial_kernel, padding=spatial_kernel // 2, bias=False)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        ca = 2.0 * torch.sigmoid(self.mlp(F.adaptive_avg_pool2d(x, 1)) + self.mlp(F.adaptive_max_pool2d(x, 1)))
        x = x * ca
        sa = 2.0 * torch.sigmoid(
            self.spatial(torch.cat([x.mean(dim=1, keepdim=True), x.amax(dim=1, keepdim=True)], dim=1))
        )
        return x * sa


class DepthwiseSeparableConvBnReLU(nn.Module):
    def __init__(self, in_ch: int, out_ch: int, kernel_size: int = 3):
        super().__init__()
        self.block = nn.Sequential(
            nn.Conv2d(in_ch, in_ch, kernel_size=kernel_size, padding=kernel_size // 2, groups=in_ch, bias=False),
            nn.BatchNorm2d(in_ch),
            nn.ReLU(inplace=True),
            nn.Conv2d(in_ch, out_ch, kernel_size=1, bias=False),
            nn.BatchNorm2d(out_ch),
            nn.ReLU(inplace=True),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.block(x)


class UNetMiTB3CBAMDS(nn.Module):
    def __init__(self, num_classes: int = 9):
        super().__init__()
        self.net = smp.Unet(
            encoder_name="mit_b3",
            encoder_weights=None,
            in_channels=3,
            classes=num_classes,
            decoder_channels=(256, 128, 64, 64, 32),
            decoder_attention_type="scse",
            decoder_interpolation="bilinear",
            aux_params=dict(pooling="avg", dropout=0.3, classes=num_classes - 1),
        )
        self.encoder = self.net.encoder
        self.decoder = self.net.decoder
        self.segmentation_head = self.net.segmentation_head
        self.classification_head = self.net.classification_head

        for idx, block in enumerate(self.decoder.blocks):
            out_ch = block.conv2[0].out_channels
            block.conv2 = DepthwiseSeparableConvBnReLU(out_ch, out_ch, kernel_size=3)
            block.attention1 = nn.Identity()
            block.attention2 = CBAM(out_ch, spatial_kernel=3 if idx < 2 else 7)

        self.ds_head_8 = nn.Conv2d(128, num_classes, kernel_size=1)
        self.ds_head_4 = nn.Conv2d(64, num_classes, kernel_size=1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        features = self.encoder(x)
        decoder_output = self.decoder(features)
        return self.segmentation_head(decoder_output)


class WoundSegmentationService:
    def __init__(self) -> None:
        self._loaded = False
        self._load_error: Optional[str] = None
        self._model: Optional[nn.Module] = None
        self._device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self._transform = transforms.Compose([
            transforms.Resize((512, 512)),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
        ])
        self._try_load_model()

    def _try_load_model(self) -> None:
        weights_str = (settings.MODEL_2_WEIGHTS_PATH or "").strip()
        if not weights_str:
            self._load_error = "MODEL_2_WEIGHTS_PATH is not configured in backend/.env."
            return
        weights_path = Path(weights_str)
        if not weights_path.is_file():
            self._load_error = f"Model 2 checkpoint not found at: {weights_path}"
            return

        try:
            ckpt = torch.load(weights_path, map_location=self._device, weights_only=False)
            state_dict = ckpt["state_dict"] if isinstance(ckpt, dict) and "state_dict" in ckpt else ckpt
            cleaned = {k.replace("module.", ""): v for k, v in state_dict.items()}

            model = UNetMiTB3CBAMDS(num_classes=9)
            model.load_state_dict(cleaned, strict=True)
            model.to(self._device)
            model.eval()
            self._model = model
            self._loaded = True
            self._load_error = None
            logger.info("Loaded UNet-MiT-B3 + CBAM-DS (9 classes) from %s", weights_path)
        except Exception as exc:
            self._load_error = f"Failed to load Model 2 checkpoint: {exc}"
            self._loaded = False
            logger.exception("Model 2 load failure")

    @property
    def status_info(self) -> Dict[str, object]:
        return {
            "loaded": self._loaded,
            "model_name": "UNet-MiT-B3 + CBAM-DS (9-class)",
            "device": str(self._device),
            "classes_count": 9,
            "error": self._load_error,
        }

    def segment_and_measure(
        self,
        image_path: Path,
        overlay_output_path: Path,
        pixels_per_cm: Optional[float] = None,
    ) -> Dict[str, object]:
        if not self._loaded or self._model is None:
            return {
                "overlay_path": None,
                "area_cm2": None,
                "area_pixels": None,
                "mask_coverage_pct": None,
                "tissue_breakdown": [],
                "is_calibrated": False,
                "calibration_note": (
                    f"Wound segmentation model unavailable ({self._load_error}). "
                    "Original photograph saved safely without simulated overlay."
                ),
                "segmentation_model_status": "model_unavailable",
            }

        with Image.open(image_path) as img:
            orig_rgb = img.convert("RGB")
            orig_w, orig_h = orig_rgb.size
            tensor = self._transform(orig_rgb).unsqueeze(0).to(self._device)

        with torch.no_grad():
            logits = self._model(tensor)
            pred_512 = torch.argmax(logits, dim=1).squeeze(0).cpu().numpy().astype(np.uint8)

        # Resize predicted class mask back to original image dimensions with nearest-neighbor
        mask_pil = Image.fromarray(pred_512, mode="L").resize((orig_w, orig_h), Image.Resampling.NEAREST)
        mask_np = np.asarray(mask_pil)

        fg_mask = mask_np > 0
        area_pixels = int(fg_mask.sum())
        total_pixels = max(1, orig_w * orig_h)
        coverage_pct = round((area_pixels / total_pixels) * 100.0, 2)

        # Build 9-class colorized overlay
        orig_np = np.asarray(orig_rgb, dtype=np.float32)
        overlay_np = orig_np.copy()
        tissue_breakdown: List[Dict[str, object]] = []

        for cls in SEGMENTATION_CLASSES:
            cid = cls["id"]
            if cid == 0:
                continue
            cls_mask = mask_np == cid
            px_count = int(cls_mask.sum())
            if px_count > 0:
                color_arr = np.array(cls["rgb"], dtype=np.float32)
                overlay_np[cls_mask] = orig_np[cls_mask] * 0.50 + color_arr * 0.50
                tissue_breakdown.append({
                    "class_id": cid,
                    "name": cls["name"],
                    "hex": cls["hex"],
                    "pixels": px_count,
                    "pct_of_image": round((px_count / total_pixels) * 100.0, 2),
                })

        Image.fromarray(overlay_np.astype(np.uint8), mode="RGB").save(overlay_output_path, format="PNG")

        area_cm2 = None
        is_calibrated = False
        calibration_note = "No physical scale reference provided; pixel coverage & tissue breakdown reported."
        if pixels_per_cm and pixels_per_cm > 0:
            area_cm2 = round(area_pixels / (pixels_per_cm ** 2), 2)
            is_calibrated = True
            calibration_note = f"Calibrated at {pixels_per_cm:.1f} px/cm."

        return {
            "overlay_path": str(overlay_output_path),
            "area_cm2": area_cm2,
            "area_pixels": area_pixels,
            "mask_coverage_pct": coverage_pct,
            "tissue_breakdown": tissue_breakdown,
            "is_calibrated": is_calibrated,
            "calibration_note": calibration_note,
            "segmentation_model_status": "segmented",
        }

    def detect_coin_scale(self, image_bytes: bytes, coin_type: str = "INR_10") -> Dict[str, object]:
        """Detect a circular reference coin outside the wound mask and compute px/cm."""
        coin_key = coin_type.strip().upper()
        if coin_key not in COIN_DIAMETERS_CM:
            raise ValueError(f"Unsupported coin_type '{coin_type}'. Expected one of {list(COIN_DIAMETERS_CM)}.")
        coin_diameter_cm = COIN_DIAMETERS_CM[coin_key]

        with Image.open(io.BytesIO(image_bytes)) as img:
            orig_rgb = img.convert("RGB")
            orig_w, orig_h = orig_rgb.size

        # Work on a bounded resolution for consistent Hough parameters
        max_dim = 1024
        scale = min(1.0, max_dim / float(max(orig_w, orig_h)))
        work_w = max(64, int(round(orig_w * scale)))
        work_h = max(64, int(round(orig_h * scale)))
        work_rgb = orig_rgb.resize((work_w, work_h), Image.Resampling.BILINEAR) if scale < 1.0 else orig_rgb
        work_np = np.asarray(work_rgb)

        # Exclude segmented wound pixels if Model 2 is available
        wound_mask = None
        wound_masked = False
        if self._loaded and self._model is not None:
            tensor = self._transform(orig_rgb).unsqueeze(0).to(self._device)
            with torch.no_grad():
                logits = self._model(tensor)
                pred_512 = torch.argmax(logits, dim=1).squeeze(0).cpu().numpy().astype(np.uint8)
            fg_512 = (pred_512 > 0).astype(np.uint8)
            if fg_512.any():
                fg_work = cv2.resize(fg_512, (work_w, work_h), interpolation=cv2.INTER_NEAREST)
                kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11))
                wound_mask = cv2.dilate(fg_work, kernel, iterations=1) > 0
                wound_masked = True

        gray = cv2.cvtColor(work_np, cv2.COLOR_RGB2GRAY)
        blurred = cv2.GaussianBlur(gray, (9, 9), 2.0)
        hsv = cv2.cvtColor(work_np, cv2.COLOR_RGB2HSV)
        edges = cv2.Canny(blurred, 50, 140)

        min_r = max(12, int(round(min(work_w, work_h) * 0.025)))
        max_r = max(min_r + 10, int(round(min(work_w, work_h) * 0.22)))
        min_dist = max(20, int(round(min(work_w, work_h) * 0.08)))

        best = None
        best_score = -1.0
        yy, xx = np.ogrid[:work_h, :work_w]

        for param2 in (38, 24):
            circles = cv2.HoughCircles(
                blurred,
                cv2.HOUGH_GRADIENT,
                dp=1.2,
                minDist=min_dist,
                param1=100,
                param2=param2,
                minRadius=min_r,
                maxRadius=max_r,
            )
            if circles is None or len(circles[0]) == 0:
                continue

            for cx_f, cy_f, r_f in circles[0]:
                cx, cy, r = float(cx_f), float(cy_f), float(r_f)
                if cx - r * 0.8 < 0 or cy - r * 0.8 < 0 or cx + r * 0.8 >= work_w or cy + r * 0.8 >= work_h:
                    continue

                dist_sq = (xx - cx) ** 2 + (yy - cy) ** 2
                interior = dist_sq <= (r * 0.90) ** 2
                area_int = int(interior.sum())
                if area_int == 0:
                    continue

                overlap_ratio = 0.0
                if wound_mask is not None:
                    overlap_ratio = float((interior & wound_mask).sum()) / float(area_int)
                    if overlap_ratio > 0.65:
                        continue

                # Rim edge support: fraction of circumference pixels near an edge
                rim = (dist_sq >= (r * 0.88) ** 2) & (dist_sq <= (r * 1.12) ** 2)
                rim_edge_score = float(edges[rim].mean() / 255.0) if rim.any() else 0.0

                # Metallic coins tend to have lower saturation than inflamed wound tissue
                mean_sat = float(hsv[:, :, 1][interior].mean() / 255.0)
                metallic_bonus = 1.0 - min(mean_sat, 0.85) * 0.6

                score = rim_edge_score * 2.0 + metallic_bonus - overlap_ratio * 2.5
                if score > best_score:
                    best_score = score
                    best = (cx, cy, r)

            if best is not None:
                break

        if best is None:
            return {
                "detected": False,
                "coin_type": coin_key,
                "coin_diameter_cm": coin_diameter_cm,
                "pixels_per_cm": None,
                "cx": None,
                "cy": None,
                "radius_px": None,
                "image_width": orig_w,
                "image_height": orig_h,
                "wound_masked": wound_masked,
                "message": (
                    "Could not clearly detect a coin outside the wound region. "
                    "Ensure the coin is flat beside the wound with even lighting, or use the 2-Point Ruler tool."
                ),
            }

        cx_orig = round(best[0] / scale, 2)
        cy_orig = round(best[1] / scale, 2)
        r_orig = round(best[2] / scale, 2)
        px_per_cm = round((2.0 * r_orig) / coin_diameter_cm, 2)

        return {
            "detected": True,
            "coin_type": coin_key,
            "coin_diameter_cm": coin_diameter_cm,
            "pixels_per_cm": px_per_cm,
            "cx": cx_orig,
            "cy": cy_orig,
            "radius_px": r_orig,
            "image_width": orig_w,
            "image_height": orig_h,
            "wound_masked": wound_masked,
            "message": f"Detected {coin_key.replace('_', ' ')} coin ({coin_diameter_cm} cm) -> {px_per_cm} px/cm.",
        }


wound_seg_service = WoundSegmentationService()
