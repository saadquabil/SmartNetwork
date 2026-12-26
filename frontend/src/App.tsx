import React from 'react'
import { Inspector } from './Phase1'
import { downloadNetwork, requestNetwork, validationMessage } from './lib/network'
import type { Network, Link } from './lib/network'
import './studio.css'
import { Trace, Metrics, Advice, Bench, layout, cable } from './Lab'
import type { Study } from './Lab'
import { KruskalPlan } from './KruskalPlan'
import {
  Network as NetworkIcon,
  LayoutDashboard,
  ChartNoAxesCombined,
  FileText,
  Workflow,
  Layers3,
  Database,
  ArrowUpRight,
  ArrowRight,
  Download,
  Save,
  Upload,
  Route,
  Gauge,
  Cable,
  Wallet,
  RadioTower,
  ShieldCheck,
  Map as GeoMap,
  Waypoints,
  SlidersHorizontal,
  FolderOpen,
  Plus,
  PencilLine,
  CirclePlay,
  History,
  SquareArrowOutUpRight,
} from 'lucide-react'

const pages = [
  { id: 3, label: 'Tableau de bord', icon: LayoutDashboard },
  { id: 0, label: 'Conception', icon: Workflow },
  { id: 2, label: 'Simulations', icon: CirclePlay },
  { id: 4, label: 'Analyse comparative', icon: ChartNoAxesCombined },
  { id: 5, label: 'Rapports', icon: FileText },
]
const methods = [
  { id: 'kruskal', label: 'Kruskal', goal: 'Résilience', icon: ShieldCheck },
  { id: 'dijkstra', label: 'Dijkstra', goal: 'Routage', icon: Route },
  { id: 'flow', label: 'Ford-Fulkerson', goal: 'Capacité', icon: Gauge },
]

