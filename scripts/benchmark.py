"""Mesures locales reproductibles, données de synthèse et démonstration."""
import csv
import sys
import platform
from pathlib import Path
from random import Random
from itertools import combinations
from statistics import median,quantiles
from time import perf_counter_ns

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'backend'))
from app.main import DEMO
from app.models import Network
from app.studio import Scenario
from app.algorithms.engine import reinforce,rescue,graph,repair,shortest

def dataset(size):
    rng=Random(size+125)
    ids=[str(i) for i in range(size)]
    chain=list(zip(ids,ids[1:]))
    extras=rng.sample([k for k in combinations(ids,2) if k not in chain],size)
    return Network(name=f"Synthèse {size}",sites=[dict(id=k,name=k) for k in ids],
        links=[dict(source=a,target=b,latency_ms=1 if (a,b) in chain else size+1,
                cost_dh=rng.randint(100,2000),capacity_mbps=rng.randint(1,20)) for a,b in chain+extras],
        resilience_budget_dh=5000)

def bench(tag,jobs):
    samples=[[] for fn in jobs]
    for i in range(32):
        for j in (range(len(jobs)) if i%2 else reversed(range(len(jobs)))):
            start=perf_counter_ns()
            v,work=jobs[j][1]()
            t=(perf_counter_ns()-start)/1000
            if i:
                samples[j].append(t)
                raw.writerow([tag,jobs[j][0],i,t,v,work])
    for job,x in zip(jobs,samples):
        a,_,b=quantiles(x,n=4)
        print(tag,job[0],round(median(x),2),round(a,2),round(b,2))

def flow(k):
    best,steps,_,_,_=reinforce(s,k)
    return best[0],steps

def backup(k):
    _,_,_,paid,hits=rescue(DEMO,k)
    return hits,paid

def routing(n,i):
    g=graph(n,'latency_ms')
    origin=n.sites[0].id
    dest=n.sites[-1].id
    d,p,_=shortest(g,origin)
    edge=n.links[i]
    a,b=edge.key
    del g[a][b],g[b][a]
    def full():
        dist,_,work=shortest(g,origin)
        return dist[dest],work
    def dynamic():
        dist,_,work,_,_=repair(g,origin,d,p,edge.key,edge.latency_ms,.4)
        return dist[dest],work
    assert full()[0]==dynamic()[0]
    bench(n.name+' / '+a+'-'+b,[('complet',full),('dynamique',dynamic)])

if __name__=='__main__':
    print(platform.python_version(),platform.system(),platform.machine(),'microsecondes, médiane Q1 Q3')
    with (root/'docs/mesures.csv').open('w',newline='',encoding='utf8') as f:
        raw=csv.writer(f)
        raw.writerow(['scenario','methode','essai','us','resultat','arcs_ou_augmentations_ou_DH'])
        bench('Kruskal ABCDE',[(k,lambda k=k:backup(k)) for k in ('base','cheap','gain','ratio','exact')])
        for n in (DEMO,Network.model_validate_json((root/'data/serie.json').read_bytes())):
            s=Scenario(network=n,source='A',target=n.sites[-1].id,mode='flow')
            bench('Flux '+n.name,[(k,lambda k=k:flow(k)) for k in ('base','single','cold','warm')])
        for size in (10,40,100):
            n=dataset(size)
            for i in (0,size-2,size-1):
                routing(n,i)
