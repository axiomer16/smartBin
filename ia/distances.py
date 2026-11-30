"""Matrices de distances (m) et de durées (s) entre points, sur la VRAIE route si possible.

Ordre de priorité :
1. OSRM, si la variable d'environnement OSRM_URL est définie :
   - http://localhost:5000          -> votre propre serveur OSRM (gratuit, voir ia/README.md), usage illimité
   - https://router.project-osrm.org -> serveur de démonstration public : OK pour des tests ponctuels,
                                        interdit pour une vraie application (conditions d'utilisation)
2. Sinon : vol d'oiseau x 1,3 (facteur de détour moyen) à 35 km/h — approximation, à signaler.
Les réponses OSRM sont mises en cache dans resultats/cache_osrm/ (pas de requêtes répétées).
Données routières © OpenStreetMap contributors (ODbL).
"""
import hashlib
import json
import math
import os
import urllib.request
from pathlib import Path

import numpy as np

CACHE = Path(__file__).parent / "resultats" / "cache_osrm"
DETOUR, VITESSE_KMH = 1.3, 35
BLOC = 50                 # OSRM limite le nombre de coordonnées par requête : on découpe en blocs


def haversine_m(a, b):
    lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 2 * 6_371_000 * math.asin(math.sqrt(h))


def _osrm(points, url_base):
    """Matrice OSRM complète, découpée en blocs de BLOC x BLOC points."""
    n = len(points)
    dist, duree = np.zeros((n, n)), np.zeros((n, n))
    blocs = [list(range(i, min(i + BLOC, n))) for i in range(0, n, BLOC)]
    for src in blocs:
        for dst in blocs:
            idx = src + [j for j in dst if j not in src]
            coords = ";".join(f"{points[i][1]:.6f},{points[i][0]:.6f}" for i in idx)
            sources = ";".join(str(k) for k in range(len(src)))
            dests = ";".join(str(idx.index(j)) for j in dst)
            url = (f"{url_base.rstrip('/')}/table/v1/driving/{coords}"
                   f"?sources={sources}&destinations={dests}&annotations=distance,duration")
            req = urllib.request.Request(url, headers={"User-Agent": "smart-waste-etudiant"})
            with urllib.request.urlopen(req, timeout=60) as r:
                rep = json.loads(r.read().decode())
            if rep.get("code") != "Ok":
                raise RuntimeError(f"OSRM : {rep.get('code')} {rep.get('message', '')}")
            dist[np.ix_(src, dst)] = np.array(rep["distances"], dtype=float)
            duree[np.ix_(src, dst)] = np.array(rep["durations"], dtype=float)
    return dist, duree


def matrices(points):
    """points = [(lat, lon), …]. Renvoie (distances en m, durées en s, description de la source)."""
    url = os.environ.get("OSRM_URL")
    if url:
        CACHE.mkdir(parents=True, exist_ok=True)
        cle = hashlib.sha1((url + repr([(round(a, 6), round(b, 6)) for a, b in points])).encode()).hexdigest()[:16]
        fichier = CACHE / f"{cle}.json"
        if not fichier.exists():
            dist, duree = _osrm(points, url)
            fichier.write_text(json.dumps({"distances": dist.tolist(), "durations": duree.tolist()}))
        rep = json.loads(fichier.read_text())
        return np.array(rep["distances"]), np.array(rep["durations"]), f"route réelle (OSRM, {url})"
    dist = np.array([[DETOUR * haversine_m(a, b) for b in points] for a in points])
    return dist, dist / (VITESSE_KMH / 3.6), f"vol d'oiseau x{DETOUR} à {VITESSE_KMH} km/h (définir OSRM_URL pour la vraie route)"
