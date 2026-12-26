"""SmartNetwork — cas pédagogique du rapport, Python 3.10+, sans dépendance.
Exécuter avec python SmartNetwork_verification.py (sans l'option -O).
Ce script contrôle les calculs du cas à cinq sites. Il ne simule pas un réseau réel.
"""
from collections import deque
from itertools import combinations
from heapq import heappop, heappush
from math import inf

V = "ABCDE"
# Liaison physique : coût (kDH), temps (ms), capacité par sens (Mbit/s).
DATA = {"AB": (10, 2, 5), "BC": (12, 2, 5), "CD": (9, 2, 10),
        "DE": (11, 2, 10), "AC": (15, 6, 6), "BD": (14, 6, 6),
        "CE": (15, 6, 6), "AE": (24, 11, 3)}
B_RES, B_CAP = 24, 12
# Renfort optionnel : coût en kDH, capacité ajoutée dans chaque sens.
OFFRES = {"AB": (6, 4), "BC": (6, 4), "CD": (6, 4), "DE": (6, 4), "AE": (10, 2)}

def cout(lot, catalogue=DATA):
    return sum(catalogue[e][0] for e in lot)

def lots(catalogue, budget, maximum):
    for k in range(1, maximum + 1):
        for lot in combinations(sorted(catalogue), k):
            if cout(lot, catalogue) <= budget:
                yield lot

def kruskal():
    parent = {v: v for v in V}
    def racine(v):
        while parent[v] != v:
            parent[v] = parent[parent[v]]
            v = parent[v]
        return v
    arbre = set()
    for e in sorted(DATA, key=lambda e: (DATA[e][0], e)):
        a, b = map(racine, e)
        if a != b:
            parent[a] = b
            arbre.add(e)
    assert len(arbre) == len(V)-1
    return arbre

def composante(reseau, source):
    vus = {source}
    pile = [source]
    while pile:
        u = pile.pop()
        for e in reseau:
            if u in e:
                v = e.replace(u, "")
                if v not in vus:
                    vus.add(v)
                    pile.append(v)
    return vus

def exposition(reseau):
    # Chaque retrait est un scénario distinct. Les paires peuvent se répéter.
    total = 0
    for e in reseau:
        k = len(composante(reseau - {e}, e[0]))
        total += k*(len(V)-k)
    return total

def proteger(arbre):
    options = DATA.keys() - arbre
    coupes = {e: composante(arbre - {e}, e[0]) for e in arbre}
    poids = {e: len(c)*(len(V)-len(c)) for e, c in coupes.items()}
    couverture = {l: {e for e, c in coupes.items() if (l[0] in c) != (l[1] in c)}
                  for l in options}
    def gain(lot):
        return sum(poids[e] for e in set().union(*(couverture[l] for l in lot)))
    def glouton(debut):
        choix = set(debut)
        while True:
            scores = {e: (gain(choix | {e})-gain(choix))/DATA[e][0]
                      for e in options - choix if cout(choix | {e}) <= B_RES}
            if not scores or max(scores.values()) <= 0:
                return choix
            choix.add(min(scores, key=lambda e: (-scores[e], e)))
    simple = glouton([])
    essais = [simple] + [glouton([e]) for e in sorted(options) if DATA[e][0] <= B_RES]
    meilleur = max(essais, key=lambda lot: (gain(lot), -cout(lot)))
    tous = [()] + list(lots({e: DATA[e] for e in options}, B_RES, len(options)))
    assert gain(meilleur) == max(map(gain, tous))  # spécifiquement sur cet exemple
    for lot in tous:
        assert exposition(arbre | set(lot)) == exposition(arbre)-gain(lot)
    print("Kruskal", sorted(arbre), cout(arbre), "kDH. Exposition", exposition(arbre))
    for nom, lot in [("Glouton", simple), ("Départs multiples", meilleur)]:
        print(nom, sorted(lot), "coût total", cout(arbre | lot), "kDH, exposition",
              exposition(arbre | lot))
    return arbre | meilleur

def adjacence(poids):
    adj = {u: {} for u in V}
    for (a, b), p in poids.items():
        adj[a][b] = adj[b][a] = p
    return adj

def propager(adj, d, parent, file, zone):
    while file:
        dist, u = heappop(file)
        if dist != d[u]:
            continue
        for v, p in adj[u].items():
            if v in zone and dist + p < d[v]:
                d[v], parent[v] = dist+p, u
                heappush(file, (d[v], v))
    return d, parent

def dijkstra(poids, s):
    d = dict.fromkeys(V, inf)
    d[s] = 0
    return propager(adjacence(poids), d, {s: None}, [(0, s)], set(V))

