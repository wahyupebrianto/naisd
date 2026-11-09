import json
import os
import sys
from pathlib import Path
import torch
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "ai_models"))  # lokal; di Docker model_def.py sudah di folder yang sama
from model_def import build_model, eval_transform

DIR = Path(os.getenv("MODEL_DIR", ROOT / "ai_models" / "artifacts" / "waste_classifier"))
cfg = json.load(open(DIR / "config.json"))
classes = json.load(open(DIR / "class_names.json"))
dev = "cuda" if torch.cuda.is_available() else "cpu"

model = build_model(cfg["arch"], len(classes))
model.load_state_dict(torch.load(DIR / "model.pth", map_location=dev))
model.to(dev).eval()
tf = eval_transform(cfg)  # preprocessing sama persis dengan training


def predict(img: Image.Image):
    x = tf(img.convert("RGB")).unsqueeze(0).to(dev)
    with torch.no_grad():
        p = torch.softmax(model(x), dim=1)[0]
    i = int(p.argmax())
    return {"class": classes[i], "confidence": round(float(p[i]), 4)}
