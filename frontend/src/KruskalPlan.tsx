import { useState } from 'react'
import type { Network, Link } from './lib/network'
import { ShieldCheck, GitBranch, ArrowRight } from 'lucide-react'

const money = (v: number) => v.toLocaleString('fr-FR') + ' DH'
const id = (l: Link) => [l.source, l.target].sort().join(':')
const pair = (l: Link) => id(l).replace(':', '–')

// Verify each outage directly on the proposed network, independently of the bit masks.
function survives(plan: Link[], failed: Link) {
  const seen = new Set([failed.source])
  const queue = [failed.source]
  while (queue.length) {
    const u = queue.pop()
    for (const e of plan) {
      if (e === failed) continue
      const v = e.source === u ? e.target : e.target === u ? e.source : undefined
      if (v !== undefined && !seen.has(v)) {
        seen.add(v)
        queue.push(v)
      }
    }
  }
  return seen.has(failed.target)
}

type Props = {
  network: Network
  built: string[]
  backup: string[]
  onView: (treeOnly: boolean) => void
  treeOnly: boolean
}
export function KruskalPlan({ network: n, built, backup, onView, treeOnly }: Props) {
  const [detail, expand] = useState(false)
  const byId = new Map(n.links.map((e) => [id(e), e]))
  const plan = built.map((k) => byId.get(k)!)
  const tree = plan.filter((e) => !backup.includes(id(e)))
  const cost = (links: Link[]) => links.reduce((a, l) => a + l.cost_dh, 0)
  const base = cost(tree),
    total = cost(plan)
  const covered = tree.filter((e) => survives(plan, e))
  const sorted = [...n.links].sort((a, b) => {
    if (a.cost_dh !== b.cost_dh) return a.cost_dh - b.cost_dh
    const [u, v] = id(a).split(':')
    const [x, y] = id(b).split(':')
    if (u !== x) return u < x ? -1 : 1
    return v === y ? 0 : v < y ? -1 : 1
  })
  return (
    <section className="box proof">
      <div className="tools">
        <h2>
          <GitBranch size={19} />
          Plan de construction
        </h2>
        <button onClick={() => expand(!detail)} aria-expanded={detail}>
          {detail ? 'Réduire' : 'Voir les étapes'}
        </button>
      </div>
      <div className="choices">
        <button aria-pressed={treeOnly} onClick={() => onView(true)}>
          1 · Arbre de Kruskal<strong>{money(base)}</strong>
          {tree.length} liaisons · 0 coupure tolérée
        </button>
        <button aria-pressed={!treeOnly} onClick={() => onView(false)}>
          2 · Plan sous budget<strong>{money(total)}</strong>
          {backup.length} secours · {covered.length}/{tree.length} coupures tolérées
        </button>
      </div>
      <div className="duo measures">
        <div>
          <small>Sites reliés sans panne</small>
          <strong>
            {n.sites.length} / {n.sites.length}
          </strong>
        </div>
        <div>
          <small>Coupures simples tolérées</small>
          <strong>
            {treeOnly ? 0 : covered.length} / {tree.length}
          </strong>
        </div>
      </div>
      <p>
        <ShieldCheck size={16} />{' '}
        {treeOnly
          ? 'Sur un arbre, chaque coupure sépare deux groupes de sites.'
          : covered.length === tree.length
            ? 'Chaque liaison de l’arbre peut tomber en panne séparément sans isoler de site.'
            : 'Coupures qui déconnectent le réseau · ' +
              tree
                .filter((e) => !covered.includes(e))
                .map(pair)
                .join(', ')}
      </p>
      {!treeOnly && (
        <p>
          Secours retenus · {backup.map((k) => k.replace(':', '–')).join(', ') || 'aucun'} · +
          {money(total - base)} · Budget restant {money((n.resilience_budget_dh ?? 0) - (total - base))}
        </p>
      )}
      {detail && (
        <div className="steps">
          <p>
            Kruskal parcourt les câbles par coût croissant. Chaque câble retenu relie deux composantes
            distinctes. L’arbre est complet après {tree.length} choix.
          </p>
          {sorted.map((e) => (
            <div key={id(e)}>
              <b>{pair(e)}</b>
              <span>{money(e.cost_dh)}</span>
              <span>
                {tree.includes(e) ? 'Arbre · étape ' + (tree.indexOf(e) + 1) : 'Hors arbre · cycle'}
              </span>
            </div>
          ))}
          <p>
            Les secours ajoutent volontairement des cycles. Pour vérifier la couverture, on retire tour à
            tour chaque câble de l’arbre et on cherche un autre chemin entre ses extrémités dans la
            sélection.
          </p>
          {tree.map((e) => (
            <div key={id(e)}>
              <b>{pair(e)}</b>
              <ArrowRight size={16} />
              <span>{!treeOnly && covered.includes(e) ? 'Chemin de secours' : 'Coupure du réseau'}</span>
            </div>
          ))}
        </div>
      )}
    </section>
  )
}
