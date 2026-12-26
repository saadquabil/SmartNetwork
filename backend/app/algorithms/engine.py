"""Algorithmes maison sur liaisons physiques symétriques."""
from collections import deque
from heapq import heappush, heappop
from math import inf, isclose
from statistics import median
from time import perf_counter_ns


def label(edges):
    return ", ".join("–".join(k) for k in edges) or "aucune"


def row(name, value, unit, info):
    return dict(label=name, value=value, unit=unit, detail=info)


def measure(jobs, count):
    times = [[] for _ in jobs]
    outputs = [f() for f in jobs]
    for i in range(count):
        for j in (range(len(jobs)) if i%2 == 0 else reversed(range(len(jobs)))):
            start = perf_counter_ns()
            outputs[j] = jobs[j]()
            times[j].append(perf_counter_ns()-start)
    return outputs, [median(t)/1000 for t in times]


def kruskal(n):
    parent = {v.id:v.id for v in n.sites}
    def root(x):
        while parent[x]!=x:
            parent[x]=parent[parent[x]]
            x=parent[x]
        return x
    tree, other = [], []
    for e in sorted(n.links,key=lambda e:(e.cost_dh,e.key)):
        a,b=map(root,e.key)
        if a!=b:
            parent[a]=b
            tree.append(e)
        else:
            other.append(e)
    if len(tree)!=len(parent)-1:
        raise ValueError("Réseau déconnecté. Reliez les composantes pour construire un arbre.")
    return tree,other


def rescue(n, strategy, audit=None, checks=None):
    tree,other=kruskal(n)
    base=sum(e.cost_dh for e in tree)
    if strategy=="base":
        return tree,base,[],0,0
    # Un bit par arête de l'arbre. Le XOR des chemins racine-site donne le chemin unique.
    adj={v.id:[] for v in n.sites}
    for i,e in enumerate(tree):
        a,b=e.key
        adj[a].append((b,1<<i))
        adj[b].append((a,1<<i))
    origin=n.sites[0].id
    masks={origin:0}
    stack=[origin]
    while stack:
        u=stack.pop()
        for v,bit in adj[u]:
            if v not in masks:
                masks[v]=masks[u]|bit
                stack.append(v)
    budget=n.resilience_budget_dh
    pool={e.key:(e.cost_dh,masks[e.source]^masks[e.target]) for e in other if e.cost_dh<=budget}
    if strategy=="exact":
        states={0:(0,[])}
        for k,(price,path) in pool.items():
            if checks is not None:
                checks[-1] += len(states)
            for mask,(cost,keys) in list(states.items()):
                total=cost+price
                if total<=budget and total<states.get(mask|path,(inf,))[0]:
                    states[mask|path]=(total,keys+[k])
        if audit is not None:
            audit.extend((price,m.bit_count()) for m,(price,_) in states.items())
        best=max(states,key=lambda m:(m.bit_count(),-states[m][0]))
        paid,chosen=states[best]
        return tree,base,chosen,paid,best.bit_count()
    covered=paid=0
    chosen=[]
    while pool:
        options=[]
        if checks is not None:
            checks[-1] += len(pool)
        for k,(price,path) in pool.items():
            gain=(path & ~covered).bit_count()
            if gain and paid+price<=budget:
                score={"cheap":-price,"gain":gain,"ratio":gain/price}[strategy]
                options.append((-score,price,k))
        if not options:
            break
        _,price,k=min(options)
        covered|=pool.pop(k)[1]
        paid+=price
        chosen.append(k)
        if audit is not None:
            audit.append((paid,covered.bit_count()))
    return tree,base,chosen,paid,covered.bit_count()


def resilience(n,count,study):
    strategies={"base":"Kruskal seul","cheap":"Prix croissant","gain":"Gain marginal","ratio":"Gain / DH"}
    if sum(e.cost_dh<=n.resilience_budget_dh for e in kruskal(n)[1])<=15:
        strategies["exact"]="Optimum sur cet arbre"
    res,times=measure([lambda k=k:rescue(n,k) for k in strategies],count)
    rows=[]
    for name,(tree,base,chosen,paid,hits) in zip(strategies.values(),res):
        rows.append(row(name,100*hits/len(tree),"%",f"{hits}/{len(tree)} pannes de l’arbre couvertes · secours {label(chosen)} · +{paid} DH"))
    best=max(res,key=lambda a:(a[4],-a[3]))
    from .study import construction
    construction(study,n,strategies,res,best)
    return "Kruskal · Pannes simples",rows,[
        f"{len(n.sites)}/{len(n.sites)} sites reliés sans panne. Sur l’arbre seul, chaque coupure déconnecte le réseau. "
        f"Arbre à {base} DH · {label(e.key for e in tree)}",
        f"Budget {n.resilience_budget_dh} DH · coût total recommandé {base+best[3]} DH.",
        "Une liaison est protégée si sa perte laisse tous les sites connectés. Les secours sont supposés opérationnels.",
        "Recherche exacte limitée à 15 secours abordables. Au-delà, seules les heuristiques sont comparées."],best[2],times


