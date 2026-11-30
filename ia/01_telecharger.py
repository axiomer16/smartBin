"""Étape 1 : télécharge les données brutes dans data/raw/ (non versionné). ~60 Mo au total.

Sources (licences ouvertes, à citer) :
- Wyndham City Council (Australie), « Wyndham Smart Bin Daily Fill level », CC BY 2.5 AU
  https://data.gov.au/data/dataset/660a87c3-480e-498b-bfc3-ec84dc504b1c
  -> capteurs de remplissage, 1 mesure / jour, 2018-2021 (partie « capteurs »)
- Cap Atlantique (Loire-Atlantique, France), Licence Ouverte 2.0, data.gouv.fr
  « Tonnages collectés en points d'apport volontaire »   -> 380 000 collectes 2016-2026 (partie IA principale)
  « Points d'apport volontaire » et « ... par colonne »   -> coordonnées GPS des sites (tournées)

Usage : python 01_telecharger.py [--force]   (--force : retélécharger même si le fichier existe)
"""
import sys
from pathlib import Path
from urllib.request import Request, urlopen

BRUT = Path(__file__).parent / "data" / "raw"
DATA_GOUV = "https://www.data.gouv.fr/api/1/datasets/r/"
FICHIERS = {
    "wyndham_smartbin_filllevel.json": "https://data.gov.au/data/dataset/660a87c3-480e-498b-bfc3-ec84dc504b1c"
                                       "/resource/58ef5329-3141-4019-be41-24f2584256bc/download/wyndham_smartbin_filllevel.json",
    "cap_tonnage_pav.csv": DATA_GOUV + "8e09d0cc-107e-4d07-960c-a7a00863c3c5",
    "cap_pav_points.csv": DATA_GOUV + "26fea7ad-67cb-47a9-b36b-e93406b5cf02",
    "cap_pav_colonnes.csv": DATA_GOUV + "c0503e0e-85bd-41f0-b6d2-5a2bb6c577a1",
}

BRUT.mkdir(parents=True, exist_ok=True)
for nom, url in FICHIERS.items():
    dest = BRUT / nom
    if dest.exists() and "--force" not in sys.argv:
        print(f"déjà présent : {nom}")
        continue
    print(f"Téléchargement de {nom}…")
    with urlopen(Request(url, headers={"User-Agent": "smart-waste-etudiant"}), timeout=300) as r:
        dest.write_bytes(r.read())
    print(f"  OK ({dest.stat().st_size / 1e6:.1f} Mo)")
