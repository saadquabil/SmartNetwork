import { useEffect, useRef, useState } from 'react'
import {
  ArrowDownNarrowWide, ArrowLeftRight, ArrowUpRight, ArrowUpWideNarrow,
  BookOpen, Check, ChevronRight, Download, FileJson, Info, Link2, LoaderCircle,
  MapPin, Network as NetworkIcon, RefreshCw, RotateCcw, Upload, X,
} from 'lucide-react'
import Topology from './components/Topology'
import { downloadNetwork, measure, metricKeys, metrics, requestNetwork } from './lib/network'
import type { Link, Metric, Network } from './lib/network'

type Order = 'file' | 'asc' | 'desc'
const sortText = { file: 'Ordre du fichier', asc: 'Ordre croissant', desc: 'Ordre décroissant' }

export function Inspector({ network }: { network: Network }) {
  const [index, setIndex] = useState(() => Math.max(0, network.links.findIndex(
    l => l.source === 'C' && l.target === 'D',
  )))
  const [metric, setMetric] = useState<Metric>('cost_dh')
  const [order, setOrder] = useState<Order>('file')
  const names = new Map(network.sites.map(s => [s.id, s.name]))
  const active = network.links[index]
  const list = [...network.links]
  if (order !== 'file') {
    list.sort((a, b) => (order === 'asc' ? 1 : -1) * (a[metric] - b[metric]))
  }
  const select = (link: Link) => setIndex(network.links.indexOf(link))
  const changeOrder = () => setOrder(order === 'file' ? 'asc' : order === 'asc' ? 'desc' : 'file')
  return (
    <div className="workspace">
      <section className="panel overview" aria-labelledby="overview">
        <div className="pane-head flex flex-wrap items-center justify-between gap-3">
          <h2 id="overview"><NetworkIcon size={19}/>Topologie du réseau</h2>
          <div className="switch flex" role="group" aria-label="Mesure affichée">
            {metricKeys.map(k => <button key={k} aria-pressed={metric === k} onClick={() => setMetric(k)}>
              {metrics[k].label}
            </button>)}
          </div>
        </div>
        <Topology network={network} active={active} metric={metric} onSelect={select} />
        <div className="details" aria-live="polite">
          <div className="flex items-center gap-3">
            <div className="link-icon"><Link2 size={18}/></div>
            <div className="min-w-0">
              <div className="details-caption">Liaison sélectionnée</div>
              <h3 className="flex items-center gap-2">
                <span>{names.get(active.source)}</span>
                <ArrowLeftRight size={16} className="shrink-0"/>
                <span>{names.get(active.target)}</span>
              </h3>
            </div>
          </div>
          <dl className="data-grid">
            {metricKeys.map(k => <div key={k}>
              <dt>{k === 'cost_dh' ? 'Coût de pose' : metrics[k].label}</dt>
              <dd>{measure(active, k)}</dd>
            </div>)}
          </dl>
        </div>
      </section>
      <section className="panel links" aria-labelledby="links">
        <div className="pane-head flex items-center justify-between gap-2">
          <h2 id="links">Liaisons <span className="count">{list.length}</span></h2>
          <button className="sort flex items-center gap-2" onClick={changeOrder}
            title={sortText[order] + ' · Changer le tri'}
            aria-label={'Trier par ' + metrics[metric].label + '. ' + sortText[order]}>
            {metrics[metric].label}
            {order === 'asc' ? <ArrowDownNarrowWide size={15}/> :
              order === 'desc' ? <ArrowUpWideNarrow size={15}/> : <span aria-hidden="true">⇅</span>}
          </button>
        </div>
        <div className="rows">
          {list.map(link => (
            <button className="row" key={link.source + ':' + link.target}
              onClick={() => select(link)} aria-pressed={active === link}>
              <span className="code" title={link.source + ' – ' + link.target}>
                {link.source.length + link.target.length <= 4
                   ? link.source + link.target : <Link2 size={16}/>}
              </span>
              <span className="pair">{names.get(link.source)} – {names.get(link.target)}</span>
              <span className="value">{measure(link, metric)}</span>
              {active === link ? <Check size={15}/> : <ChevronRight size={15}/>}
            </button>
          ))}
        </div>
      </section>
    </div>
  )
}

