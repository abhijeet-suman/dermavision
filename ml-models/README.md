# Skin Disease Classification & Wound Tissue Segmentation

A deep learning repository for **multi-class skin disease classification** (`model_1`) and **multi-class wound & skin tissue segmentation** (`model_2`), featuring multiple experimental architectures, dataset mask unification utilities, and single/ensemble inference with Test-Time Augmentation (TTA).

---

## Repository Structure

```text
skin/
├── model_1/                                        # Skin disease classification
│   ├── fixcaps_scratch_kaggle.ipynb                # FixCaps trained from scratch (Kaggle T4 x2)
│   ├── skin-classifier-efficientnetv2s.ipynb       # EfficientNetV2-S + FixCaps (DS + CBAM + Capsule), 3-fold CV
│   └── merged_dataset_label_counts.json            # Label distribution (146 classes, 17,070 images)
├── model_2/                                        # Wound & skin tissue segmentation
│   ├── unet_mit_b3_cbam_ds_f5.ipynb                # U-Net (MiT-B3 + CBAM + Deep Supervision), 5-fold CV
│   ├── skin-segmentation-dinov2-lora (1).ipynb     # DINOv2 + LoRA segmentation experiment
│   ├── skin-segmentation-hrnet-w48-unet.ipynb      # HRNet-W48 + U-Net segmentation experiment
│   ├── skin-segmentation-upernet-cnxt.ipynb        # UPerNet + ConvNeXt segmentation experiment
│   ├── skin-segmentation-predict-single-or-ensemble.ipynb  # Single-fold & multi-fold ensemble TTA inference
│   ├── history_fold0_unet_mit_b3_cbam_ds_f5.txt    # Fold 0 training log (80 epochs)
│   ├── best_unet_mit_b3_cbam_ds_fold0.pt           # Best Fold 0 checkpoint
│   ├── final_unet_mit_b3_cbam_ds_fold0.pt          # Final Fold 0 checkpoint
│   └── Datasets/                                   # Ignored by git (.gitignore); contains mask conversion tools
│       ├── convert_masks_unified.py                # Unifies masks across source datasets
│       └── unified_class_colors.json               # Standard RGB/hex palette & source color mappings
├── src/skin/                                       # Python package entry point
│   └── __init__.py
├── pyproject.toml                                  # Project metadata & dependencies (uv)
├── uv.lock                                         # Locked dependency graph for uv
├── requirements.txt                                # Exported pinned dependencies
├── .python-version                                 # Python 3.11
└── .gitignore                                      # Excludes .venv and local Datasets directories
```

---

## Models & Experiments

### 1. `model_1` — Skin Disease Classification
- **Dataset**: `merged_dataset` containing **17,070 active images** across **146 skin condition classes** (see [`model_1/merged_dataset_label_counts.json`](model_1/merged_dataset_label_counts.json)).
- **Architectures**:
  - **FixCaps (from scratch)** ([`fixcaps_scratch_kaggle.ipynb`](model_1/fixcaps_scratch_kaggle.ipynb)): Capsule network pipeline based on *FixCaps: An Improved Capsules Network for Diagnosis of Skin Cancer* (Lan et al., IEEE Access 2022).
  - **EfficientNetV2-S + FixCaps** ([`skin-classifier-efficientnetv2s.ipynb`](model_1/skin-classifier-efficientnetv2s.ipynb)): Combines a pretrained EfficientNetV2-S multi-scale backbone (`FusedMBConv` + `MBConv`) with Depthwise-Separable convolutions, CBAM attention, and a Capsule head in a 3-fold stratified pipeline with GPU-vectorized augmentations.

