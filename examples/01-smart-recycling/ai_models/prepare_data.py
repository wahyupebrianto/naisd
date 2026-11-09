"""Langkah 1: split stratified 70/15/15 -> datasets/splits.json (daftar path per split)."""
import json
from collections import Counter
from pathlib import Path
from sklearn.model_selection import train_test_split

HERE = Path(__file__).parent
cfg = json.load(open(HERE / "config.json"))
RAW = HERE / "datasets" / "raw"
CLASSES = ["cardboard", "glass", "metal", "paper", "plastic", "trash"]

# kelas = nama folder induk gambar (struktur folder Kaggle tidak masalah)
items = [(p.relative_to(RAW).as_posix(), CLASSES.index(p.parent.name.lower()))
         for p in RAW.rglob("*")
         if p.suffix.lower() in {".jpg", ".jpeg", ".png"} and p.parent.name.lower() in CLASSES]
if not items:
    raise SystemExit("Tidak ada gambar. Letakkan TrashNet di ai_models/datasets/raw/ (folder per kelas).")

y = [l for _, l in items]
tr_frac, va_frac, te_frac = cfg["split"]
train, rest = train_test_split(items, train_size=tr_frac, stratify=y, random_state=cfg["seed"])
val, test = train_test_split(rest, train_size=va_frac / (va_frac + te_frac),
                             stratify=[l for _, l in rest], random_state=cfg["seed"])

json.dump({"classes": CLASSES, "train": train, "val": val, "test": test},
          open(HERE / "datasets" / "splits.json", "w"))

print(f"Total gambar: {len(items)}")
print(f"{'kelas':<10}" + "".join(f"{n:>7}" for n in ("train", "val", "test")))
for i, c in enumerate(CLASSES):
    print(f"{c:<10}" + "".join(f"{Counter(l for _, l in s)[i]:>7}" for s in (train, val, test)))
