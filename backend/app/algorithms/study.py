"""Explications rejouées hors chronométrage. Les courbes retiennent les plans réellement évalués."""
from .engine import augment, graph, label, repair, rescue, reinforce


def key(pair):
    return ":".join(sorted(pair))


def path_keys(path):
    return [key(pair) for pair in zip(path, path[1:])]


def frontier(plans, budget):
    """Meilleur résultat réalisable à chaque seuil de dépense observé."""
    points = []
    for price, value in sorted(plans, key=lambda item: (item[0], -item[1])):
        if not points or value > points[-1][1] or (len(plans)<=40 and price>points[-1][0]):
            points.append([price, max(value,points[-1][1] if points else 0)])
    if points[-1][0] < budget:
        points.append([budget, points[-1][1]])
    return points


def frame(title, detail, edges=(), focus=(), nodes=()):
    return dict(title=title, detail=detail, edges=list(edges), focus=list(focus), nodes=list(nodes))


def construction(out, n, strategies, results, best):
    tree, base, chosen, paid, protected = best
    plans = [(0, 0)]
    checks = []
    for name in strategies:
        checks.append(0)
        rescue(n, name, audit=plans, checks=checks)
    steps, current, cost = [], [], 0
    for link in sorted(n.links, key=lambda e: (e.cost_dh, e.key)):
        edge = key(link.key)
        take = link in tree
        if take:
            current.append(edge)
            cost += link.cost_dh
        steps.append(frame(("Relier " if take else "Écarter ") + label([link.key]),
                           ("Deux composantes réunies" if take else "Cycle évité") +
                           f" · câble {link.cost_dh} DH · arbre {cost} DH", current, [edge]))
    for pair in chosen:
        current.append(key(pair))
        cost += next(e.cost_dh for e in n.links if e.key == pair)
        steps.append(frame("Ajouter le secours " + label([pair]), f"Coût cumulé {cost} DH", current, [key(pair)]))
    steps.append(frame("Plan recommandé", f"{protected}/{len(tree)} coupures tolérées · {cost} DH",
                       current, [key(k) for k in chosen]))
    cheap = results[1]
    advice = f"Prévoir {base+paid} DH au total, dont {paid} DH de secours pour protéger {protected}/{len(tree)} liaisons de l’arbre."
    if cheap[4] < protected:
        advice += f" Le tri par prix en protège {cheap[4]} sous le même plafond."
    elif cheap[3] > paid:
        advice += f" À couverture égale, économie de {cheap[3]-paid} DH face au tri par prix."
    elif not protected:
        advice += " Aucun secours utile retenu. Vérifier les câbles disponibles et le budget."
    exact = "exact" in strategies
    advice += " Optimum sur cet arbre." if exact else " Meilleure heuristique observée, sans garantie d’optimalité."
    out.update(mode="kruskal", steps=steps, cost=[r[3] for r in results], base=base,
               work=checks, workLabel="Tests de secours",
               curve=frontier([(p,100*v/len(tree)) for p,v in plans], n.resilience_budget_dh),
               exact=exact, advice=advice)


