import type { Link, Metric, Network } from '../lib/network'
import { measure } from '../lib/network'

type Point = { x: number; y: number }
type Props = {
  network: Network
  metric: Metric
  active: Link
  onSelect: (link: Link) => void
}

// Les positions servent uniquement au dessin. Les algorithmes liront les poids des liens.
function coordinates(sites: Network['sites']) {
  const predefined: Record<number, [number, number][]> = {
    2: [[195, 172], [585, 172]],
    3: [[124, 240], [390, 76], [656, 240]],
    4: [[115, 90], [665, 90], [115, 264], [665, 264]],
    5: [[78, 204], [234, 78], [390, 204], [546, 78], [702, 204]],
    6: [[70, 178], [265, 78], [265, 278], [515, 78], [515, 278], [710, 178]],
  }
  return new Map(sites.map(({ id }, i) => {
    const a = 2 * Math.PI * i / sites.length
    const [x, y] = predefined[sites.length]?.[i] ||
      [390 + 312 * Math.cos(a), 180 + 125 * Math.sin(a)]
    return [id, { x, y }]
  }))
}

function pathFor(a: Point, b: Point, count: number) {
  const x = (a.x + b.x) / 2
  const y = (a.y + b.y) / 2
  // Éviter qu'une liaison extérieure ne traverse les sommets du milieu.
  const bend = count === 5 && Math.abs(a.x - b.x) > 600 ? 110 :
    count === 6 && Math.abs(a.x - b.x) > 600 ? 142 : 0
  const path = bend
    ? 'M' + a.x + ',' + a.y + ' Q' + x + ',' + (y + 2 * bend) + ' ' + b.x + ',' + b.y
    : 'M' + a.x + ',' + a.y + ' L' + b.x + ',' + b.y
  return { path, x, y: y + bend }
}

const truncate = (s: string, max: number) => s.length <= max ? s : s.slice(0, max - 1) + '…'

export default function Topology({ network, metric, active, onSelect }: Props) {
  const { sites, links } = network
  const dense = sites.length > 6 || links.length > 10
  // Les grands jeux restent consultables en isolant la liaison choisie.
  const focus = sites.length > 10
  const visibleSites = focus ? sites.filter(s => [active.source, active.target].includes(s.id)) : sites
  const visibleLinks = focus ? [active] : [...links.filter(l => l !== active), active]
  const positions = coordinates(visibleSites)
  return (
    <div className="canvas">
      {focus && <span className="focus-note">Vue de la liaison sélectionnée</span>}
      <svg viewBox="0 0 780 360" role="img" aria-label="Schéma des liaisons. La liste permet aussi de les sélectionner.">
        {visibleLinks.map(link => {
          const { path, x, y } = pathFor(positions.get(link.source)!, positions.get(link.target)!, visibleSites.length)
          const selected = link === active
          const label = measure(link, metric)
          const width = label.length * 8.4 + 20
          return (
            <g key={link.source + ':' + link.target} className={'edge' + (selected ? ' chosen' : '')}
               onClick={() => onSelect(link)}>
              <title>{link.source} – {link.target} · {label}</title>
              <path d={path} stroke="transparent" strokeWidth="24" fill="none" />
              <path className="stroke" d={path} fill="none" />
              {(selected || !dense) &&
                <g transform={'translate(' + x + ',' + y + ')'}>
                  <rect x={-width / 2} y={-14} width={width} height="28" rx="8"/>
                  <text textAnchor="middle" y="5">{label}</text>
                </g>}
            </g>
          )
        })}
        {visibleSites.map(site => {
          const { x, y } = positions.get(site.id)!
          const selected = site.id === active.source || site.id === active.target
          const above = y < 150
          return (
            <g key={site.id} transform={'translate(' + x + ',' + y + ')'}
               className={'point' + (selected ? ' chosen' : '')}>
              <title>{site.name}</title>
              <circle r="28" className="halo" />
              <circle r="21" className="core" />
              <text y="6" textAnchor="middle" className="letter">{truncate(site.id, 3)}</text>
              {(!dense || selected) && <text y={above ? -36 : 48} textAnchor="middle" className="city">
                {truncate(site.name, 13)}
              </text>}
            </g>
          )
        })}
      </svg>
    </div>
  )
}
