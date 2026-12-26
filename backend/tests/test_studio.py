"""Tests sans serveur, sans base externe et sans bibliothèque de graphes requise."""
import asyncio
import json
import os
import sys
import tempfile
import unittest
from itertools import combinations
from pathlib import Path
from random import Random
from unittest.mock import patch
from types import SimpleNamespace

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'backend'))
from app.main import app
from app.models import Network
from app.algorithms.engine import graph,shortest,repair,rescue,reinforce,augment,kruskal
from app import studio


async def request(method,path,body=None,query=b''):
    raw=json.dumps(body).encode()
    messages=[]
    async def receive():
        return dict(type='http.request',body=raw,more_body=False)
    async def send(msg):
        messages.append(msg)
    await app(dict(type='http',method=method,path=path,scheme='http',
        query_string=query,headers=[(b'content-type',b'application/json')],http_version='1.1'),receive,send)
    b=b''.join(m.get('body',b'') for m in messages)
    return messages[0]['status'],b


def samples():
    rng=Random(125)
    for i in range(60):
        ids=list("ABCDEF"[:rng.randint(3,6)])
        edges=list(zip(ids,ids[1:]))
        edges+= [k for k in combinations(ids,2) if k not in edges and rng.random()<.42]
        yield Network(name=str(i),sites=[dict(id=u,name=u) for u in ids],
            links=[dict(source=a,target=b,latency_ms=rng.randint(1,10),capacity_mbps=rng.randint(1,12),
                        cost_dh=rng.randint(1,11)) for a,b in edges],
            offers=[dict(source=a,target=b,price_dh=rng.randint(1,5),extra_mbps=rng.randint(1,9))
                    for a,b in edges[:6]],capacity_budget_dh=6,resilience_budget_dh=10)


def subsets(items):
    for i in range(len(items)+1):
        yield from combinations(items,i)


def brute_flow(n):
    # Énumération exhaustive des achats et de toutes les coupes source-puits.
    sides=[set(m)|{'A'} for m in subsets([v.id for v in n.sites[1:-1]])]
    values=[]
    for plan in subsets(n.offers):
        price=sum(e.price_dh for e in plan)
        if price>n.capacity_budget_dh:
            continue
        cap={e.key:e.capacity_mbps for e in n.links}
        for e in plan:
            cap[e.key]+=e.extra_mbps
        value=min(sum(c for (a,b),c in cap.items() if (a in side)!=(b in side)) for side in sides)
        values.append((value,-price))
    return max(values)


def connected(n,edges):
    seen={'A'}
    for _ in n.sites:
        for e in edges:
            if seen.intersection(e.key):
                seen.update(e.key)
    return len(seen)==len(n.sites)


class Tests(unittest.TestCase):
    def test_api(self):
        def hit(method,path,body=None,status=200):
            code,raw=asyncio.run(request(method,'/api/v1/'+path,body))
            self.assertEqual(code,status,raw[:150])
            return json.loads(raw)
        with tempfile.TemporaryDirectory() as tmp,patch.object(studio,'DSN',None),patch.dict(os.environ,SMARTNETWORK_DB=tmp+'/test.sqlite'):
            self.assertEqual(hit('GET','health')['status'],'ok')
            d=hit('GET','demo')
            d['name']='Test, "Réseau"'
            self.assertEqual(hit('POST','import',{'text':hit('POST','export',d)}),d)
            hit('POST','import',{'text':'non'},422)
            pid=hit('POST','projects',d)['id']
            path='projects/'+pid
            self.assertEqual(hit('GET',path),d)
            d['name']='Nouvelle version'
            hit('PUT',path,d)
            self.assertEqual(hit('GET','projects')['items'][0]['name'],d['name'])
            hit('DELETE',path)
            hit('GET',path,status=404)
            for mode in ['kruskal','dijkstra','flow']:
                out=hit('POST','simulate',dict(network=d,mode=mode,source='A',target='E',index=3))
                self.assertGreaterEqual(len(out['rows']),2)
            hit('POST','simulate',dict(network=d,mode='flow',source='A',target='A'),422)
            code,pdf=asyncio.run(request('POST','/api/v1/report',out,b'name=Test'))
            self.assertEqual(code,200)
            self.assertTrue(pdf.startswith(b'%PDF-'))
            for url in ['/']+['/assets/'+f.name for f in (ROOT/'frontend/dist/assets').glob('*')]:

                self.assertEqual(asyncio.run(request('GET',url))[0],200)

    def test_rescue(self):
        for n in samples():
            tree,other=kruskal(n)
            self.assertEqual(sum(e.cost_dh for e in tree),min(sum(e.cost_dh for e in t)
                for t in combinations(n.links,len(tree)) if connected(n,t)))
            def quality(plan):
                return (sum(connected(n,[e for e in tree if e!=lost]+list(plan)) for lost in tree),
                        -sum(e.cost_dh for e in plan))
            optimum=max(quality(t) for t in subsets(other) if sum(e.cost_dh for e in t)<=n.resilience_budget_dh)
            for mode in ['exact','cheap','gain','ratio']:
                _,_,keys,paid,hits=rescue(n,mode)
                self.assertLessEqual(paid,n.resilience_budget_dh)
                self.assertEqual(quality([e for e in other if e.key in keys]),(hits,-paid))
                if mode=='exact':
                    self.assertEqual(optimum,(hits,-paid))

    def test_routes(self):
        checks=0
        for n in samples():
            base=graph(n,'latency_ms')
            d,p,_=shortest(base,'A')
            for e in n.links:
                a,b=e.key
                for delay in (None,.5,18):
                    g={u:v.copy() for u,v in base.items()}
                    if delay:
                        g[a][b]=g[b][a]=delay
                    else:
                        del g[a][b],g[b][a]
                    expected=shortest(g,'A')[0]
                    for ratio in (0,.4,1):
                        actual=repair(g,'A',d,p,e.key,e.latency_ms,ratio)
                        self.assertEqual(expected,actual[0])
                        checks+=1
        print('Comparaisons de distances',checks)

    def test_flow(self):
        for n in samples():
            s=SimpleNamespace(network=n,source='A',target=n.sites[-1].id)
            expected=brute_flow(n)
            for mode in ['cold','warm']:
                (flow,price,_),_,_,stop,_=reinforce(s,mode)
                self.assertFalse(stop)
                self.assertEqual((flow,-price),expected)

    def test_combination(self):
        n=Network.model_validate_json((ROOT/'data/serie.json').read_bytes())
        s=SimpleNamespace(network=n,source='A',target='C')
        self.assertEqual([reinforce(s,k)[0][0] for k in ('base','single','cold','warm')],[5,5,9,9])

    def test_networkx(self):
        try:
            import networkx as nx
        except ImportError:
            self.skipTest('NetworkX absent')
        for n in samples():
            g=nx.Graph()
            for e in n.links:
                g.add_edge(*e.key,cost=e.cost_dh,weight=e.latency_ms,capacity=e.capacity_mbps)
            self.assertEqual(nx.minimum_spanning_tree(g,weight='cost').size(weight='cost'),rescue(n,'base')[1])
            self.assertEqual(nx.single_source_dijkstra_path_length(g,'A'),shortest(graph(n,'latency_ms'),'A')[0])
            dst=n.sites[-1].id
            self.assertEqual(nx.maximum_flow_value(g,'A',dst),augment(graph(n,'capacity_mbps'),'A',dst)[0])


if __name__=='__main__':
    unittest.main(verbosity=2)