type Project = { id: string; name: string }
type Row = { label: string; value: number; unit: string; detail: string; us: number }
type Result = {
  study: Study
  built: string[]
  title: string
  rows: Row[]
  notes: string[]
  links: string[]
  samples: number
}
declare const L: any, Plotly: any
const { useState, useEffect, useRef } = React
const api = '/api/v1/'
const blank: Network = {
  name: 'Nouveau réseau',
  sites: [],
  links: [],
  offers: [],
  capacity_budget_dh: 0,
  resilience_budget_dh: 0,
}
const key = (e: Pick<Link, 'source' | 'target'>) => [e.source, e.target].sort().join(':')
const num = (v: number) => v.toLocaleString('fr-FR', { maximumFractionDigits: 3 })
async function call(path: string, body?: unknown, method = body ? 'POST' : 'GET') {
  const r = await fetch(api + path, {
    method,
    headers: { 'Content-Type': 'application/json' },
    body: body ? JSON.stringify(body) : undefined,
  })
  if (!r.ok) {
    const d = (await r.json().catch(() => ({}))).detail
    throw Error(
      typeof d === 'string'
        ? d
        : d?.[0]
          ? validationMessage(d[0])
          : 'Service indisponible. Vérifiez la connexion à la base.',
    )
  }
  return r.json()
}
function Chart({
  result: r,
  name,
  compact = false,
}: {
  result: Result
  name: string
  compact?: boolean
}) {
  async function download() {
    const res = await fetch(api + 'report?name=' + encodeURIComponent(name), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(r),
    })
    if (!res.ok) throw Error('Rapport indisponible')
    const a = document.createElement('a')
    a.href = URL.createObjectURL(await res.blob())
    a.download = 'SmartNetwork.pdf'
    a.click()
    setTimeout(() => URL.revokeObjectURL(a.href), 2000)
  }
  const [metricIndex, setMetric] = useState(0)
  useEffect(() => setMetric(0), [r])
  const timing = metricIndex === 1
  const first = r.rows[0]
  const routing = first.unit === 'arcs examinés'
  const current = routing ? r.rows[1].value : Math.max(...r.rows.map((x) => x.value))
  const delta = current - first.value
  const metric =
    first.unit === '%'
      ? 'Couverture des pannes simples'
      : routing
        ? 'Travail de mise à jour'
        : 'Débit maximal observé'
  const ref = useRef<HTMLDivElement>(null)
  useEffect(() => {
    if (compact || typeof Plotly === 'undefined') return
    const el = ref.current
    if (!el) return
    const unit = metricIndex === 2 ? 'Investissement (DH)' : timing ? 'µs' : first.unit
    const values =
      metricIndex === 2 && r.study.cost ? r.study.cost : r.rows.map((x) => (timing ? x.us : x.value))
    const narrow = el.clientWidth < 500
    Plotly.newPlot(
      el,
      [
        {
          y: r.rows.map((x) => x.label),
          x: values,
          type: 'bar',
          orientation: 'h',
          text: values.map((v) => num(v)),
          textposition: 'outside',
          cliponaxis: false,
          hovertemplate: '%{y} · %{text} ' + unit + '<extra></extra>',
          marker: { color: r.rows.map((_, i) => (i ? '#008576' : '#54718c')) },
        },
      ],
      {
        height: 110 + 43 * r.rows.length,
        bargap: 0.42,
        font: { family: 'Inter, sans-serif', color: '#24465d', size: narrow ? 10 : 12 },
        yaxis: { autorange: 'reversed', automargin: true, fixedrange: true },
        xaxis: {
          title: { text: unit },
          rangemode: 'tozero',
          fixedrange: true,
          gridcolor: '#e6eef3',
          nticks: 5,
        },
        margin: { t: 12, b: 54, l: 10, r: 65 },
      },
      { responsive: true, displayModeBar: false },
    )
    return () => {
      Plotly.purge(el)
    }
  }, [r, timing, compact, metricIndex])
  return (
    <section className="box report">
      <div className="tools">
        <h2>{r.title}</h2>
        <button
          className="primary"
          onClick={() =>
            download().catch(() => alert('Export impossible, utilisez Imprimer dans Rapports.'))
          }
        >
          <Download size={16} />
          Rapport PDF
        </button>
      </div>
      <div className="impact">
        <b>{metric}</b>
        <strong>
          {num(first.value)} → {num(current)} {first.unit}
        </strong>
        {delta === 0
          ? 'Aucun écart mesuré'
          : (delta > 0 ? '+' : '') + num(delta) + ' ' + (first.unit === '%' ? 'points' : first.unit)}
        {routing && <p>{r.rows[1].detail}</p>}
        {compact && routing && <p>{r.notes[2]}</p>}
        {compact && first.unit === 'Mbit/s' && <p>{r.notes[2]}</p>}
      </div>
      {first.unit === '%' && (
        <p>
          {r.built.length - r.links.length + 1} sites reliés. Le pourcentage indique la part des coupures
          de l’arbre tolérées une à la fois. Sur l’arbre seul, chaque coupure sépare le réseau.
        </p>
      )}
      <Advice study={r.study} />
      {!compact && (
        <>
          {typeof Plotly !== 'undefined' && (
            <div className="tools">
              {['Résultat', 'Temps médian', ...(r.study.cost ? ['Investissement'] : [])].map((t, i) => (
                <button key={t} aria-pressed={metricIndex === i} onClick={() => setMetric(i)}>
                  {t}
                </button>
              ))}
            </div>
          )}
          {timing && (
            <p>
              Durées sur {r.samples} essais serveur. Les petits écarts peuvent varier entre deux
              simulations.
            </p>
          )}
          <div ref={ref} />
          <Metrics result={r} />
          {r.rows.map((x) => (
            <div className="result" key={x.label}>
              <div className="flex justify-between">
                <b>{x.label}</b>
                <strong>
                  {num(x.value)} {x.unit}
                </strong>
              </div>
              {typeof Plotly === 'undefined' && (
                <meter min={0} max={Math.max(1, ...r.rows.map((t) => t.value))} value={x.value} />
              )}
              <p>{x.detail}</p>
              <small>
                Médiane sur {r.samples} essais · {num(x.us)} µs
              </small>
            </div>
          ))}
          {r.notes.slice(first.unit === '%' ? 1 : 0, -1).map((t) => (
            <p key={t}>{t}</p>
          ))}
        </>
      )}{' '}
      {!compact && <button onClick={() => window.print()}>Imprimer</button>}
    </section>
  )
}
function MapEditor({
  n,
  add,
  move,
  choose,
  select,
  marked,
  legend,
  title,
}: {
  legend: string
  title: string
  n: Network
  move: (i: number, a: number, b: number) => void
  add: (a: number, b: number) => void
  choose: (i: number) => void
  select: (i: number) => void
  marked: string[]
}) {
  const el = useRef<HTMLDivElement>(null)
  const coords = n.sites.filter((s) => s.latitude != null)
  const actions = useRef({ move, choose, select, add })
  useEffect(() => {
    actions.current = { move, choose, select, add }
  })
  const geometry = JSON.stringify([n.sites, n.links.map(key), marked])
  const [geo, setGeo] = useState(false)
  const [grid, setGrid] = useState(false)
  const [world, wide] = useState(false)
  const xs = coords.map((s) => s.longitude!),
    ys = coords.map((s) => s.latitude!)
  const fit = !world && coords.length > 0
  const cx = fit ? (Math.min(...xs) + Math.max(...xs)) / 2 : 0,
    cy = fit ? (Math.min(...ys) + Math.max(...ys)) / 2 : 0
  const scale = fit
    ? Math.min(
        600 / Math.max(0.01, Math.max(...xs) - Math.min(...xs)),
        280 / Math.max(0.01, Math.max(...ys) - Math.min(...ys)),
      )
    : 2
  const points = new Map(
    coords.map((s) => [
      s.id,
      { x: 360 + (s.longitude! - cx) * scale, y: 180 - (s.latitude! - cy) * scale },
    ]),
  )
  useEffect(() => {
    if (!geo || grid || !el.current || typeof L === 'undefined') return
    // A switch to the offline grid can unmount Leaflet in the middle of a zoom.
    const m = L.map(el.current, { zoomAnimation: false })
    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: 19,
      attribution: '© OpenStreetMap contributors',
    }).addTo(m)
    const points = new Map(coords.map((s) => [s.id, [s.latitude, s.longitude]]))
    if (points.size) m.fitBounds([...points.values()], { padding: [40, 40], maxZoom: 12 })
    else m.setView([31, -7], 5)
    n.links.forEach((e, i) => {
      if (points.has(e.source) && points.has(e.target))
        L.polyline([points.get(e.source), points.get(e.target)], {
          color: marked.includes(key(e)) ? '#e87926' : '#007968',
          bubblingMouseEvents: false,
        })
          .addTo(m)
          .on('click', () => actions.current.select(i))
    })
    n.sites.forEach((s, i) => {
      if (!points.has(s.id)) return
      const title = document.createElement('span')
      title.textContent = s.name
      L.marker(points.get(s.id), { draggable: true, bubblingMouseEvents: false })
        .on('dragend', (ev: any) => {
          const pt = ev.target.getLatLng().wrap()
          actions.current.move(i, +pt.lat.toFixed(6), +pt.lng.toFixed(6))
        })
        .bindTooltip(title, { permanent: n.sites.length <= 12 })
        .addTo(m)
        .on('click', () => actions.current.choose(i))
    })
    m.on('click', (e: any) => actions.current.add(e.latlng.lat, e.latlng.wrap().lng))
    return () => {
      m.remove()
    }
  }, [geo, grid, geometry])
  const { pos, dense, height } = layout(n)
  const point = (id: string) => pos.find((p) => p.id === id)!
  return (
    <section className="box netCanvas">
      <div className="tools">
        <h2>
          <Waypoints size={19} />
          {title}
        </h2>
        <button onClick={() => setGeo(!geo)}>
          {geo ? (
            <>
              <Workflow size={16} />
              Schéma
            </>
          ) : (
            <>
              <GeoMap size={16} />
              Carte
            </>
          )}
        </button>
        {geo && typeof L !== 'undefined' && (
          <button onClick={() => setGrid(!grid)}>{grid ? 'Fond de carte' : 'Grille hors ligne'}</button>
        )}
      </div>
      {geo ? (
        grid || typeof L === 'undefined' ? (
          <>
            <button onClick={() => wide(!world)}>{world ? 'Cadrer les sites' : 'Monde'}</button>
            <svg
              viewBox="0 0 720 360"
              onClick={(e) => {
                const b = e.currentTarget.getBoundingClientRect()
                const lat = cy + (180 - (360 * (e.clientY - b.top)) / b.height) / scale,
                  lon = cx + ((720 * (e.clientX - b.left)) / b.width - 360) / scale
                if (Math.abs(lat) <= 90 && Math.abs(lon) <= 180) add(lat, lon)
              }}
            >
              {n.links.map((e, i) => {
                const a = points.get(e.source),
                  b = points.get(e.target)
                return a && b ? (
                  <line
                    key={key(e)}
                    x1={a.x}
                    y1={a.y}
                    x2={b.x}
                    y2={b.y}
                    stroke={marked.includes(key(e)) ? 'orange' : '#58958e'}
                    strokeWidth={4}
                    onClick={(ev) => {
                      ev.stopPropagation()
                      select(i)
                    }}
                  />
                ) : null
              })}
              {coords.map((s) => {
                const p = points.get(s.id)!
                return (
                  <g
                    key={s.id}
                    onClick={(ev) => {
                      ev.stopPropagation()
                      choose(n.sites.indexOf(s))
                    }}
                  >
                    <circle cx={p.x} cy={p.y} r={8} fill="#173549" />
                    <text x={p.x + 10} y={p.y} fill="#173549">
                      {s.name.slice(0, 14)}
                    </text>
                  </g>
                )
              })}
            </svg>
          </>
        ) : (
          <div ref={el} style={{ height: 430 }} />
        )
      ) : (
        <svg
          className={dense ? 'denseDiagram' : ''}
          viewBox={'0 0 700 ' + height}
          role="group"
          aria-label="Schéma interactif"
        >
          {n.links.map((e, i) => {
            const a = point(e.source),
              b = point(e.target)
            const active = marked.includes(key(e))
            const color = active ? '#da761c' : '#5184bd'
            const bow =
              dense &&
              ((a.x === b.x && Math.abs(a.y - b.y) > 70) || (a.y === b.y && Math.abs(a.x - b.x) > 140))
            return (
              <g
                key={key(e)}
                onClick={() => select(i)}
                role="button"
                tabIndex={0}
                aria-label={'Liaison ' + key(e)}
                onKeyDown={(ev) => {
                  if (ev.key === 'Enter') select(i)
                }}
              >
                {bow ? (
                  <>
                    <path d={cable(a, b)} stroke="transparent" strokeWidth={18} fill="none" />
                    <path
                      d={cable(a, b)}
                      stroke={color}
                      strokeWidth={active ? 5 : 2.6}
                      strokeDasharray={active ? '10 4' : undefined}
                      fill="none"
                    />
                  </>
                ) : (
                  <>
                    <line x1={a.x} y1={a.y} x2={b.x} y2={b.y} stroke="transparent" strokeWidth="18" />
                    <line
                      x1={a.x}
                      y1={a.y}
                      x2={b.x}
                      y2={b.y}
                      stroke={color}
                      strokeWidth={active ? 5 : 2.6}
                      strokeDasharray={active ? '10 4' : undefined}
                    />
                  </>
                )}
                <title>
                  {key(e)} · {num(e.cost_dh)} DH · {e.latency_ms} ms · {e.capacity_mbps} Mbit/s
                </title>
              </g>
            )
          })}
          {pos.map((p, i) => (
            <g
              key={p.id}
              transform={'translate(' + p.x + ' ' + p.y + ')'}
              onClick={() => choose(i)}
              tabIndex={0}
              role="button"
              aria-label={n.sites[i].name}
              onKeyDown={(ev) => {
                if (ev.key === 'Enter') choose(i)
              }}
            >
              <circle r={dense ? 19 : 26} fill="#1c6be8" opacity=".12" />
              <circle r={dense ? 17 : 21} fill="#195ac6" stroke="white" strokeWidth="3" />
              <text
                textAnchor="middle"
                y="5"
                fontSize={p.id.length > 2 ? 11 : 15}
                fontWeight="700"
                fill="white"
              >
                {p.id.slice(0, 4)}
              </text>
              {!dense && (
                <text
                  y="42"
                  fontWeight="650"
                  textAnchor="middle"
                  stroke="#f7faff"
                  strokeWidth="5"
                  paintOrder="stroke"
                >
                  {n.sites[i].name.slice(0, 19)}
                </text>
              )}
              <title>
                {p.id} · {n.sites[i].name}
              </title>
            </g>
          ))}
        </svg>
      )}
      <div className="legend">
        <span>{n.links.length} liaisons</span>
        {marked.length > 0 && <span>{legend}</span>}
        <small>
          {geo
            ? coords.length + ' / ' + n.sites.length + ' sites localisés'
            : 'Sélectionnez un site ou un câble pour le modifier'}
        </small>
      </div>
    </section>
  )
}
export default function App() {
  const [n, set] = useState<Network>(blank),
    [id, setId] = useState(''),
    [projects, list] = useState<Project[]>([]),
    [db, storage] = useState('')
  const simulationOutput = useRef<HTMLDivElement>(null)
  const [treeOnly, showTree] = useState(false)
  const [tab, page] = useState(3),
    [msg, say] = useState(''),
    [busy, lock] = useState(false),
    [r, result] = useState<Result>()
  const [site, S] = useState(-1),
    [edge, E] = useState(-1),
    [mode, M] = useState('kruskal'),
    [src, A] = useState(''),
    [dst, B] = useState(''),
    [change, C] = useState('failure'),
    [delay, D] = useState(5),
    [threshold, T] = useState(0.4)
  const [lat, X] = useState<number>(),
    [lon, Y] = useState<number>()
  const [revision, revisionSet] = useState(0)
  const [dirty, mark] = useState(false)
  const [incident, selectIncident] = useState(0)
  const [built, plan] = useState<string[]>([])
  const [history, records] = useState<Project[]>([])
  const [sid, pick] = useState('')
  const filtered = (tab === 2 || tab === 4) && mode !== 'kruskal' && built.length > 0
  const visible = n.links.filter((l) => !filtered || built.includes(key(l)))
  const scenario = {
    network: n,
    mode,
    source: src,
    target: dst,
    index: incident,
    change,
    delay: change === 'delay' && mode === 'dijkstra' ? delay : 5,
    threshold,
    built: mode === 'kruskal' ? [] : built,
  }
  async function replay() {
    const x = await call('scenarios/' + sid)
    const y = await call('simulate', x)
    load(x.network)
    pick(sid)
    plan(x.built)
    M(x.mode)
    A(x.source)
    B(x.target)
    selectIncident(x.index)
    C(x.change)
    D(x.delay)
    T(x.threshold)
    page(2)
    result(y)
  }
  useEffect(() => {
    if (!dirty) return
    const warn = (e: BeforeUnloadEvent) => {
      e.preventDefault()
      e.returnValue = true
    }
    window.addEventListener('beforeunload', warn)
    return () => window.removeEventListener('beforeunload', warn)
  }, [dirty])
  const e = n.links[edge],
    s = n.sites[site],
    offer = n.offers?.find((o) => e && key(o) === key(e))
  const patch = (p: Partial<Network>) => {
    if (p.links || p.sites || p.resilience_budget_dh !== undefined) {
      plan([])
      selectIncident(0)
    }
    set({ ...n, ...p })
    mark(true)
    result(undefined)
    say('')
  }
  function load(t: Network, k = '', destination = 0) {
    showTree(false)
    pick('')
    plan([])
    selectIncident(0)
    revisionSet((x) => x + 1)
    set(t)
    setId(k)
    M('kruskal')
    C('failure')
    T(0.4)
    D(5)
    mark(false)
    say('')
    S(-1)
    E(t.links.length ? 0 : -1)
    X(undefined)
    Y(undefined)
    A(t.sites[0]?.id || '')
    B(t.sites.at(-1)?.id || '')
    result(undefined)
    page(destination)
  }
  async function run(fn: () => Promise<void>) {
    lock(true)
    say('')
    try {
      await fn()
    } catch (err) {
      say(err instanceof Error ? err.message : String(err))
    } finally {
      lock(false)
    }
  }
  async function refresh() {
    const x = await call('projects')
    list(x.items)
    storage(x.storage)
    records(await call('scenarios'))
  }
  useEffect(() => {
    run(async () => {
      load(await requestNetwork(), '', 3)
      await refresh()
    })
  }, [])
  const leave = () => !dirty || confirm('Abandonner les modifications non enregistrées ?')
  function openExample(size: number) {
    if (!leave()) return
    run(async () => {
      const sample = await call('examples/' + size)
      load(sample, '', 2)
      selectIncident(sample.sites.length - 2)
      window.scrollTo(0, 0)
    })
  }
  const options = n.sites.map((t) => (
    <option key={t.id} value={t.id}>
      {t.id} · {t.name}
    </option>
  ))
  const lines = n.links.map((t, i) =>
    filtered && !built.includes(key(t)) ? null : (
      <option key={key(t)} value={i}>
        {t.source} ↔ {t.target}
      </option>
    ),
  )
  const choose = (i: number) => {
    S(i)
    X(n.sites[i]?.latitude ?? undefined)
    Y(n.sites[i]?.longitude ?? undefined)
  }
  const keep = (links: Link[]) => ({
    links,
    offers: n.offers?.filter((o) => links.some((l) => key(l) === key(o))),
  })
  const cost = n.links.reduce((a, l) => a + l.cost_dh, 0)
  useEffect(() => {
    if (r && window.matchMedia('(max-width: 940px)').matches) {
      simulationOutput.current?.scrollIntoView({ block: 'start' })
    }
  }, [r])
  const kr = !!r && mode === 'kruskal' && (tab === 2 || tab === 4)
  const shown = kr
    ? visible.filter((l) => r!.built.includes(key(l)) && (!treeOnly || !r!.links.includes(key(l))))
    : visible
  const title = pages.find((x) => x.id === (tab === 1 ? 0 : tab))!.label
  function navigate(to: number) {
    page(to)
    say('')
    window.scrollTo(0, 0)
  }
  function simulate(next: string) {
    if (next !== mode) result(undefined)
    if (
      next === 'dijkstra' &&
      (!n.links[incident] || (built.length && !built.includes(key(n.links[incident]))))
    )
      selectIncident(n.links.findIndex((l) => !built.length || built.includes(key(l))))
    M(next)
    navigate(2)
  }
  const putSite = (ev: React.FormEvent<HTMLFormElement>) => {
    ev.preventDefault()
    const f = new FormData(ev.currentTarget),
      v = (k: string) => String(f.get(k)).trim()
    const t = {
      id: v('id'),
      name: v('name'),
      latitude: v('lat') ? +v('lat') : null,
      longitude: v('lon') ? +v('lon') : null,
    }
    if (
      !t.name ||
      (!s && n.sites.some((a) => a.id === t.id)) ||
      (t.latitude == null) !== (t.longitude == null)
    )
      return say('Vérifiez le nom, les coordonnées et l’unicité du code.')
    if (!s && n.sites.length >= 100) return say('Maximum 100 sites.')
    if (!s && !src) A(t.id)
    if (!s && n.sites.length === 1) B(t.id)
    patch({ sites: s ? n.sites.map((a) => (a === s ? t : a)) : [...n.sites, t] })
    choose(-1)
    ev.currentTarget.reset()
  }
  const putEdge = (ev: React.FormEvent<HTMLFormElement>) => {
    ev.preventDefault()
    const f = new FormData(ev.currentTarget),
      v = (k: string) => String(f.get(k))
    const t = {
      source: v('a'),
      target: v('b'),
      cost_dh: +v('cost'),
      capacity_mbps: +v('cap'),
      latency_ms: +v('delay'),
    }
    if (
      t.source === t.target ||
      n.links.some((a) => a !== e && key(t) === key(a)) ||
      !!+v('price') !== !!+v('extra')
    )
      return say(
        'Choisissez deux sites distincts, une liaison unique et les deux valeurs de l’offre ou aucune.',
      )
    if (!e && n.links.length >= 400) return say('Maximum 400 liaisons.')
    const offers = (n.offers || []).filter((a) => a !== offer)
    if (+v('price'))
      offers.push({ source: t.source, target: t.target, price_dh: +v('price'), extra_mbps: +v('extra') })
    patch({ links: e ? n.links.map((a) => (a === e ? t : a)) : [...n.links, t], offers })
    E(-1)
    ev.currentTarget.reset()
  }

  const exports = (
    <div className="tools exports">
      <button onClick={() => downloadNetwork(n)}>
        <Download size={16} />
        JSON
      </button>
      <button
        onClick={() =>
          run(async () => {
            const a = document.createElement('a')
            a.href = URL.createObjectURL(new Blob([await call('export', n)], { type: 'text/csv' }))
            a.download = 'reseau.csv'
            a.click()
            setTimeout(() => URL.revokeObjectURL(a.href), 1000)
          })
        }
      >
        <Download size={16} />
        CSV
      </button>
    </div>
  )
  const saved = (
    <section className="box saved">
      <h2>
        <History size={18} />
        Scénarios enregistrés
      </h2>
      <select aria-label="Scénarios enregistrés" value={sid} onChange={(ev) => pick(ev.target.value)}>
        <option value="">Choisir un scénario ({history.length})</option>
        {history.map((h) => (
          <option key={h.id} value={h.id}>
            {h.name} · {h.id.slice(0, 5)}
          </option>
        ))}
      </select>
      {sid && (
        <div className="tools">
          <button onClick={() => leave() && run(replay)}>Rejouer</button>
          <button
            onClick={() =>
              confirm('Supprimer ce scénario ?') &&
              run(async () => {
                await call('scenarios/' + sid, undefined, 'DELETE')
                pick('')
                await refresh()
              })
            }
          >
            Supprimer
          </button>
        </div>
      )}
    </section>
  )

  const diagram = (
    <MapEditor
      n={{ ...n, links: shown }}
      title={
        kr
          ? treeOnly
            ? 'Arbre minimal'
            : 'Plan recommandé'
          : tab === 0
            ? 'Éditeur de réseau'
            : 'Topologie du réseau'
      }
      legend={kr ? 'Secours' : mode === 'flow' ? 'Investissements' : 'Trajet'}
      marked={(tab === 2 || tab === 4) && !(kr && treeOnly) ? r?.links || [] : []}
      move={(i, a, b) => {
        patch({ sites: n.sites.map((v, j) => (i === j ? { ...v, latitude: a, longitude: b } : v)) })
        S(-1)
        page(0)
      }}
      choose={(i) => {
        choose(i)
        page(0)
      }}
      select={(i) => {
        E(n.links.indexOf(shown[i]))
        page(0)
      }}
      add={(a, b) => {
        page(0)
        choose(-1)
        X(+a.toFixed(6))
        Y(+b.toFixed(6))
      }}
    />
  )
  const trace = r && <Trace study={r.study} n={filtered ? { ...n, links: visible } : n} />
  const proof = kr && r && (
    <KruskalPlan network={n} built={r.built} backup={r.links} treeOnly={treeOnly} onView={showTree} />
  )
  const stats = [
    { label: 'Sites', value: n.sites.length, icon: RadioTower, unit: '' },
    { label: 'Liaisons candidates', value: n.links.length, icon: Cable, unit: '' },
    { label: 'Pose de tous les câbles', value: cost, icon: Wallet, unit: 'DH' },
    {
      label: 'Capacités cumulées',
      value: n.links.reduce((a, l) => a + l.capacity_mbps, 0),
      icon: Gauge,
      unit: 'Mbit/s',
    },
  ]
  const methodsList = (
    <div className="methods">
      {methods.map((m) => (
        <button key={m.id} onClick={() => simulate(m.id)}>
          <i>
            <m.icon size={20} />
          </i>
          <span>
            <small>{m.goal}</small>
            <b>{m.label}</b>
          </span>
          <ArrowRight size={17} />
        </button>
      ))}
    </div>
  )
  return (
    <div className="studio">
      <fieldset disabled={busy}>
        <div className="rail">
          <div className="brandmark">
            <i>
              <NetworkIcon size={23} />
            </i>
            Smart<span>Network</span>
          </div>
          <small>ESPACE DE TRAVAIL</small>
          <nav>
            {pages.map((item) => (
              <button
                aria-current={(tab === 1 ? 0 : tab) === item.id ? 'page' : undefined}
                key={item.id}
                onClick={() => navigate(item.id)}
              >
                <item.icon size={19} />
                {item.label}
              </button>
            ))}
          </nav>
          <div className="railFoot">
            <a href="/docs" target="_blank">
              <SquareArrowOutUpRight size={16} />
              Documentation API
            </a>
            <div>
              <Database size={17} />
              {db || 'Connexion…'}
              {db && <i />}
            </div>
          </div>
        </div>
        <main>
          <div className="tools actions">
            <select
              aria-label="Projets"
              value={id || 'draft'}
              onChange={(ev) => {
                const k = ev.target.value
                if (k.startsWith('sample:')) openExample(+k.split(':')[1])
                else if (leave()) run(async () => load(await call(k ? 'projects/' + k : 'demo'), k, 3))
              }}
            >
              {!id && (
                <option value="draft" disabled>
                  Projet courant
                </option>
              )}
              <option value="">Démonstration</option>
              <optgroup label="Corridors synthétiques">
                {[10, 50, 100].map((size) => (
                  <option key={size} value={'sample:' + size}>
                    Corridor · {size} sites
                  </option>
                ))}
              </optgroup>
              {projects.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name}
                </option>
              ))}
            </select>
            <button onClick={() => leave() && load(blank)}>
              <Plus size={16} />
              Nouveau
            </button>
            <button
              className="primary"
              onClick={() =>
                run(async () => {
                  const p = await call('projects' + (id ? '/' + id : ''), n, id ? 'PUT' : 'POST')
                  setId(p.id)
                  mark(false)
                  await refresh()
                  say('Projet enregistré.')
                })
              }
            >
              <Save size={16} />
              Enregistrer
            </button>
            {id && (
              <button
                onClick={() =>
                  confirm('Supprimer ce projet enregistré ?') &&
                  run(async () => {
                    await call('projects/' + id, undefined, 'DELETE')
                    setId('')
                    mark(true)
                    await refresh()
                  })
                }
              >
                Supprimer
              </button>
            )}
            <label
              className="import"
              tabIndex={0}
              onKeyDown={(ev) => {
                if (ev.key === 'Enter' || ev.key === ' ') {
                  ev.preventDefault()
                  ev.currentTarget.querySelector('input')?.click()
                }
              }}
            >
              <Upload size={16} />
              Importer
              <input
                hidden
                type="file"
                accept=".csv,.json"
                onChange={(ev) => {
                  const f = ev.target.files?.[0]
                  ev.target.value = ''
                  if (f && leave())
                    run(async () => {
                      if (f.size > 1048576) throw Error('Maximum 1 Mo')
                      load(
                        f.name.toLowerCase().endsWith('.csv')
                          ? await call('import', { text: await f.text() })
                          : await requestNetwork(f),
                      )
                      mark(true)
                    })
                }}
              />
            </label>
          </div>
          <div className="shell">
            <div className="pageHead">
              <div>
                <h1>{title}</h1>
                <div className="projectLine">
                  <PencilLine size={15} />
                  <input
                    className="project"
                    aria-label="Nom du projet"
                    maxLength={64}
                    value={n.name}
                    onChange={(ev) => patch({ name: ev.target.value })}
                  />
                  <small>{dirty ? 'Modifié' : id ? 'Enregistré' : 'Brouillon'}</small>
                </div>
              </div>
              {tab === 3 ? (
                <button className="primary" onClick={() => navigate(2)}>
                  <CirclePlay size={17} />
                  Lancer une simulation
                </button>
              ) : tab <= 1 ? (
                <div className="tools">
                  <button aria-pressed={tab === 0} onClick={() => navigate(0)}>
                    <PencilLine size={16} />
                    Éditeur
                  </button>
                  <button aria-pressed={tab === 1} onClick={() => navigate(1)}>
                    <Layers3 size={16} />
                    Inspection
                  </button>
                </div>
              ) : tab === 2 ? (
                <button onClick={() => navigate(4)}>
                  <ChartNoAxesCombined size={16} />
                  Voir l’analyse
                </button>
              ) : (
                <button onClick={() => navigate(2)}>
                  <SlidersHorizontal size={16} />
                  Paramètres
                </button>
              )}
            </div>
            {(busy || msg) && <p role="status">{busy ? 'Traitement en cours…' : msg}</p>}
            {tab === 3 && (
              <>
                <div className="stats">
                  {stats.map((k) => (
                    <div key={k.label}>
                      <i>
                        <k.icon size={20} />
                      </i>
                      <div>
                        <small>{k.label}</small>
                        <strong>
                          {num(k.value)} <em>{k.unit}</em>
                        </strong>
                      </div>
                    </div>
                  ))}
                </div>
                <div className="layout home">
                  {diagram}
                  <div className="column">
                    <section className="funds">
                      <svg viewBox="0 0 320 220" aria-hidden="true">
                        {Array.from({ length: 22 }, (_, i) => (
                          <ellipse
                            key={i}
                            cx={315 + i * 2}
                            cy={i * 2}
                            rx={60 + i * 6}
                            ry={65 + i * 7}
                            transform="rotate(30 320 0)"
                          />
                        ))}
                      </svg>
                      <h2>
                        <Wallet size={19} />
                        Budgets disponibles
                      </h2>
                      <small>Secours et résilience</small>
                      <strong>
                        {num(n.resilience_budget_dh || 0)} <em>DH</em>
                      </strong>
                      <small>Renforcement de capacité</small>
                      <strong>
                        {num(n.capacity_budget_dh || 0)} <em>DH</em>
                      </strong>
                      <button onClick={() => simulate(mode === 'flow' ? 'flow' : 'kruskal')}>
                        Ajuster les budgets <ArrowRight size={16} />
                      </button>
                    </section>
                    <section className="box portfolio">
                      <h2>
                        <FolderOpen size={18} />
                        Bibliothèque
                      </h2>
                      <button onClick={() => navigate(5)}>
                        Scénarios enregistrés <b>{history.length}</b>
                        <ArrowUpRight size={16} />
                      </button>
                      <button onClick={() => navigate(0)}>
                        Modifier le réseau <ArrowUpRight size={16} />
                      </button>
                    </section>
                  </div>
                </div>
                <h2 className="caption">Simulations par objectif</h2>
                {methodsList}
              </>
            )}
            {tab === 1 && (n.links.length ? <Inspector network={n} /> : <p>Ajoutez une liaison.</p>)}
            {tab === 4 &&
              (r ? (
                <div className="layout analysis">
                  <Chart result={r} name={n.name} />
                  <div className="column">
                    {proof}
                    {trace}
                    {diagram}
                    <button onClick={() => navigate(5)}>
                      Accéder aux rapports <ArrowRight size={16} />
                    </button>
                  </div>
                </div>
              ) : (
                <section className="box empty">
                  <ChartNoAxesCombined size={32} />
                  <h2>Choisissez une simulation à comparer</h2>
                  <p>Réglez les paramètres puis lancez la comparaison pour afficher les mesures.</p>
                  {methodsList}
                </section>
              ))}
            {(tab === 3 || tab === 4) && <Bench request={call} open={openExample} />}
            {tab === 5 && (
              <div className="layout">
                <div className="column">
                  <section className="box">
                    <h2>
                      <Download size={18} />
                      Exporter le réseau candidat
                    </h2>
                    <p>Les fichiers contiennent les sites, les câbles, les offres et les budgets.</p>
                    {exports}
                  </section>
                  {r ? (
                    <Chart result={r} name={n.name} />
                  ) : (
                    <section className="box empty">
                      <FileText size={30} />
                      <h2>Rapport de simulation</h2>
                      <p>
                        Rejouez un scénario enregistré ou lancez une comparaison pour produire le PDF.
                      </p>
                      <button onClick={() => navigate(2)}>Configurer une simulation</button>
                    </section>
                  )}
                </div>
                {saved}
              </div>
            )}
            {(tab === 0 || tab === 2) && (
              <div className="layout">
                <div className="column" ref={simulationOutput}>
                  {proof}
                  {r && !kr && tab === 2 && <Chart result={r} name={n.name} compact />}
                  {tab === 2 && trace}
                  {diagram}
                  {tab === 0 ? exports : r && kr && <Chart result={r} name={n.name} compact />}
                </div>
                <aside className="column" key={revision}>
                  {tab === 0 ? (
                    <>
                      <form
                        className="box"
                        onSubmit={putSite}
                        key={'s' + site + lat + lon + n.sites.length}
                      >
                        <h2>
                          <RadioTower size={18} />
                          Site
                        </h2>
                        <select
                          aria-label="Site à modifier"
                          value={site}
                          onChange={(ev) => choose(+ev.target.value)}
                        >
                          <option value="-1">＋ Ajouter un site</option>
                          {n.sites.map((a, i) => (
                            <option key={i} value={i}>
                              {a.id} · {a.name}
                            </option>
                          ))}
                        </select>
                        <div className="duo">
                          <label>
                            Code
                            <input
                              name="id"
                              required
                              pattern="[A-Za-z0-9_\-]{1,24}"
                              readOnly={!!s}
                              defaultValue={s?.id}
                            />
                          </label>
                          <label>
                            Nom
                            <input name="name" required maxLength={64} defaultValue={s?.name} />
                          </label>
                          <label>
                            Latitude
                            <input
                              type="number"
                              step="any"
                              min="-90"
                              max="90"
                              name="lat"
                              defaultValue={lat}
                            />
                          </label>
                          <label>
                            Longitude
                            <input
                              type="number"
                              step="any"
                              min="-180"
                              max="180"
                              name="lon"
                              defaultValue={lon}
                            />
                          </label>
                        </div>
                        <button className="primary">{s ? 'Modifier' : 'Ajouter'} le site</button>
                        {s && (
                          <button
                            type="button"
                            onClick={() => {
                              if (confirm('Supprimer le site et ses liaisons ?')) {
                                if (src === s.id) A('')
                                if (dst === s.id) B('')
                                patch({
                                  sites: n.sites.filter((a) => a !== s),
                                  ...keep(n.links.filter((a) => ![a.source, a.target].includes(s.id))),
                                })
                                choose(-1)
                                E(-1)
                              }
                            }}
                          >
                            Retirer
                          </button>
                        )}
                      </form>
                      <form className="box" onSubmit={putEdge} key={'e' + edge + '-' + n.links.length}>
                        <h2>
                          <Cable size={18} />
                          Liaison
                        </h2>
                        <select
                          aria-label="Liaison à modifier"
                          value={edge}
                          onChange={(ev) => E(+ev.target.value)}
                        >
                          <option value="-1">＋ Nouvelle liaison</option>
                          {lines}
                        </select>
                        <div className="duo">
                          <label>
                            Départ
                            <select required name="a" defaultValue={e?.source}>
                              {options}
                            </select>
                          </label>
                          <label>
                            Arrivée
                            <select required name="b" defaultValue={e?.target || n.sites[1]?.id}>
                              {options}
                            </select>
                          </label>
                          {(
                            [
                              ['cost', 'Coût (DH)', e?.cost_dh],
                              ['delay', 'Latence (ms)', e?.latency_ms],
                              ['cap', 'Débit (Mbit/s)', e?.capacity_mbps],
                              ['price', 'Offre (DH)', offer?.price_dh],
                              ['extra', 'Ajout (Mbit/s)', offer?.extra_mbps],
                            ] as const
                          ).map(([k, t, v], i) => (
                            <label key={k}>
                              {t}
                              <input
                                name={k}
                                type="number"
                                min={i === 1 ? 1e-12 : i < 3 ? 1 : 0}
                                step={i === 1 ? 'any' : 1}
                                required={i < 3}
                                defaultValue={v}
                              />
                            </label>
                          ))}
                        </div>
                        <button className="primary">{e ? 'Modifier' : 'Ajouter'} la liaison</button>
                        {e && (
                          <button
                            type="button"
                            onClick={() => {
                              patch(keep(n.links.filter((a) => a !== e)))
                              E(-1)
                            }}
                          >
                            Retirer
                          </button>
                        )}
                      </form>
                    </>
                  ) : (
                    <>
                      <form
                        className="box"
                        onChange={() => {
                          result(undefined)
                          say('')
                        }}
                        onSubmit={(ev) => {
                          ev.preventDefault()
                          run(async () => {
                            showTree(false)
                            result(await call('simulate', scenario))
                          })
                        }}
                      >
                        <h2>
                          <SlidersHorizontal size={18} />
                          Paramètres
                        </h2>
                        {mode !== 'kruskal' && built.length > 0 && (
                          <div className="scope">
                            Plan validé · {built.length} liaisons sur {n.links.length}
                            <button
                              type="button"
                              onClick={() => {
                                plan([])
                                result(undefined)
                              }}
                            >
                              Toutes les liaisons
                            </button>
                          </div>
                        )}
                        <select
                          aria-label="Algorithme"
                          value={mode}
                          onChange={(ev) => {
                            M(ev.target.value)
                            if (
                              ev.target.value === 'dijkstra' &&
                              (!n.links[incident] ||
                                (built.length && !built.includes(key(n.links[incident]))))
                            )
                              selectIncident(
                                n.links.findIndex((l) => !built.length || built.includes(key(l))),
                              )
                          }}
                        >
                          <option value="kruskal">Kruskal · Résilience</option>
                          <option value="dijkstra">Dijkstra · Routage</option>
                          <option value="flow">Ford-Fulkerson · Débit</option>
                        </select>
                        {mode !== 'kruskal' && (
                          <div className="duo">
                            <label>
                              Source
                              <select required value={src} onChange={(ev) => A(ev.target.value)}>
                                <option value="">Choisir</option>
                                {options}
                              </select>
                            </label>
                            <label>
                              Destination
                              <select required value={dst} onChange={(ev) => B(ev.target.value)}>
                                <option value="">Choisir</option>
                                {options}
                              </select>
                            </label>
                          </div>
                        )}
                        {mode === 'dijkstra' ? (
                          <>
                            <label>
                              Liaison modifiée
                              <select
                                required
                                value={incident < 0 || !n.links[incident] ? '' : incident}
                                onChange={(ev) =>
                                  selectIncident(ev.target.value === '' ? -1 : +ev.target.value)
                                }
                              >
                                <option value="">Choisir</option>
                                {lines}
                              </select>
                            </label>
                            <select value={change} onChange={(ev) => C(ev.target.value)}>
                              <option value="failure">Panne</option>
                              <option value="delay">Nouvelle latence</option>
                            </select>
                            {change === 'delay' && (
                              <label>
                                Latence (ms)
                                <input
                                  type="number"
                                  min="0.000001"
                                  step="any"
                                  required
                                  value={delay || ''}
                                  onChange={(ev) => D(+ev.target.value)}
                                />
                              </label>
                            )}
                            <label>
                              Seuil de recalcul · {Math.round(threshold * 100)} %
                              <input
                                type="range"
                                min="0"
                                max="1"
                                step=".05"
                                value={threshold}
                                onChange={(ev) => T(+ev.target.value)}
                              />
                            </label>
                          </>
                        ) : (
                          <label>
                            Budget supplémentaire (DH)
                            <input
                              type="number"
                              min="0"
                              max="1000000000000"
                              required
                              value={mode === 'flow' ? n.capacity_budget_dh : n.resilience_budget_dh}
                              onChange={(ev) =>
                                patch(
                                  mode === 'flow'
                                    ? { capacity_budget_dh: +ev.target.value }
                                    : { resilience_budget_dh: +ev.target.value },
                                )
                              }
                            />
                          </label>
                        )}
                        <p>
                          {mode === 'flow'
                            ? 'Renseignez les offres de capacité dans Conception.'
                            : mode === 'kruskal'
                              ? 'Chaque liaison hors arbre est un secours potentiel.'
                              : 'Le scénario est temporaire. Le réseau enregistré reste intact.'}
                        </p>
                        <button className="primary">Comparer les méthodes →</button>
                        {r && (
                          <>
                            <button
                              type="button"
                              onClick={() =>
                                run(async () => {
                                  const x = await call('scenarios', scenario)
                                  pick(x.id)
                                  await refresh()
                                  say('Scénario enregistré avec une copie du réseau.')
                                })
                              }
                            >
                              Enregistrer le scénario
                            </button>
                            {mode === 'kruskal' && (
                              <button
                                className="primary"
                                type="button"
                                onClick={() => {
                                  plan(shown.map(key))
                                  C('failure')
                                  selectIncident(n.links.indexOf(shown[0]))
                                  M('dijkstra')
                                  result(undefined)
                                  say(
                                    'Plan appliqué au routage et au débit. Les pannes sont temporaires.',
                                  )
                                }}
                              >
                                {treeOnly ? 'Valider l’arbre seul' : 'Valider le plan'} · {shown.length}{' '}
                                liaisons
                              </button>
                            )}
                          </>
                        )}
                        {r && (
                          <button type="button" onClick={() => navigate(4)}>
                            Analyse détaillée <ArrowRight size={16} />
                          </button>
                        )}
                      </form>
                      {saved}
                    </>
                  )}
                </aside>
              </div>
            )}
          </div>
        </main>
      </fieldset>
    </div>
  )
}
