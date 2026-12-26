import { useEffect, useState } from 'react'
import {
  ArrowRight,
  ChevronLeft,
  ChevronRight,
  Play,
  Pause,
  Lightbulb,
  ChartSpline,
  FlaskConical,
  GitBranch,
} from 'lucide-react'
import type { Network } from './lib/network'
import './lab.css'

export function cable(a: { x: number; y: number }, b: { x: number; y: number }) {
  const vertical = a.x === b.x
  const midX = (a.x + b.x) / 2 + (vertical ? (a.x > 350 ? -55 : 55) : 0)
  const midY = (a.y + b.y) / 2 - (vertical ? 0 : 55)
  return 'M' + a.x + ' ' + a.y + ' Q' + midX + ' ' + midY + ' ' + b.x + ' ' + b.y
}

type Frame = { title: string; detail: string; edges: string[]; focus: string[]; nodes: string[] }
export type Study = {
  mode: string
  latencies?: string[]
  steps: Frame[]
  advice: string
  work: number[]
  workLabel: string
  cost?: number[]
  base?: number
  plans?: number[]
  curve?: number[][]
  exact?: boolean
  cuts?: number[]
  before?: string[]
  after?: string[]
  zone?: string[]
  changed?: string[]
  decision?: string
}
type Row = { label: string; value: number; unit: string; us: number }
type Output = { study: Study; rows: Row[]; samples: number }
const fmt = (v: number) => v.toLocaleString('fr-FR', { maximumFractionDigits: 2 })
const sizes = [10, 50, 100]
export function layout(n: Network) {
  const size = n.sites.length,
    dense = size > 8
  const cols = size <= 15 ? 5 : 10
  const height = dense ? Math.ceil(size / cols) * 63 + 14 : 350
  const pos = n.sites.map((s, i) => {
    const row = Math.floor(i / cols)
    const x = dense
      ? 350 + ((row % 2 ? 1 : -1) * ((cols - 1) / 2 - (i % cols)) * 650) / cols
      : 350 + 231 * Math.sin((i * 2 * Math.PI) / size)
    const y = dense ? 38 + row * 63 : 179 - 123 * Math.cos((i * 2 * Math.PI) / size)
    return { id: s.id, x, y }
  })
  return { pos, dense, height }
}
export function Trace({ n, study: s }: { n: Network; study: Study }) {
  const [step, setStep] = useState(s.mode === 'dijkstra' ? 1 : (s.cuts?.[0] ?? 0))
  const [playing, play] = useState(false)
  const last = s.steps.length - 1
  const frame = s.steps[step] ?? s.steps[0]
  const k = s.mode === 'kruskal',
    d = s.mode === 'dijkstra'
  const { pos, dense, height } = layout(n)
  const points = new Map(pos.map((p) => [p.id, p]))
  const select = (i: number) => {
    setStep(i)
    play(false)
  }
  useEffect(() => {
    if (!playing) return
    if (step >= last) {
      play(false)
      return
    }
    const timer = setTimeout(() => setStep(step + 1), last > 30 ? 350 : 1100)
    return () => clearTimeout(timer)
  }, [playing, step, last])
  useEffect(() => {
    play(false)
    setStep(s.mode === 'dijkstra' ? 1 : (s.cuts?.[0] ?? 0))
  }, [s])
  const selected = new Set(frame.edges),
    focus = new Set(frame.focus)
  const lines = n.links
    .map((e) => {
      const key = [e.source, e.target].sort().join(':')
      return {
        key,
        a: points.get(e.source)!,
        b: points.get(e.target)!,
        rank: focus.has(key) ? 2 : selected.has(key) ? 1 : 0,
      }
    })
    .sort((a, b) => a.rank - b.rank)
  const isCut = s.cuts?.includes(step)
  const legend = d
    ? ['Trajet ou calcul', 'Incident', 'Sites traités']
    : k
      ? ['Retenu', 'Câble étudié', '']
      : isCut
        ? ['Achats', 'Coupe', 'Côté source']
        : ['Chemin ou achats', 'Renforcement', '']
  return (
    <section className="box trace">
      <div className="tools">
        <h2>
          <GitBranch size={18} />
          Exécution pas à pas
        </h2>
        <small>
          {step + 1} / {last + 1}
        </small>
      </div>
      <div className="jump tools">
        {d &&
          ['Avant', 'Zone détectée', 'Après'].map((label, i) => (
            <button
              key={label}
              aria-pressed={step === [0, 1, last][i]}
              onClick={() => select([0, 1, last][i])}
            >
              {label}
            </button>
          ))}
        {k && (
          <>
            <button onClick={() => select(0)}>Premier câble</button>
            <button onClick={() => select(n.links.length - 1)}>Arbre obtenu</button>
            <button onClick={() => select(last)}>Avec secours</button>
          </>
        )}
        {s.cuts && (
          <>
            <button onClick={() => select(s.cuts![0])}>Coupe initiale</button>
            <button onClick={() => select(last)}>Coupe finale</button>
          </>
        )}
      </div>
      <div className="frame">
        <b>{frame.title}</b>
        <p>{frame.detail}</p>
      </div>
      <div className="scene">
        <svg
          role="img"
          aria-label={frame.title}
          viewBox={'0 0 700 ' + height}
          style={{ minWidth: dense ? 570 : 310 }}
        >
          {lines.map(({ key, a, b, rank }) => {
            const bow =
              dense &&
              ((a.x === b.x && Math.abs(a.y - b.y) > 70) || (a.y === b.y && Math.abs(a.x - b.x) > 140))
            const path = bow ? cable(a, b) : 'M' + a.x + ' ' + a.y + ' L' + b.x + ' ' + b.y
            return (
              <path
                key={key}
                d={path}
                fill="none"
                stroke={['#c7d7eb', '#195dce', '#d04429'][rank]}
                strokeWidth={[2, 5, 5][rank]}
                strokeDasharray={rank === 2 ? '8 5' : undefined}
              >
                <title>{key.replace(':', '–')}</title>
              </path>
            )
          })}
          {pos.map((p, i) => (
            <g key={p.id} transform={'translate(' + p.x + ',' + p.y + ')'}>
              <circle
                r={dense ? 16 : 21}
                fill={frame.nodes.includes(p.id) ? '#ffd587' : 'white'}
                stroke={frame.nodes.includes(p.id) ? '#b9680b' : '#376196'}
                strokeWidth={2.5}
              />
              <text
                y={5}
                textAnchor="middle"
                fill="#122f56"
                fontWeight="700"
                fontSize={p.id.length > 3 ? 10 : 14}
              >
                {p.id.slice(0, 4)}
              </text>
              {!dense && (
                <text
                  y="40"
                  textAnchor="middle"
                  fontSize="14"
                  fill="#16375d"
                  stroke="#f5f9ff"
                  paintOrder="stroke"
                  strokeWidth="4"
                >
                  {n.sites[i].name.slice(0, 17)}
                </text>
              )}
              <title>
                {p.id} · {n.sites[i].name}
              </title>
            </g>
          ))}
        </svg>
      </div>
      <div className="keys">{legend.map((t, i) => t && <span key={i}>{t}</span>)}</div>
      <div className="controls">
        <button aria-label="Étape précédente" disabled={!step} onClick={() => select(step - 1)}>
          <ChevronLeft size={16} />
        </button>
        <button
          aria-label={playing ? 'Pause' : 'Lecture'}
          onClick={() => {
            if (step === last) setStep(0)
            play(!playing)
          }}
        >
          {playing ? <Pause size={16} /> : <Play size={16} />}
        </button>
        <input
          type="range"
          aria-label="Étape du calcul"
          min="0"
          max={last}
          value={step}
          onChange={(e) => select(+e.target.value)}
        />
        <button aria-label="Étape suivante" disabled={step === last} onClick={() => select(step + 1)}>
          <ChevronRight size={16} />
        </button>
      </div>
      {d && (
        <div className="routeSummary">
          <p>
            <b>Avant</b> {s.before?.join(' → ') || 'Inaccessible'}
          </p>
          <p>
            <b>Après</b> {s.after?.join(' → ') || 'Inaccessible'}
          </p>
          <p>
            Zone détectée avant décision · {s.zone?.length}/{n.sites.length} sites. Distances modifiées ·{' '}
            {s.changed?.join(', ') || 'aucune'}.
          </p>
        </div>
      )}
      {isCut && (
        <p>
          <b>Goulot collectif</b> ·{' '}
          {frame.focus.map((e) => e.replace(':', '–')).join(', ') || 'aucun câble entre les composantes'}.
          Pour augmenter le débit, il faut renforcer au moins une liaison de cette coupe.
        </p>
      )}
      {!k && !d && (
        <small>
          Rejeu du plan retenu dans le réseau résiduel. Un chemin peut emprunter un arc de retour.
        </small>
      )}
    </section>
  )
}

