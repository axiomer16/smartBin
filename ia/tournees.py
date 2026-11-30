"""Calcul des tournées (utilisé par 04_tournees.py et les tests). Ce n'est PAS de l'apprentissage :
c'est de l'optimisation (recherche opérationnelle). Aucune donnée d'entraînement.

- resoudre_vrp : solveur VRP de Google OR-Tools (gratuit, Apache 2.0). Répartit les points entre
  plusieurs conducteurs ET calcule l'ordre de passage, en respectant la durée de la journée.
  Points facultatifs : le solveur peut les laisser, en payant une pénalité (= priorités).
  Méthode : solution de départ « arc le moins cher », puis recherche locale guidée pendant un temps
  limité. Très proche de l'optimum en pratique, sans le prouver.
- plus_proche_voisin : l'ancienne méthode du projet (référence).
- kmeans_puis_itineraire : « découper la carte en zones puis faire l'itinéraire de chaque zone » (référence).
Convention : nœud 0 = dépôt ; matrices dist (m) et duree (s) ; service = temps d'arrêt (s) par nœud.
"""
import math

import numpy as np
from ortools.constraint_solver import pywrapcp, routing_enums_pb2
from sklearn.cluster import KMeans


def resoudre_vrp(dist, duree, service, nb_conducteurs, limite_s, noeuds=None,
                 obligatoires=None, penalites=None, secondes=20):
    """Renvoie la liste des tournées (listes de nœuds globaux, dépôt au début et à la fin) ou None."""
    idx = [0] + [i for i in (noeuds if noeuds is not None else range(1, len(dist))) if i != 0]
    man = pywrapcp.RoutingIndexManager(len(idx), nb_conducteurs, 0)
    rt = pywrapcp.RoutingModel(man)

    def cout(a, b):
        return int(dist[idx[man.IndexToNode(a)]][idx[man.IndexToNode(b)]])

    def temps(a, b):
        i, j = idx[man.IndexToNode(a)], idx[man.IndexToNode(b)]
        return int(duree[i][j] + service[i])

    rt.SetArcCostEvaluatorOfAllVehicles(rt.RegisterTransitCallback(cout))
    rt.AddDimension(rt.RegisterTransitCallback(temps), 0, int(limite_s), True, "temps")
    rt.GetDimensionOrDie("temps").SetGlobalSpanCostCoefficient(1)          # équilibre les journées
    if penalites is not None:
        for local, glob in enumerate(idx[1:], start=1):
            if not obligatoires[glob]:
                rt.AddDisjunction([man.NodeToIndex(local)], int(penalites[glob]))
    prm = pywrapcp.DefaultRoutingSearchParameters()
    prm.first_solution_strategy = routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC
    prm.local_search_metaheuristic = routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
    prm.time_limit.seconds = secondes
    sol = rt.SolveWithParameters(prm)
    if sol is None:
        return None
    tournees = []
    for v in range(nb_conducteurs):
        i, r = rt.Start(v), []
        while not rt.IsEnd(i):
            r.append(idx[man.IndexToNode(i)])
            i = sol.Value(rt.NextVar(i))
        tournees.append(r + [0])
    return tournees


def nb_conducteurs_minimal(dist, duree, service, limite_s, noeuds=None, maximum=15):
    for k in range(1, maximum + 1):
        if resoudre_vrp(dist, duree, service, k, limite_s, noeuds=noeuds, secondes=5) is not None:
            return k
    raise RuntimeError("Impossible de tout faire, même avec beaucoup de conducteurs : vérifier la durée de journée")


def plus_proche_voisin(dist, noeuds):
    r, restants = [0], set(noeuds) - {0}
    while restants:
        suivant = min(restants, key=lambda j: dist[r[-1]][j])
        r.append(suivant)
        restants.remove(suivant)
    return r + [0]


def kmeans_puis_itineraire(dist, duree, service, latlon, noeuds, k, graine=42):
    """latlon : tableau (n, 2) aligné sur les nœuds (ligne 0 = dépôt)."""
    lat0 = latlon[0][0]
    xy = np.c_[latlon[noeuds, 1] * 111_320 * math.cos(math.radians(lat0)), latlon[noeuds, 0] * 110_540]
    groupes = KMeans(n_clusters=k, n_init=10, random_state=graine).fit_predict(xy)
    return [resoudre_vrp(dist, duree, service, 1, 10 ** 8, noeuds=[noeuds[i] for i in np.where(groupes == c)[0]])[0]
            for c in range(k)]


def bilan(tournees, dist, duree, service):
    """Par conducteur : km, heures (trajet + arrêts), nombre d'arrêts."""
    res = []
    for r in tournees:
        km = sum(dist[a][b] for a, b in zip(r, r[1:])) / 1000
        h = (sum(duree[a][b] for a, b in zip(r, r[1:])) + sum(service[i] for i in r)) / 3600
        res.append({"km": km, "heures": h, "arrets": max(len(r) - 2, 0)})
    return res