def reparer(poids, s, e, nouveau, d0, p0, seuil=0.60):
    """Une modification isolée. Les copies facilitent la vérification des essais."""
    avant = poids
    ancien = poids[e]
    poids = poids.copy()
    if nouveau == inf:
        del poids[e]
    else:
        poids[e] = nouveau
    adj = adjacence(poids)
    d, parent, file = d0.copy(), p0.copy(), []
    a, b = e
    if nouveau < ancien:
        for u, v in [(a, b), (b, a)]:
            if d[u]+nouveau < d[v]:
                d[v], parent[v] = d[u]+nouveau, u
                heappush(file, (d[v], v))
        return propager(adj, d, parent, file, set(V))[0], "baisse"
    if parent.get(a) == b:
        a, b = b, a
    if parent.get(b) != a:
        return d, "hors arbre"
    zone = {b}
    enfants = {v: [] for v in V}
    for v, u in parent.items():
        if u is not None:
            enfants[u].append(v)
    pile = [b]
    while pile:
        v = pile.pop()
        zone.update(enfants[v])
        pile.extend(enfants[v])
    # Fraction des incidences AVANT modification dans la zone.
    ratio = sum(v in zone for lien in avant for v in lien)/(2*len(avant))
    if ratio >= seuil:
        return dijkstra(poids, s)[0], "complet"
    for v in zone:
        d[v], parent[v] = inf, None
        for u, p in adj[v].items():
            if u not in zone and d[u]+p < d[v]:
                d[v], parent[v] = d[u]+p, u
        if d[v] < inf:
            heappush(file, (d[v], v))
    return propager(adj, d, parent, file, zone)[0], "local"

def tester_routes(reseau):
    poids = {e: DATA[e][1] for e in sorted(reseau)}
    stats = {}
    for s in V:
        d, p = dijkstra(poids, s)
        for e in poids:
            for val in (inf, poids[e]+6, poids[e]-1):
                modifie = poids.copy()
                if val == inf:
                    del modifie[e]
                else:
                    modifie[e] = val
                obtenu, mode = reparer(poids, s, e, val, d, p)
                assert obtenu == dijkstra(modifie, s)[0]
                stats[mode] = stats.get(mode, 0)+1
                if s == "A" and e == "CD" and val == inf:
                    print("Distances depuis A", d, "puis coupure CD", obtenu, mode)
    print("Mises à jour vérifiées", sum(stats.values()), stats)

def capacites(reseau, lot=()):
    c = {u: dict.fromkeys(V, 0) for u in V}
    for e in reseau:
        a, b = e
        c[a][b] = c[b][a] = DATA[e][2]+(OFFRES[e][1] if e in lot else 0)
    return c

def augmenter(r, valeur=0):
    # Edmonds-Karp. r contient les capacités résiduelles dans les deux sens.
    while True:
        q, pred = deque("A"), {"A": None}
        while q:
            u = q.popleft()
            for v in V:
                if r[u][v] > 0 and v not in pred:
                    q.append(v)
                    pred[v] = u
        if "E" not in pred:
            return valeur, r, set(pred)
        chemin, v = [], "E"
        while v != "A":
            chemin.append((pred[v], v))
            v = pred[v]
        delta = min(r[u][v] for u, v in chemin)
        for u, v in chemin:
            r[u][v] -= delta
            r[v][u] += delta
        valeur += delta

def investir(reseau):
    base, residuel, gauche = augmenter(capacites(reseau))
    vers_puits = {"E"}
    pile = ["E"]
    while pile:
        v = pile.pop()
        for u in V:
            if residuel[u][v] > 0 and u not in vers_puits:
                vers_puits.add(u)
                pile.append(u)
    coupes = [gauche, set(V)-vers_puits]
    print("Flot de base", base, "côtés source des coupes", *map(sorted, coupes))
    retenus, exhaustif = {}, {}
    for lot in lots(OFFRES, B_CAP, 2):
        # Ce calcul à froid sert uniquement de témoin.
        exhaustif[lot] = augmenter(capacites(reseau, lot))[0]
        if not all(any((a in c) != (b in c) for a, b in lot) for c in coupes):
            assert exhaustif[lot] == base
            continue
        r = {u: ligne.copy() for u, ligne in residuel.items()}
        for e in lot:
            a, b = e
            r[a][b] += OFFRES[e][1]
            r[b][a] += OFFRES[e][1]
        retenus[lot] = augmenter(r, base)[0]
        assert retenus[lot] == exhaustif[lot]
    assert max(retenus.values()) == max(exhaustif.values()) == 12
    print("Lots non vides admissibles", len(exhaustif), "après filtrage", retenus)
    print("Meilleure offre seule", max(f for lot, f in exhaustif.items() if len(lot)==1))

if __name__ == "__main__":
    reseau = proteger(kruskal())
    tester_routes(reseau)
    investir(reseau)
    print("Contrôles terminés.")
