"""Réseaux fictifs de soutenance. Aucun tarif ou emplacement réel."""
from .models import Network


def example(size: int) -> Network:
    if size not in (10, 50, 100):
        raise ValueError("Taille non prise en charge")
    last = size - 1
    width = 5 if size == 10 else 10
    sites, links, offers = [], [], []
    for i in range(size):
        row, col = divmod(i, width)
        if row % 2:
            col = width - 1 - col
        sites.append(dict(id=str(i), name=f"Relais {i}", latitude=33.65-row*.023,
                          longitude=-7.72+col*.028))
    for i in range(last):
        ends = dict(source=str(i), target=str(i+1))
        bottleneck = i in (0, last-1)
        links.append(dict(**ends, cost_dh=1800+100*(i%5), latency_ms=1,
                          capacity_mbps=5 if bottleneck else 24))
        if bottleneck:
            offers.append(dict(**ends, price_dh=6000, extra_mbps=4))
    # Le grand secours central concurrence deux achats complémentaires.
    for a,b,price in [(0,round(.56*last),12000),(round(.44*last),last,12000),
                      (round(.16*last),round(.84*last),13000),
                      (1,round(.35*last),9000),(round(.65*last),last-1,9500)]:
        links.append(dict(source=str(a), target=str(b), cost_dh=price,
                          latency_ms=b-a+3, capacity_mbps=2))
    return Network(name=f"Corridor simulé · {size} sites",sites=sites,links=links,
                   offers=offers,resilience_budget_dh=24000,capacity_budget_dh=12000)
