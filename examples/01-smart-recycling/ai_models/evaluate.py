"""Langkah 3: evaluasi SEKALI pada test set untuk model terpilih."""
import json
from pathlib import Path
import torch
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image
from sklearn.metrics import classification_report, confusion_matrix
from torch.utils.data import Dataset, DataLoader
from model_def import build_model, eval_transform

HERE = Path(__file__).parent
OUT = HERE / "artifacts" / "waste_classifier"
RAW = HERE / "datasets" / "raw"
cfg = json.load(open(OUT / "config.json"))
classes = json.load(open(OUT / "class_names.json"))
splits = json.load(open(HERE / "datasets" / "splits.json"))
dev = "cuda" if torch.cuda.is_available() else "cpu"
tf = eval_transform(cfg)


class Imgs(Dataset):
    def __len__(self):
        return len(splits["test"])
    def __getitem__(self, i):
        path, label = splits["test"][i]
        with Image.open(RAW / path) as im:
            return tf(im.convert("RGB")), label


if __name__ == "__main__":
    model = build_model(cfg["arch"], len(classes))
    model.load_state_dict(torch.load(OUT / "model.pth", map_location=dev))
    model.to(dev).eval()
    yt, yp = [], []
    with torch.no_grad():
        for x, y in DataLoader(Imgs(), 32, num_workers=2):
            yp += model(x.to(dev)).argmax(1).tolist()
            yt += y.tolist()
    print(f"Model: {cfg['arch']} (versi {cfg['version']}), jumlah test: {len(yt)}")
    print(classification_report(yt, yp, target_names=classes, digits=4))
    cm = confusion_matrix(yt, yp)
    plt.figure(figsize=(6, 5)); plt.imshow(cm, cmap="Blues"); plt.colorbar()
    plt.xticks(range(len(classes)), classes, rotation=45); plt.yticks(range(len(classes)), classes)
    for i, j in np.ndindex(cm.shape):
        plt.text(j, i, cm[i, j], ha="center", va="center")
    plt.xlabel("Prediksi"); plt.ylabel("Sebenarnya"); plt.tight_layout()
    plt.savefig(OUT / "confusion_matrix.png")
    print("Confusion matrix ->", OUT / "confusion_matrix.png")
