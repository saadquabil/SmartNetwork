import type { components } from './api.generated'

export type Network = components['schemas']['Network']
export type Link = components['schemas']['Link']
export type Metric = keyof typeof metrics
export const metrics = {
  cost_dh: { label: 'Coût', unit: 'DH' },
  latency_ms: { label: 'Latence', unit: 'ms' },
  capacity_mbps: { label: 'Capacité', unit: 'Mbit/s' },
}
export const metricKeys = Object.keys(metrics) as Metric[]
const fr = new Intl.NumberFormat('fr-FR', { maximumSignificantDigits: 12 })

export const measure = (link: Link, key: Metric) =>
  fr.format(link[key]) + ' ' + metrics[key].unit

export function validationMessage(issue?: components['schemas']['ValidationError']) {
  if (issue?.type==='too_short'&&issue.loc.at(-1)==='sites') return 'Ajoutez au moins deux sites.'
  if (issue?.type==='too_short'&&issue.loc.at(-1)==='links') return 'Ajoutez au moins une liaison.'
  if (!issue) return 'Le fichier ne respecte pas le format SmartNetwork.'
  if (issue.type === 'value_error') return issue.msg.replace(/^Value error, /, '')
  const messages: Record<string, string> = {
    missing: 'champ obligatoire absent',
    extra_forbidden: 'champ inconnu',
    greater_than: 'la valeur doit être strictement positive',
    greater_than_equal: 'valeur en dessous du minimum autorisé',
    less_than_equal: 'valeur au-dessus du maximum autorisé',
    too_short: 'liste trop courte',
    too_long: 'liste trop longue',
    string_pattern_mismatch: 'identifiant invalide (lettres, chiffres, tirets, 24 caractères maximum)',
    int_type: 'nombre entier attendu',
    float_type: 'nombre attendu',
  }
  const field = issue.loc.slice(1).join('.') || 'réseau'
  return field + ' — ' + (messages[issue.type] || 'donnée invalide') + '.'
}

export async function requestNetwork(file?: File): Promise<Network> {
  let body: string | undefined
  if (file) {
    if (file.size > 1024 * 1024) throw new Error('La taille du fichier dépasse 1 Mo.')
    body = await file.text()
    try { JSON.parse(body) } catch { throw new Error('Le fichier ne contient pas de JSON valide.') }
  }
  const url = file ? '/api/v1/networks/validate' : '/api/v1/demo'
  const response = await fetch(url, file ? {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body,
  } : {})
  if (response.status === 422) {
    const error: components['schemas']['HTTPValidationError'] = await response.json()
    throw new Error(validationMessage(error.detail?.[0]))
  }
  if (!response.ok) throw new Error('L’API est indisponible. Vérifiez le démarrage du serveur.')
  return response.json()
}

export function downloadNetwork(network: Network) {
  const url = URL.createObjectURL(new Blob([JSON.stringify(network, null, 2)], {
    type: 'application/json',
  }))
  const a = document.createElement('a')
  a.href = url
  a.download = 'SmartNetwork.json'
  a.click()
  window.setTimeout(() => URL.revokeObjectURL(url), 1000)
}
