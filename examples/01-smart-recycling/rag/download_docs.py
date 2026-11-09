"""Langkah 6a: unduh dokumen publik ke documents/raw. Yang gagal dilewati (unduh manual bila perlu)."""
import re
from pathlib import Path
from urllib.parse import urljoin
import requests

RAW = Path(__file__).parent / "documents" / "raw"
RAW.mkdir(parents=True, exist_ok=True)
H = {"User-Agent": "Mozilla/5.0"}

PAGES = {
    "epa_recycling_basics.html": "https://www.epa.gov/recycle/recycling-basics-and-benefits",
    "epa_how_to_recycle.html": "https://www.epa.gov/recycle/how-do-i-recycle-common-recyclables",
    "epa_reduce_reuse.html": "https://www.epa.gov/recycle/reducing-and-reusing-basics",
    "epa_faq.html": "https://www.epa.gov/recycle/frequent-questions-recycling",
}
UNEP_PAGE = "https://wedocs.unep.org/items/35525547-da55-4563-bba8-df00a4e43ec2"

for name, url in PAGES.items():
    try:
        r = requests.get(url, headers=H, timeout=30)
        r.raise_for_status()
        (RAW / name).write_bytes(r.content)
        print("OK  ", name, len(r.content) // 1024, "KB")
    except Exception as e:
        print("SKIP", name, "->", e)

try:  # UNEP: cari link PDF di halaman item
    html = requests.get(UNEP_PAGE, headers=H, timeout=30).text
    links = re.findall(r'href="([^"]*(?:\.pdf|/download)[^"]*)"', html)
    links = sorted(links, key=lambda l: "bitstream" not in l)
    r = requests.get(urljoin(UNEP_PAGE, links[0]), headers=H, timeout=120)
    r.raise_for_status()
    assert r.content[:4] == b"%PDF"
    (RAW / "unep_waste_segregation.pdf").write_bytes(r.content)
    print("OK   unep_waste_segregation.pdf")
except Exception as e:
    print("SKIP UNEP PDF ->", e, "\n     Unduh manual dari", UNEP_PAGE, "ke", RAW)