export function Advice({ study }: { study: Study }) {
  return (
    <div className="advice">
      <Lightbulb size={20} />
      <div>
        <b>Recommandation</b>
        <p>{study.advice}</p>
      </div>
    </div>
  )
}

function Curve({ points, unit, exact }: { points: number[][]; unit: string; exact: boolean }) {
  const [index, set] = useState(points.length - 1)
  useEffect(() => set(points.length - 1), [points])
  const max = points.at(-1)![0],
    top = unit === '%' ? 100 : Math.max(1, points.at(-1)![1])
  const x = (v: number) => 65 + (385 * v) / (max || 1),
    y = (v: number) => 165 - (135 * v) / top
  const pt = points[index] ?? points[0]
  return (
    <div className="curve">
      <h2>
        <ChartSpline size={19} />
        Effet du budget
      </h2>
      <p>
        {exact
          ? 'Meilleur résultat à chaque seuil de dépense.'
          : 'Meilleurs plans observés. La recherche limitée ne garantit pas l’optimum.'}
      </p>
      <svg
        viewBox="0 0 490 198"
        role="img"
        aria-label={'Budget supplémentaire en DH et résultat en ' + unit}
      >
        {[0, 0.5, 1].map((f) => (
          <g key={f}>
            <path d={'M65 ' + y(f * top) + ' H450'} stroke="#d4dfec" />
            <text textAnchor="end" x="58" y={y(f * top) + 4}>
              {fmt(f * top)}
            </text>
          </g>
        ))}
        <path
          d={points
            .map(([cost, v], i) => (i ? 'H' + x(cost) + ' V' + y(v) : 'M' + x(cost) + ' ' + y(v)))
            .join(' ')}
          fill="none"
          stroke="#067d72"
          strokeWidth="3"
        />
        {points.map(([cost, v], i) => (
          <circle
            key={i}
            cx={x(cost)}
            cy={y(v)}
            r={i === index ? 7 : 4}
            onClick={() => set(i)}
            fill={i === index ? '#185ed3' : '#067d72'}
          >
            <title>
              {fmt(cost)} DH · {fmt(v)} {unit}
            </title>
          </circle>
        ))}
        <text x="64" y="188">
          0 DH
        </text>
        {max > 0 && (
          <text x="452" textAnchor="end" y="188">
            {fmt(max)} DH
          </text>
        )}
        <text x="65" y="17">
          {unit}
        </text>
      </svg>
      {points.length > 1 && (
        <input
          type="range"
          aria-label="Seuil de dépense"
          min="0"
          max={points.length - 1}
          value={index}
          onChange={(e) => set(+e.target.value)}
        />
      )}
      <div className="tools">
        <b>{fmt(pt[0])} DH</b>
        <ArrowRight size={15} />
        <strong>
          {fmt(pt[1])} {unit}
        </strong>
      </div>
    </div>
  )
}