### 2. `model_2` — Wound & Skin Tissue Segmentation
- **Resolution**: `512 × 512` standardized RGB images and `uint8` masks.
- **9-Class Segmentation Taxonomy** (used in `unet_mit_b3_cbam_ds_f5.ipynb` and inference):
  | ID | Class | RGB Color |
  |---:|---|---|
  | 0 | Background | `(0, 0, 0)` |
  | 1 | Granulation | `(255, 0, 0)` |
  | 2 | Slough | `(255, 255, 0)` |
  | 3 | Dark_Tissue *(Necrotic + Hematoma)* | `(64, 0, 0)` / `(128, 0, 128)` |
  | 4 | Callus | `(0, 128, 255)` |
  | 5 | Epithelial | `(0, 255, 128)` |
  | 6 | Maceration | `(0, 191, 255)` |
  | 7 | Psoriasis | `(255, 105, 180)` |
  | 8 | Ringworm | `(0, 206, 209)` |
- **Architectures Explored**:
  - **U-Net (MiT-B3 + CBAM + Deep Supervision)** ([`unet_mit_b3_cbam_ds_f5.ipynb`](model_2/unet_mit_b3_cbam_ds_f5.ipynb)): 5-fold CV, 80 epochs, multi-scale TTA (`448`, `512`, `576`). Fold 0 reached a best foreground Dice (`fg_dice`) of **`0.8275`** at epoch 59 (see [`history_fold0_unet_mit_b3_cbam_ds_f5.txt`](model_2/history_fold0_unet_mit_b3_cbam_ds_f5.txt)).
  - **DINOv2 + LoRA** ([`skin-segmentation-dinov2-lora (1).ipynb`](model_2/skin-segmentation-dinov2-lora%20(1).ipynb))
  - **HRNet-W48 + U-Net** ([`skin-segmentation-hrnet-w48-unet.ipynb`](model_2/skin-segmentation-hrnet-w48-unet.ipynb))
  - **UPerNet + ConvNeXt** ([`skin-segmentation-upernet-cnxt.ipynb`](model_2/skin-segmentation-upernet-cnxt.ipynb))
- **Dataset Unification**: [`model_2/Datasets/convert_masks_unified.py`](model_2/Datasets/convert_masks_unified.py) and [`model_2/Datasets/unified_class_colors.json`](model_2/Datasets/unified_class_colors.json) map heterogeneous mask palettes from **ComplexWoundDB**, **DFUTissueSegNet**, **LUTSeg**, and **WoundTissue** into a unified color schema.

---

## Setup & Installation

This project uses the **[`uv`](https://docs.astral.sh/uv/) package manager** (`pyproject.toml` + `uv.lock`) and requires **Python 3.11+**.

### Install with `uv`
```bash
# Install uv (if not already installed)
# Windows (PowerShell): irm https://astral.sh/uv/install.ps1 | iex
# macOS/Linux:          curl -LsSf https://astral.sh/uv/install.sh | sh

# Create .venv and install exact dependencies from uv.lock
uv sync
```

Run commands or Jupyter inside the managed environment using `uv run`:
```bash
uv run python -m ipykernel install --user --name skin
uv run jupyter lab
```

<details>
<summary>Alternative: using pip</summary>

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux/macOS
source .venv/bin/activate

pip install -r requirements.txt
```
</details>

> **Note:** Datasets (`model_1/Datasets` and `model_2/Datasets`) are excluded via `.gitignore` and must be placed locally (or mounted in Kaggle) before running training notebooks.

---

## Running Segmentation Inference

Open [`model_2/skin-segmentation-predict-single-or-ensemble.ipynb`](model_2/skin-segmentation-predict-single-or-ensemble.ipynb) and configure Cell 3:
- Set `INFERENCE_MODE` to `"single"` (uses `SINGLE_FOLD_IDX`) or `"ensemble"` (pools `ENSEMBLE_FOLDS` via `"logprob"` or `"prob"`).
- Point `CHECKPOINT_SEARCH_DIRS` to the directory containing `best_unet_mit_b3_cbam_ds_fold*.pt`.
- Run all cells to generate 6-pass multi-scale + horizontal-flip TTA predictions and overlay visualizations in `model_2/inference_outputs/`.