export default function App() {
  const [network, setNetwork] = useState<Network>()
  const [fileName, setFileName] = useState('')
  const [revision, setRevision] = useState(0)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(true)
  const [online, setOnline] = useState<boolean>()
  const upload = useRef<HTMLInputElement>(null)

  async function load(file?: File) {
    setBusy(true)
    setError('')
    try {
      const next = await requestNetwork(file)
      setNetwork(next)
      setRevision(r => r + 1)
      setFileName(file?.name || '')
      setOnline(true)
    } catch (reason) {
      setError(reason instanceof Error && !(reason instanceof TypeError)
        ? reason.message : 'Serveur inaccessible. Relancez SmartNetwork puis réessayez.')
    } finally {
      setBusy(false)
    }
  }

  useEffect(() => {
    const check = () => fetch('/api/v1/health', { cache: 'no-store' })
      .then(r => setOnline(r.ok)).catch(() => setOnline(false))
    check()
    const timer = window.setInterval(check, 30000)
    return () => window.clearInterval(timer)
  }, [])
  useEffect(() => { void load() }, [])

  return (
    <>
      <header className="topbar">
        <div className="wrap flex items-center justify-between gap-3">
          <div className="brand flex items-center gap-2.5"><img src="/network.svg" alt="" width="36" height="36"/>
            SmartNetwork
          </div>
          <div className="flex items-center gap-5">
            <span className={'status ' + (online === true ? 'up' : '')}>
              <span/>{online === undefined ? 'Connexion…' : online ? 'API connectée' : 'API hors ligne'}
            </span>
            <a className="docs" href="/docs" target="_blank" rel="noreferrer" aria-label="Documentation de l’API">
              <BookOpen size={17}/><span>Documentation API</span><ArrowUpRight size={14}/>
            </a>
          </div>
        </div>
      </header>
      <main className="wrap">
        <div className="heading flex flex-wrap justify-between items-center gap-5">
          <div className="min-w-0">
            <div className="eyebrow flex items-center gap-2">
              {fileName ? <FileJson size={15}/> : <span className="dash"/>}
              {fileName || 'Réseau de démonstration'}
            </div>
            <h1>{network?.name || 'Ouverture du réseau'}</h1>
            {network && <div className="summary flex flex-wrap items-center gap-x-4 gap-y-1">
              <span><MapPin size={15}/>{network.sites.length} sites</span>
              <span><Link2 size={16}/>{network.links.length} liaison{network.links.length > 1 && 's'}</span>
              <span>{fileName ? 'Fichier local' : 'Données simulées'}</span>
            </div>}
          </div>
          <div className="actions flex flex-wrap gap-2.5">
            <input ref={upload} hidden type="file" accept=".json,application/json" aria-label="Fichier réseau JSON"
              onChange={e => {
                const selected = e.target.files?.[0]
                e.target.value = ''
                if (selected) void load(selected)
              }}/>
            {fileName && <button className="btn secondary" disabled={busy} onClick={() => load()}>
              <RotateCcw size={16}/>Démo
            </button>}
            <button className="btn secondary" disabled={busy || !network} onClick={() => network && downloadNetwork(network)}>
              <Download size={16}/>Exporter JSON
            </button>
            <button className="btn primary" disabled={busy} onClick={() => upload.current?.click()}>
              <Upload size={16}/>Importer JSON
            </button>
          </div>
        </div>
        {error && <div role="alert" className="alert flex items-center justify-between gap-4">
          <span>{error}{network && ' Le réseau affiché reste inchangé.'}</span>
          {network ? <button onClick={() => setError('')} aria-label="Fermer"><X size={18}/></button> :
            <button className="btn secondary" onClick={() => load()}><RefreshCw size={16}/>Réessayer</button>}
        </div>}
        {busy && !network && <div role="status" className="p-12 flex justify-center"><LoaderCircle className="animate-spin"/></div>}
        {network && <>
          <Inspector key={revision} network={network} />
          <div className="hint flex items-center gap-2">
            <Info size={15} className="shrink-0"/>
            <span>Sélectionnez une liaison sur le schéma ou dans la liste. Les fichiers importés restent en mémoire jusqu’au rechargement.</span>
          </div>
        </>}
      </main>
    </>
  )
}
