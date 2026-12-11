import logging
from pathlib import Path
from typing import Dict, List, Optional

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


wound_seg_service = WoundSegmentationService()
