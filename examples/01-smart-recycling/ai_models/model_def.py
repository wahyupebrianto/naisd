"""Satu-satunya definisi arsitektur + preprocessing. Dipakai train.py, evaluate.py, dan backend."""
import torch.nn as nn
from torchvision import models, transforms


class SmallCNN(nn.Module):
    def __init__(self, n_classes):
        super().__init__()
        def block(i, o):
            return nn.Sequential(nn.Conv2d(i, o, 3, padding=1), nn.BatchNorm2d(o), nn.ReLU(), nn.MaxPool2d(2))
        self.features = nn.Sequential(block(3, 32), block(32, 64), block(64, 128), block(128, 128))
        self.head = nn.Sequential(nn.AdaptiveAvgPool2d(1), nn.Flatten(), nn.Dropout(0.3), nn.Linear(128, n_classes))

    def forward(self, x):
        return self.head(self.features(x))


def build_model(arch, n_classes, pretrained=False):
    if arch == "small_cnn":
        return SmallCNN(n_classes)
    if arch == "mobilenet_v2":
        m = models.mobilenet_v2(weights="DEFAULT" if pretrained else None)
        m.classifier[1] = nn.Linear(m.last_channel, n_classes)
        return m
    raise ValueError(f"unknown arch: {arch}")


def eval_transform(cfg):
    s = cfg["image_size"]
    return transforms.Compose([
        transforms.Resize((s, s)),
        transforms.ToTensor(),
        transforms.Normalize(cfg["mean"], cfg["std"]),
    ])