def graph(n,field):
    g={v.id:{} for v in n.sites}
    for e in n.links:
        a,b=e.key
        g[a][b]=g[b][a]=getattr(e,field)
    return g


def relax(g,d,p,queue,affected=None,limit=inf,events=None):
    scans=0
    while queue:
        dist,u=heappop(queue)
        if dist!=d[u]:
            continue
        if events is not None:
            events.append((u,p[u],dist))
        for v,w in g[u].items():
            scans+=1
            if dist+w<d[v]:
                d[v]=dist+w
                p[v]=u
                heappush(queue,(d[v],v))
                if affected is not None:
                    affected.add(v)
                    if len(affected)>limit:
                        return scans,True
    return scans,False


def shortest(g,source,events=None):
    d=dict.fromkeys(g,inf)
    d[source]=0
    p={source:None}
    scans,_=relax(g,d,p,[(0,source)],events=events)
    return d,p,scans


def repair(g,source,old,pred,edge,previous,ratio,zone=None,events=None):
    a,b=edge
    weight=g[a].get(b,inf)
    limit=ratio*len(g)
    affected=set() if zone is None else zone
    queue=[]
    scans=0
    d,p=old.copy(),pred.copy()
    def full():
        if events is not None:
            events.clear()
        dist,parent,visited=shortest(g,source,events)
        return dist,parent,visited+scans,len(affected),"recalcul complet"
    if weight>previous:
        child=a if p.get(a)==b else b if p.get(b)==a else None
        if child is not None:
            children={v:[] for v in g}
            for v,u in p.items():
                if u is not None:
                    children[u].append(v)
            stack=[child]
            while stack:
                u=stack.pop()
                affected.add(u)
                stack.extend(children[u])
                d[u]=inf
                p.pop(u,None)
            if len(affected)>limit:
                return full()
            # Initialiser chaque sommet invalidé par son meilleur accès depuis l'extérieur.
            for u in sorted(affected):
                for v,w in g[u].items():
                    scans+=1
                    if v not in affected and d[v]+w<d[u]:
                        d[u]=d[v]+w
                        p[u]=v
                if d[u]<inf:
                    heappush(queue,(d[u],u))
    elif weight<previous:
        for u,v in ((a,b),(b,a)):
            if d[u]+weight<d[v]:
                d[v]=d[u]+weight
                p[v]=u
                affected.add(v)
                heappush(queue,(d[v],v))
    if len(affected)>limit:
        return full()
    work,over=relax(g,d,p,queue,affected,limit,events)
    scans+=work
    if over:
        return full()
    return d,p,scans,len(affected),"réparation locale" if affected else "aucun impact"


def route(s,count,study):
    g=graph(s.network,"latency_ms")
    src,dst=s.source,s.target
    old,p,_=shortest(g,src)
    link=s.network.links[s.index]
    a,b=link.key
    if s.change=="failure":
        del g[a][b],g[b][a]
    else:
        g[a][b]=g[b][a]=s.delay
    (classic,dynamic),times=measure([lambda:shortest(g,src),
        lambda:repair(g,src,old,p,(a,b),link.latency_ms,s.threshold)],count)
    d,parent,work,affected,method=dynamic
    if not all(isclose(d[v],classic[0][v],rel_tol=1e-12,abs_tol=1e-12) for v in g):
        raise ValueError("Divergence des distances. Résultat rejeté.")
    path=[]
    if d[dst]!=inf:
        v=dst
        while v is not None:
            path.append(v)
            v=parent[v]
        path.reverse()
    def ms(x):
        return f"{x:g} ms" if x!=inf else "inaccessible"
    event="panne" if s.change=="failure" else ms(s.delay)
    from .study import routing
    routing(study,s,g,old,p,link,method,classic[2],work,path,ms,classic[0][dst])
    return ("Dijkstra · "+src+" → "+dst,[
        row("Complet",classic[2],"arcs examinés",ms(classic[0][dst])),
        row("Dynamique",work,"arcs examinés",method+" · "+ms(d[dst]))],[
        f"{a}–{b} · {event} · avant {ms(old[dst])} · après {ms(d[dst])}",
        "Trajet après modification · "+(" → ".join(path) or "aucun"),
        f"Zone détectée avant décision ou arrêt · {affected}/{len(g)} sites. Seuil {s.threshold:.0%}.",
        "Toutes les distances concordent. Temps de mise à jour hors calcul initial. Les arcs comptent les examens de voisins, frontière comprise."],
        [tuple(sorted(k)) for k in zip(path,path[1:])],times)


