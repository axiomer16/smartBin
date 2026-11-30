"""Étape 1 : télécharge les données brutes Wyndham (data.gov.au) dans data/raw/.

Source : "Wyndham Smart Bin Daily Fill level", Wyndham City Council, licence CC BY 2.5 AU
https://data.gov.au/data/dataset/660a87c3-480e-498b-bfc3-ec84dc504b1c
"""
from pathlib import Path
from urllib.request import urlretrieve

URL = ("https://data.gov.au/data/dataset/660a87c3-480e-498b-bfc3-ec84dc504b1c"
       "/resource/58ef5329-3141-4019-be41-24f2584256bc/download/wyndham_smartbin_filllevel.json")
DEST = Path(__file__).parent / "data" / "raw" / "wyndham_smartbin_filllevel.json"

DEST.parent.mkdir(parents=True, exist_ok=True)
print("Téléchargement…")
urlretrieve(URL, DEST)
print(f"OK : {DEST} ({DEST.stat().st_size / 1e6:.1f} Mo)")
