"""Download TrashNet dari Kaggle ke ai_models/datasets/raw (butuh kaggle.json / login kagglehub).
Fallback: unduh manual lalu ekstrak ke ai_models/datasets/raw/."""
import shutil
from pathlib import Path
import kagglehub

raw = Path(__file__).resolve().parent.parent / "ai_models" / "datasets" / "raw"
src = kagglehub.dataset_download("feyzazkefe/trashnet")
shutil.copytree(src, raw, dirs_exist_ok=True)
print("Dataset ->", raw)
