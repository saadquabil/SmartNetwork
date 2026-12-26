"""Contrôles indépendants des chiffres présentés dans le laboratoire."""
import sys
from pathlib import Path
import unittest
from itertools import combinations
import networkx as nx

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
from app.main import DEMO
from app.examples import example
from app.models import Network
from app.studio import Scenario, simulate


def graph(n):
    g = nx.Graph()
    for link in n.links:
        g.add_edge(*link.key, capacity=link.capacity_mbps, price=link.cost_dh, latency=link.latency_ms)
    return g


def subsets(items):
    for count in range(len(items)+1):
        yield from combinations(items,count)


class Lab(unittest.TestCase):
    def test_curves(self):
        for n in (DEMO,example(10),example(50),example(100)):
            a,b = n.sites[0].id, n.sites[-1].id
            g = graph(n)
            tree = nx.minimum_spanning_tree(g,weight="price")
            extras = [e for e in g.edges if not tree.has_edge(*e)]
            plans = []
            for chosen in subsets(extras):
                plan = tree.copy()
                plan.add_edges_from(chosen)
                cost = sum(g[u][v]['price'] for u,v in chosen)
                protected = tree.number_of_edges()-len(list(nx.bridges(plan)))
                plans.append((cost,100*protected/tree.number_of_edges()))
            self.check_curve(n,"kruskal",plans,n.resilience_budget_dh)
            plans = []
            for chosen in subsets(n.offers):
                plan = g.copy()
                for o in chosen:
                    plan[o.source][o.target]['capacity'] += o.extra_mbps
                plans.append((sum(o.price_dh for o in chosen),nx.maximum_flow_value(plan,a,b)))
            self.check_curve(n,"flow",plans,n.capacity_budget_dh)

    def check_curve(self,n,mode,plans,budget):
        s = Scenario(network=n,mode=mode,source=n.sites[0].id,target=n.sites[-1].id)
        r = simulate(s)
        study = r["study"]
        self.assertTrue(study["exact"])
        self.assertEqual(budget,study["curve"][-1][0])
        for price,_ in plans:
            if price<=budget:
                actual = max(v for p,v in study["curve"] if p<=price)
                self.assertAlmostEqual(actual,max(v for p,v in plans if p<=price))
        self.assertEqual(len(study["work"]),len(r["rows"]))
        self.assertEqual(study["curve"][-1][1],max(row["value"] for row in r["rows"]))

    def test_corridors_and_incidents(self):
        for size in (10,50,100):
            n = example(size)
            self.assertEqual(n,Network.model_validate_json((ROOT / f"data/corridor-{size}.json").read_bytes()))
            for index,decision in [(0,"recalcul complet"),(size-2,"réparation locale"),(size-1,"aucun impact")]:
                target=str(size-1)
                s=Scenario(network=n,mode="dijkstra",source="0",target=target,index=index)
                study=simulate(s)["study"]
                self.assertEqual(study["decision"],decision)
                g=graph(n)
                self.assertEqual(nx.path_weight(g,study["before"],'latency'),size-1)
                g.remove_edge(*n.links[index].key)
                self.assertEqual(nx.path_weight(g,study["after"],'latency'),
                                 nx.shortest_path_length(g,'0',target,weight='latency'))
                self.assertEqual(study['latencies'][0],study['latencies'][1])

    def test_disconnected_and_zero_budget(self):
        n=DEMO.model_copy(update=dict(links=DEMO.links[:4], offers=[], resilience_budget_dh=0))
        s=Scenario(network=n,mode='kruskal',source='A',target='E',index=1)
        self.assertEqual(simulate(s)['study']['curve'],[[0,0]])
        s.mode='dijkstra'
        d=simulate(s)['study']
        self.assertEqual(d['after'],[])
        self.assertEqual(d['latencies'],['inaccessible','inaccessible'])

    def test_budget_savings(self):
        n=DEMO.model_copy(update=dict(resilience_budget_dh=96000))
        r=simulate(Scenario(mode="kruskal",network=n))
        self.assertEqual(r['study']['cost'],[0,44000,24000,24000,24000])
        self.assertIn('20000 DH', r['study']['advice'])
