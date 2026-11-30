"""Tests : python -m pytest ia/tests   (depuis la racine du projet)

Les tests sur les données sont ignorés si data/ n'a pas encore été préparé (01 puis 02).
"""
import numpy as np
import pandas as pd
import pytest

from commun import DATA, VARIABLES, VARIABLES_SAUT, candidats_saut, decouper
from distances import haversine_m
from simulation import simuler_sauts
from tournees import bilan, plus_proche_voisin, resoudre_vrp

# ---------------------------------------------------------------- simulation « sauter un passage »


def test_aucun_saut_si_seuil_bas():
    r = simuler_sauts([1, 1, 1], [1, 5, 2], [5, 2, 1], [9, 9, 9], seuil=0)
    assert r["passages économisés"] == 0
    assert r["débordements"] == pytest.approx(1 / 3)          # seul le relevé à 5 déborde


def test_saut_cumule_les_remplissages():
    # on saute le 1er passage (score 0) : le 2e reçoit 2 + 3 = 5 > 4,5 -> débordement
    r = simuler_sauts([1, 1], [2, 3], [3, 1], [0, 9], seuil=0.5)
    assert r["passages économisés"] == 0.5
    assert r["débordements"] == 0.5


def test_jamais_deux_sauts_de_suite():
    r = simuler_sauts([1, 1, 1, 1], [1, 1, 1, 1], [1, 1, 1, 1], [0, 0, 0, 0], seuil=1)
    assert r["passages économisés"] == 0.5                      # 1 passage sur 2 au maximum


def test_saut_en_fin_de_serie_compte_le_passage_suivant():
    r = simuler_sauts([1, 2], [1, 3], [4, 1], [9, 0], seuil=0.5)
    assert r["débordements"] == 0                               # point 2 sauté : 3 + 1 = 4 -> pas de débordement
    r = simuler_sauts([1, 2], [1, 3], [4, 2], [9, 0], seuil=0.5)
    assert r["débordements"] == 0.5                             # point 2 : 3 + 2 = 5 > 4,5 -> 1 débordement


# ---------------------------------------------------------------- distances et tournées
def _petit_probleme():
    pts = [(47.30, -2.40), (47.31, -2.40), (47.32, -2.41), (47.30, -2.43), (47.29, -2.42), (47.33, -2.39)]
    dist = np.array([[1.3 * haversine_m(a, b) for b in pts] for a in pts])
    duree = dist / (35 / 3.6)
    service = np.r_[0, [600] * (len(pts) - 1)]
    return dist, duree, service


def test_haversine():
    assert haversine_m((47.3, -2.4), (47.3, -2.4)) == 0
    assert haversine_m((47.3, -2.4), (47.4, -2.4)) == pytest.approx(11_120, rel=0.01)   # 0,1° lat ≈ 11,1 km


def test_vrp_sert_tous_les_points_et_part_du_depot():
    dist, duree, service = _petit_probleme()
    tours = resoudre_vrp(dist, duree, service, 2, 8 * 3600, secondes=2)
    assert tours is not None
    assert all(t[0] == 0 and t[-1] == 0 for t in tours)
    assert sorted(i for t in tours for i in t if i != 0) == list(range(1, len(dist)))


def test_vrp_respecte_la_duree_et_garde_les_obligatoires():
    dist, duree, service = _petit_probleme()
    obligatoires = np.array([False, True, False, False, False, True])
    tours = resoudre_vrp(dist, duree, service, 1, 3000, obligatoires=obligatoires,
                         penalites=np.r_[0, [100] * 5], secondes=2)
    assert tours is not None
    servis = {i for t in tours for i in t}
    assert {1, 5} <= servis                                      # obligatoires servis
    assert all(b["heures"] <= 3000 / 3600 + 1e-6 for b in bilan(tours, dist, duree, service))


def test_vrp_pas_pire_que_plus_proche_voisin():
    dist, duree, service = _petit_probleme()
    km = lambda t: sum(dist[a][b] for a, b in zip(t, t[1:]))
    vrp = resoudre_vrp(dist, duree, service, 1, 10 ** 8, secondes=2)[0]
    assert km(vrp) <= km(plus_proche_voisin(dist, range(1, len(dist)))) + 1e-6


# ---------------------------------------------------------------- données : pas de fuite du futur
cap = DATA / "cap_atlantique.csv.gz"


@pytest.mark.skipif(not cap.exists(), reason="lancer 01_telecharger.py puis 02_preparer.py")
def test_variables_cap_atlantique_uniquement_passe():
    df = pd.read_csv(cap, parse_dates=["date"], nrows=50_000)
    assert "tonnage" not in VARIABLES and "taux" not in VARIABLES and "taux_n1" not in VARIABLES_SAUT
    df = df.sort_values(["cle", "date"])
    suivants = df.groupby("cle").nth(slice(1, None))
    precedents = df.groupby("cle").shift(1).loc[suivants.index]
    meme_jour_suivant = (suivants["date"] - precedents["date"]).dt.days == suivants["delta"]
    # taux_p1 = relevé du passage précédent (quand le précédent est bien le passage juste avant)
    assert (suivants.loc[meme_jour_suivant, "taux_p1"] == precedents.loc[meme_jour_suivant, "taux"]).all()


@pytest.mark.skipif(not cap.exists(), reason="lancer 01_telecharger.py puis 02_preparer.py")
def test_decoupage_temporel():
    df = pd.read_csv(cap, parse_dates=["date"], usecols=["date", "cle", "taux", "taux_n1", "delta_n1"])
    train, val, test = decouper(df)
    assert train.date.max() < val.date.min() <= val.date.max() < test.date.min()
    assert len(candidats_saut(test)) > 0


wyn = DATA / "wyndham.csv"


@pytest.mark.skipif(not wyn.exists(), reason="lancer 02_preparer.py")
def test_wyndham_poubelle_corrigee_et_pas_pleine():
    df = pd.read_csv(wyn)
    assert (df.loc[df.id_bac.astype(str) == "1511192", "type_dechet"] == "ordures").all()
    assert (df.remplissage < df.seuil).all()                    # on n'entraîne que sur les non pleines