def augment(r,src,dst,events=None):
    """Ford-Fulkerson par BFS (Edmonds-Karp). Modifie les capacités résiduelles."""
    value=steps=0
    while True:
        prev={src:None}
        q=deque([src])
        while q and dst not in prev:
            u=q.popleft()
            for v,cap in r[u].items():
                if cap>0 and v not in prev:
                    prev[v]=u
                    q.append(v)
        if dst not in prev:
            return value,set(prev),steps
        delta=inf
        v=dst
        while v!=src:
            u=prev[v]
            delta=min(delta,r[u][v])
            v=u
        v=dst
        while v!=src:
            u=prev[v]
            r[u][v]-=delta
            r[v][u]+=delta
            v=u
        if events is not None:
            path=[dst]
            while path[-1]!=src:
                path.append(prev[path[-1]])
            events.append((path[::-1],delta))
        value+=delta
        steps+=1


def reinforce(s,mode,limit=512,audit=None):
    n,src,dst=s.network,s.source,s.target
    capacities=graph(n,"capacity_mbps")
    residual={u:a.copy() for u,a in capacities.items()}
    value,cut,steps=augment(residual,src,dst)
    best=(value,0,())
    offers={o.key:o for o in n.offers if o.price_dh<=n.capacity_budget_dh}
    visited={frozenset()}
    boundary=[e.key for e in n.links if (e.source in cut)!=(e.target in cut)]
    if mode=="base":
        return best,steps,0,False,boundary
    # Il faut traverser la coupe courante pour augmenter le débit.
    # Une file en largeur visite les offres seules avant les combinaisons.
    queue=deque([((),0,value,residual,cut)])
    truncated=False
    while queue:
        chosen,cost,flow,r,side=queue.popleft()
        candidates=[k for k,o in offers.items() if k not in chosen and
                    cost+o.price_dh<=n.capacity_budget_dh and (k[0] in side)!=(k[1] in side)]
        for k in sorted(candidates,key=lambda k:(-offers[k].extra_mbps/offers[k].price_dh,k)):
            keys=chosen+(k,)
            token=frozenset(keys)
            if token in visited:
                continue
            if len(visited)>limit:
                truncated=True
                break
            visited.add(token)
            warm=mode!="cold"
            net={u:a.copy() for u,a in (r if warm else capacities).items()}
            for x,y in ((k,) if warm else keys):
                delta=offers[x,y].extra_mbps
                net[x][y]+=delta
                net[y][x]+=delta
            added,next_cut,it=augment(net,src,dst)
            steps+=it
            total=added+(flow if warm else 0)
            price=cost+offers[k].price_dh
            if audit is not None:
                audit.append((price,total))
            if (total,-price)>(best[0],-best[1]):
                best=(total,price,keys)
            if mode!="single":
                queue.append((keys,price,total,net,next_cut))
        if truncated:
            break
    return best,steps,len(visited)-1,truncated,boundary


def capacity(s,count,study):
    names={"base":"Flux initial","single":"Offre seule","cold":"Combinaisons à zéro","warm":"Résiduel réutilisé"}
    results,times=measure([lambda k=k:reinforce(s,k) for k in names],count)
    rows=[]
    for name,((v,c,keys),steps,size,stop,cut) in zip(names.values(),results):
        rows.append(row(name,v,"Mbit/s",f"{label(keys)} · {c} DH · {size} plans testés · {steps} augmentations"))
    if not results[2][3] and not results[3][3] and results[2][0][:2]!=results[3][0][:2]:
        raise ValueError("Divergence entre les deux recherches complètes.")
    win=max(results,key=lambda a:(a[0][0],-a[0][1]))[0]
    from .study import investment
    investment(study,s,results,win)
    return "Ford-Fulkerson · "+s.source+" → "+s.target,rows,[
        f"Coupe minimale initiale · {label(cut)}",
        f"Budget {s.network.capacity_budget_dh} DH · gain +{win[0]-results[0][0][0]} Mbit/s · {win[1]} DH.",
        "Limite de 512 plans atteinte. Optimum non garanti, les ensembles testés peuvent différer." if any(x[3] for x in results)
        else "Recherche complète des améliorations utiles par coupes successives. Une offre par liaison."],win[2],times


def compare(s):
    count=5 if len(s.network.links)<=60 and len(s.network.offers)<=10 else 3
    study={}
    if s.mode=="kruskal":
        output=resilience(s.network,count,study)
    elif s.mode=="dijkstra":
        output=route(s,count,study)
    else:
        output=capacity(s,count,study)
    title,rows,notes,links,times=output
    built = []
    if s.mode == "kruskal":
        built = [":".join(e.key) for e in kruskal(s.network)[0]] + [":".join(k) for k in links]
    for item,t in zip(rows,times):
        item["us"]=t
    notes.append(study["advice"])
    return dict(study=study,built=built,title=title,rows=rows,notes=notes,links=[":".join(k) for k in links],samples=count)
