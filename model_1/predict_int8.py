#!/usr/bin/env python3
"""Run the int8 DermFM-Zero skin-condition model (TorchScript file) on one image or a folder of images.

Examples
  python predict_int8.py --model final_int8_torchscript.pt --classes classes.json --input photo.jpg
  python predict_int8.py --model final_int8_torchscript.pt --classes classes.json --input ./images --topk 5 --tta --out preds.csv

Needs: torch, torchvision, pillow (CPU only; the int8 layers run on CPU).
Note: int8 dynamic quantisation scales activations per batch, so probabilities can differ by a fraction of a percent
between batch sizes (use --batch-size 1 for fully reproducible results per image).
This is a research model: its output is not a medical diagnosis. Licence of the weights: CC-BY-NC-4.0 (non-commercial).
"""
import argparse, csv, json, os, sys, time
from pathlib import Path
import torch
import torch.nn.functional as F
import torchvision.transforms as T
from PIL import Image

IMG_EXT = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}
# Same preprocessing as validation during training: shorter side -> 224 (bicubic), centre crop 224, mean/std 0.5
TF = T.Compose([T.Resize(224, interpolation=T.InterpolationMode.BICUBIC), T.CenterCrop(224),
                T.ToTensor(), T.Normalize([0.5] * 3, [0.5] * 3)])


def load_model(path):
    try:
        model = torch.jit.load(path, map_location="cpu")
    except Exception as e:
        sys.exit(f"Could not load {path}: {e}\nThe int8 file needs a PyTorch version close to the one that exported it "
                 f"(you have {torch.__version__}).")
    return model.eval()


def load_classes(path, n_out):
    names = None
    if path:
        if path.endswith(".json"):
            obj = json.load(open(path))
            names = obj["classes"] if isinstance(obj, dict) else obj
        else:
            names = [l.strip() for l in open(path) if l.strip()]
    if names is None or len(names) != n_out:
        if names is not None:
            print(f"WARNING: {len(names)} class names but the model has {n_out} outputs; using numbers instead.")
        names = [f"class_{i}" for i in range(n_out)]
    return names


def load_groups(path):
    """Optional CSV with columns: label, prediction_group, follow_up_questions_draft (matched by class name)."""
    if not path: return {}
    with open(path, newline="", encoding="utf-8") as f:
        return {r["label"]: r for r in csv.DictReader(f)}


def collect_images(inp):
    p = Path(inp)
    if p.is_file(): return [p]
    files = sorted(q for q in p.rglob("*") if q.suffix.lower() in IMG_EXT)
    if not files: sys.exit(f"No images found in {inp}")
    return files


@torch.inference_mode()
def predict(model, files, batch_size=8, tta=False):
    """Returns an (N, n_classes) tensor of probabilities."""
    out = []
    for i in range(0, len(files), batch_size):
        x = torch.stack([TF(Image.open(f).convert("RGB")) for f in files[i:i + batch_size]])
        try:
            lo = model(x)
            if tta: lo = (lo + model(torch.flip(x, dims=[3])) + model(torch.flip(x, dims=[2]))) / 3
        except Exception:   # the traced model may be picky about batch shape: fall back to one image at a time
            lo = torch.cat([(model(x[j:j + 1]) if not tta else
                             (model(x[j:j + 1]) + model(torch.flip(x[j:j + 1], dims=[3])) + model(torch.flip(x[j:j + 1], dims=[2]))) / 3)
                            for j in range(len(x))])
        out.append(F.softmax(lo.float(), 1))
    return torch.cat(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", required=True, help="int8 TorchScript file, e.g. final_int8_torchscript.pt")
    ap.add_argument("--classes", help="classes.json from training (or a text file, one class per line)")
    ap.add_argument("--input", required=True, help="an image or a folder of images")
    ap.add_argument("--topk", type=int, default=3)
    ap.add_argument("--tta", action="store_true", help="also average with horizontal and vertical flips (3x slower, slightly better)")
    ap.add_argument("--batch-size", type=int, default=8)
    ap.add_argument("--threads", type=int, default=0, help="CPU threads (0 = PyTorch default)")
    ap.add_argument("--groups", help="optional CSV with label, prediction_group, follow_up_questions_draft")
    ap.add_argument("--out", help="optional CSV file for the results")
    a = ap.parse_args()
    if a.threads: torch.set_num_threads(a.threads)

    model = load_model(a.model)
    files = collect_images(a.input)
    t0 = time.time()
    probs = predict(model, files, a.batch_size, a.tta)
    dt = time.time() - t0
    names, groups = load_classes(a.classes, probs.shape[1]), load_groups(a.groups)
    k = min(a.topk, probs.shape[1])
    top_p, top_i = probs.topk(k, dim=1)

    rows = []
    for f, ps, ix in zip(files, top_p.tolist(), top_i.tolist()):
        row = {"image": str(f)}
        for r, (p, i) in enumerate(zip(ps, ix), 1):
            row[f"top{r}"], row[f"top{r}_prob"] = names[i], round(p, 4)
        g = groups.get(names[ix[0]])
        if g: row["group"], row["follow_up_questions"] = g.get("prediction_group", ""), g.get("follow_up_questions_draft", "")
        rows.append(row)
        print(f"\n{f}")
        for r, (p, i) in enumerate(zip(ps, ix), 1):
            print(f"  {r}. {names[i]:<60s} {100 * p:5.1f}%")
        if g: print(f"  group: {g.get('prediction_group', '')}")
    print(f"\n{len(files)} image(s) in {dt:.1f}s ({1000 * dt / len(files):.0f} ms/image{', TTA' if a.tta else ''})")
    if a.out:
        keys = sorted({k for r in rows for k in r}, key=lambda s: (s != "image", s))
        with open(a.out, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=keys); w.writeheader(); w.writerows(rows)
        print("saved", a.out)


if __name__ == "__main__":
    main()