def routing(out, s, g, old, parents, link, method, full, local, path, ms, reference):
    zone, events = set(), []
    distances, _, scans, _, decision = repair(g,s.source,old,parents,link.key,link.latency_ms,
                                              s.threshold,zone,events)
    if decision != method or scans != local:
        raise ValueError("Rejeu de l’incident incohérent.")
    before = []
    v = s.target
    while v in parents:
        before.append(v)
        v = parents[v]
    before.reverse()
    incident = key(link.key)
    change = "Panne" if s.change == "failure" else f"Nouvelle latence {ms(s.delay)}"
    steps = [frame("Trajet initial", f"{ms(old[s.target])} · "+(" → ".join(before) or "aucun trajet"),
                   path_keys(before)),
             frame(change+" · "+label([link.key]), f"Zone détectée · {len(zone)}/{len(g)} sites · {method} · seuil {s.threshold:.0%}",
                   path_keys(before), [incident], sorted(zone))]
    edges = []
    for u,parent,d in events:
        if parent is not None:
            edges.append(key((parent,u)))
        steps.append(frame(f"Traiter le site {u}",f"Distance depuis {s.source} · {ms(d)}",edges,[incident],[u]))
    steps.append(frame("Trajet après incident", f"{ms(distances[s.target])} · "+(" → ".join(path) or "aucun trajet"),
                       path_keys(path), [incident], sorted(zone)))
    saved = full-local
    advice = {"aucun impact":"Conserver les distances précédentes.",
              "réparation locale":"Réparer les chemins touchés.",
              "recalcul complet":"Repartir de la source, le seuil de recalcul est dépassé."}[method]
    if distances[s.target] == float("inf"):
        advice = "Trajet impossible. Rétablir la connectivité avant de router le trafic. " + advice
    advice += f" {local} examens de voisins contre {full} pour le calcul complet."
    if saved > 0:
        advice += f" Réduction de {100*saved/full:.1f} % des examens, hors détection de zone."
    out.update(mode="dijkstra",steps=steps,work=[full,local],workLabel="Arcs examinés",advice=advice,
               latencies=[ms(reference),ms(distances[s.target])],zone=sorted(zone),before=before,after=path,incident=incident,decision=method,
               changed=[u for u in g if old[u]!=distances[u]],threshold=s.threshold)


def investment(out, s, results, win):
    n = s.network
    initial = results[0][0][0]
    plans = [(0,initial)]
    for mode in ("cold","warm"):
        reinforce(s,mode,audit=plans)
    costs = [r[0][1] for r in results]
    complete = not any(r[3] for r in results)
    offers = {o.key:o for o in n.offers}
    residual = graph(n,"capacity_mbps")
    steps, purchased, cuts = [], [], []
    total = paid = 0
    for purchase in (None, *win[2]):
        if purchase:
            u,v = purchase
            offer = offers[purchase]
            residual[u][v] += offer.extra_mbps
            residual[v][u] += offer.extra_mbps
            purchased.append(key(purchase))
            paid += offer.price_dh
            steps.append(frame("Renforcer "+label([purchase]),
                               f"+{offer.extra_mbps} Mbit/s de capacité · cumul {paid} DH",purchased,[key(purchase)]))
        events = []
        _, side, _ = augment(residual,s.source,s.target,events)
        for path,delta in events:
            total += delta
            steps.append(frame(f"Augmenter de {delta} Mbit/s",f"Flux {total} Mbit/s · "+" → ".join(path),
                               path_keys(path)))
        cut = [key(e.key) for e in n.links if (e.source in side)!=(e.target in side)]
        cuts.append(len(steps))
        steps.append(frame("Coupe minimale" if purchase else "Coupe minimale initiale",
                           f"Flux {total} Mbit/s · Liaisons de la coupe · {len(cut)} · {paid} DH",
                           purchased,cut,sorted(side)))
    if (total,paid)!=win[:2]:
        raise ValueError("Rejeu du plan de capacité incohérent.")
    advice = (f"Renforcer {label(win[2])} pour {paid} DH. Gain de {total-initial} Mbit/s." if paid
              else "Conserver le réseau actuel. Aucun gain trouvé sous ce budget parmi les offres étudiées.")
    if total>results[1][0][0]:
        advice += f" Les achats combinés apportent {total-results[1][0][0]} Mbit/s de plus que la meilleure offre seule."
    if not complete:
        advice += " Limite de recherche atteinte, optimum non garanti."
    out.update(mode="flow",steps=steps,cost=costs,work=[r[1] for r in results],
               workLabel="Augmentations cumulées",plans=[r[2] for r in results],cuts=cuts,
               curve=frontier(plans,n.capacity_budget_dh),exact=complete,advice=advice)