export function Metrics({ result: r }: { result: Output }) {
  const s = r.study
  const max = Math.max(1, ...(s.cost ?? []))
  return (
    <div className="metrics">
      <h2>Comparatif des méthodes</h2>
      <div className="tableScroll">
        <table>
          <thead>
            <tr>
              <th>Méthode</th>
              <th>{s.mode === 'dijkstra' ? 'Latence' : r.rows[0].unit}</th>
              {s.cost && <th>Ajout DH</th>}
              {s.base !== undefined && <th>Total DH</th>}
              <th>{s.workLabel}</th>
              {s.plans && <th>Plans</th>}
              <th>µs</th>
            </tr>
          </thead>
          <tbody>
            {r.rows.map((a, i) => (
              <tr key={a.label}>
                <td>{a.label}</td>
                <td>{s.mode === 'dijkstra' ? s.latencies?.[i] : fmt(a.value)}</td>
                {s.cost && (
                  <td>
                    {fmt(s.cost[i])}
                    <div className="costBar" style={{ width: (100 * s.cost[i]) / max + '%' }} />
                  </td>
                )}
                {s.base !== undefined && <td>{fmt(s.base + s.cost![i])}</td>}
                <td>{s.work[i]}</td>
                {s.plans && <td>{s.plans[i]}</td>}
                <td>{fmt(a.us)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <small>
        Médiane de {r.samples} essais, hors affichage et rejeu.{' '}
        {s.mode === 'dijkstra'
          ? 'Mise à jour seule. Toutes les distances sont vérifiées.'
          : s.mode === 'flow'
            ? 'Augmentations comptées sur toute la recherche.'
            : 'Un test évalue un achat possible pour un plan courant, hors construction de l’arbre.'}
      </small>
      {s.curve && <Curve points={s.curve} unit={r.rows[0].unit} exact={!!s.exact} />}
    </div>
  )
}

type Request = (path: string, body?: unknown) => Promise<any>
export function Bench({ request, open }: { request: Request; open: (size: number) => void }) {
  const [incident, choose] = useState(1)
  const [results, set] = useState<Output[][]>([])
  const [status, say] = useState('')
  async function benchmark() {
    say('Calcul en cours…')
    try {
      const all = []
      for (const size of sizes) {
        const network = await request('examples/' + size)
        const runs = []
        for (const mode of ['kruskal', 'dijkstra', 'flow']) {
          runs.push(
            await request('simulate', {
              network,
              mode,
              source: '0',
              target: String(size - 1),
              index: size - 2,
              threshold: 0.4,
              change: 'failure',
            }),
          )
        }
        for (const index of [0, size - 1]) {
          runs.push(
            await request('simulate', {
              network,
              mode: 'dijkstra',
              source: '0',
              target: String(size - 1),
              index,
              threshold: 0.4,
              change: 'failure',
            }),
          )
        }
        all.push(runs)
      }
      set(all)
      say('')
    } catch (e) {
      say(String(e))
    }
  }
  return (
    <section className="box bench">
      <div className="tools">
        <h2>
          <FlaskConical size={18} />
          Réseaux de démonstration
        </h2>
        <button disabled={status === 'Calcul en cours…'} onClick={benchmark}>
          Comparer les tailles
        </button>
      </div>
      <p>
        Corridors synthétiques avec deux goulots et cinq secours possibles. Chargez un réseau ou comparez
        les trois sans remplacer votre projet.
      </p>
      <div className="tools">
        {sizes.map((v) => (
          <button key={v} onClick={() => open(v)}>
            {v} sites <ArrowRight size={15} />
          </button>
        ))}
      </div>
      {status && <p role="status">{status}</p>}
      {results.length > 0 && (
        <>
          <div className="tools cases">
            <b>Incident Dijkstra</b>
            {['Dernier câble', 'Premier câble', 'Hors trajet'].map((name, i) => (
              <button
                key={name}
                aria-pressed={incident === [1, 3, 4][i]}
                onClick={() => choose([1, 3, 4][i])}
              >
                {name}
              </button>
            ))}
          </div>
          <div className="tableScroll">
            <table className="benchTable">
              <thead>
                <tr>
                  <th>Sites</th>
                  <th>
                    Couverture
                    <br />
                    gain marginal → exact
                  </th>
                  <th>
                    Arcs examinés
                    <br />
                    complet → dynamique
                  </th>
                  <th>
                    Routage médian
                    <br />
                    complet → dynamique
                  </th>
                  <th>
                    Débit Mbit/s
                    <br />
                    seul → combiné
                  </th>
                  <th>
                    Augmentations
                    <br />à zéro → réutilisation
                  </th>
                </tr>
              </thead>
              <tbody>
                {results.map((runs, i) => {
                  const [k, , f] = runs,
                    d = runs[incident]
                  return (
                    <tr key={i}>
                      <td>{sizes[i]}</td>
                      <td>
                        {fmt(k.rows[2].value)} → {fmt(k.rows.at(-1)!.value)} %
                      </td>
                      <td>
                        {d.rows[0].value} → {d.rows[1].value}
                      </td>
                      <td>
                        {fmt(d.rows[0].us)} → {fmt(d.rows[1].us)} µs
                      </td>
                      <td>
                        {f.rows[1].value} → {f.rows[3].value}
                      </td>
                      <td>
                        {f.study.work[2]} → {f.study.work[3]}
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
          <p>
            Réseaux candidats complets, du premier au dernier site. Secours 24 000 DH, capacité 12 000 DH.
            Dijkstra · {results[0][incident].study.decision}, seuil 40 %. Médianes sur{' '}
            {results.map((r) => r[1].samples).join(', ')} essais respectivement. Ces cas construits
            illustrent les mécanismes, sans prédire les performances d’un réseau réel.
          </p>
        </>
      )}
    </section>
  )
}
