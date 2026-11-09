"""Langkah 2: latih SmallCNN vs MobileNetV2, pilih terbaik berdasarkan F1 VALIDASI (test set tidak disentuh)."""
import copy, json, time
from pathlib import Path
import torch, torch.nn as nn
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image
from sklearn.metrics import accuracy_score, f1_score
from torch.utils.data import Dataset, DataLoader
from torchvision import transforms
from model_def import build_model, eval_transform

HERE = Path(__file__).parent
cfg = json.load(open(HERE / "config.json"))
RAW = HERE / "datasets" / "raw"
OUT = HERE / "artifacts" / "waste_classifier"
splits = json.load(open(HERE / "datasets" / "splits.json"))
classes = splits["classes"]
dev = "cuda" if torch.cuda.is_available() else "cpu"
amp = dev == "cuda"

S = cfg["image_size"]
train_tf = transforms.Compose([
    transforms.Resize((S, S)), transforms.RandomHorizontalFlip(), transforms.RandomRotation(15),
    transforms.ColorJitter(0.2, 0.2, 0.2), transforms.ToTensor(),
    transforms.Normalize(cfg["mean"], cfg["std"]),
])
val_tf = eval_transform(cfg)  # preprocessing yang sama persis dengan inferensi


class Imgs(Dataset):
    def __init__(self, items, tf):
        self.items, self.tf = items, tf
    def __len__(self):
        return len(self.items)
    def __getitem__(self, i):
        path, label = self.items[i]
        with Image.open(RAW / path) as im:
            return self.tf(im.convert("RGB")), label


@torch.no_grad()
def evaluate(model, loader, lossf):
    model.eval()
    yt, yp, tot = [], [], 0.0
    for x, y in loader:
        x, y = x.to(dev), y.to(dev)
        out = model(x)
        tot += lossf(out, y).item() * len(y)
        yp += out.argmax(1).tolist()
        yt += y.tolist()
    return tot / len(yt), accuracy_score(yt, yp), f1_score(yt, yp, average="macro")


def run(arch, bs):
    torch.manual_seed(cfg["seed"])
    tl = DataLoader(Imgs(splits["train"], train_tf), bs, shuffle=True, num_workers=cfg["num_workers"])
    vl = DataLoader(Imgs(splits["val"], val_tf), bs, num_workers=cfg["num_workers"])
    model = build_model(arch, len(classes), pretrained=True).to(dev)
    opt = torch.optim.Adam(model.parameters(), lr=cfg["models"][arch]["lr"])
    lossf = nn.CrossEntropyLoss()
    scaler = torch.amp.GradScaler(dev, enabled=amp)
    hist, best = [], {"f1": -1}
    for ep in range(1, cfg["epochs"] + 1):
        model.train()
        tot = 0.0
        for x, y in tl:
            x, y = x.to(dev), y.to(dev)
            opt.zero_grad()
            with torch.autocast(dev, enabled=amp):
                loss = lossf(model(x), y)
            scaler.scale(loss).backward()
            scaler.step(opt)
            scaler.update()
            tot += loss.item() * len(y)
        vloss, vacc, vf1 = evaluate(model, vl, lossf)
        hist.append({"epoch": ep, "train_loss": tot / len(splits["train"]), "val_loss": vloss, "val_acc": vacc, "val_f1": vf1})
        print(f"[{arch}] ep {ep:02d} train_loss {hist[-1]['train_loss']:.4f} val_loss {vloss:.4f} val_acc {vacc:.4f} val_f1 {vf1:.4f}")
        if vf1 > best["f1"]:
            best = {"f1": vf1, "state": copy.deepcopy(model.state_dict())}
    return {"arch": arch, "f1": best["f1"], "state": best["state"], "hist": hist}


if __name__ == "__main__":
    results = []
    for arch in cfg["models"]:
        bs = cfg["batch_size"]
        while True:
            try:
                results.append(run(arch, bs))
                break
            except torch.cuda.OutOfMemoryError:  # GPU 4 GB: turunkan batch otomatis
                torch.cuda.empty_cache()
                bs //= 2
                print(f"OOM -> batch size {bs}")
                if bs < 2:
                    raise
    best = max(results, key=lambda r: r["f1"])
    print("\nRingkasan (val F1):", {r["arch"]: round(r["f1"], 4) for r in results}, "-> terbaik:", best["arch"])

    OUT.mkdir(parents=True, exist_ok=True)
    torch.save(best["state"], OUT / "model.pth")
    json.dump(classes, open(OUT / "class_names.json", "w"))
    json.dump({"arch": best["arch"], "image_size": S, "mean": cfg["mean"], "std": cfg["std"],
               "version": time.strftime("%Y%m%d-%H%M%S"), "val_f1": round(best["f1"], 4), "seed": cfg["seed"]},
              open(OUT / "config.json", "w"), indent=2)
    json.dump({r["arch"]: r["hist"] for r in results}, open(OUT / "history.json", "w"), indent=2)

    fig, ax = plt.subplots(1, 2, figsize=(10, 4))
    for r in results:
        ax[0].plot([h["val_loss"] for h in r["hist"]], label=r["arch"])
        ax[1].plot([h["val_f1"] for h in r["hist"]], label=r["arch"])
    ax[0].set_title("Validation loss"); ax[1].set_title("Validation macro-F1")
    for a in ax:
        a.set_xlabel("epoch"); a.legend()
    plt.tight_layout(); plt.savefig(OUT / "curves.png")
    print("Tersimpan di", OUT)
