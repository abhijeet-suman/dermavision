# DermaVision – GitHub Pre-Push Audit Report

**Audit Date:** 2026-12-11  
**Project Root:** `D:\dermavision`

---

## 1. Repository & Branch Status
- **Current Branch:** `Main` (tracking `origin/Main` at `64b0ae4`).
- **Configured Remote:** `origin` -> `https://github.com/abhijeet-suman/dermavision.git`.
- **Renames:** Old `model_1/` and `model_2/` files are properly recognized by Git as renames into `ml-models/` (e.g., `R model_1/predict_int8.py -> ml-models/model_1/predict_int8.py`).
- **Note:** `.gitignore` has both staged and unstaged modifications (`MM .gitignore`).

## 2. Security Findings
- **No `.env` files staged:** `backend/.env` is excluded and not in `git diff --cached --name-only`.
- **`.env.example` files:** `backend/.env.example` and `frontend/.env.example` contain placeholder values only (no real Groq, Google Maps, or JWT secrets).
- **Secret pattern scan:** Scanning all staged files for `gsk_...`, `AIza...`, and `sk-...` returned **no real API keys**. One pattern match in `ml-models/model_2/skin-segmentation-predict-single-or-ensemble.ipynb` is from embedded notebook cell output/base64 data, not an API credential.
- **Severity:** **LOW / PASS** (no credentials exposed).

## 3. Patient-Data & Privacy Findings
- `backend/dermavision.db` (SQLite database) is **not staged**.
- `backend/storage/` (patient skin uploads, wound images, generated PDF reports) is **not staged**.
- **Severity:** **PASS** (no patient PII, images, or medical records staged).

## 4. `.gitignore` Verification
Verified excluded from staging (`git diff --cached --name-only` returned 0 matches for):
- `.env`, `.db`
- `backend/storage/`
- `.pt`, `.pth`, `.onnx`, `.safetensors`
- `node_modules/`, `dist/`

## 5. ML Model 1 & Model 2 Verification
- **Model 1 (`ml-models/model_1/`):** `predict_int8.py`, `classes.json`, and training notebooks are staged; `final_int8_torchscript.pt` and `best_f1_model.pth` are excluded.
- **Model 2 (`ml-models/model_2/`):** Training/inference notebooks are staged; `best_unet_mit_b3_cbam_ds_fold0.pt` and datasets are excluded.
- **Deleted/Excluded Notebooks:** `model_1/fixcaps_scratch_kaggle.ipynb` and `model_1/predict_int8.ipynb` appear as `D` (deleted from index) because they were removed prior to staging.

## 6. Backend & Frontend Verification
- **Backend (`backend/`):** `requirements.txt`, `migrations/schema.sql`, `tests/test_api.py`, and all `app/` routers, services, models, and schemas are staged.
- **Frontend (`frontend/`):** `package.json`, `package-lock.json`, `index.html`, and all `src/` pages/components/services are staged.

## 7. Unexpected & Missing Files
- **Unexpected file found:** `D:\dermavision\tatus --short` (7,899 bytes, untracked accidental `git status --short` output).
- **Missing files:** None required for build/run (model weights are intentionally excluded and documented in `backend/.env.example`).

## 8. Corrections Made
- **Removed:** `D:\dermavision\tatus --short` (untracked accidental file).
- **No source code, model weights, datasets, or Git history were modified.**

## 9. Remaining Warnings / Unresolved Issues
1. `MM .gitignore`: Stage the remaining `.gitignore` edits (`git add .gitignore`) before committing.
2. Confirm whether `D model_1/fixcaps_scratch_kaggle.ipynb` and `D model_1/predict_int8.ipynb` are intentionally deleted.
3. Model 1 weights (`DermFM-Zero INT8 TorchScript`) are licensed under **CC-BY-NC-4.0 (non-commercial)**.

## 10. Final Recommendation
**READY FOR CROSS-VERIFICATION** (after running `git add .gitignore` and `git add PRE_PUSH_AUDIT.md` if you wish to include it).
