// Tout ce qui traduit les données techniques en français simple.

export const ETATS = {
  travaille: ['Travaille', 'var(--vert)'],
  attend: ['Attend ta réponse', 'var(--orange)'],
  pilote: ['Attend ton message', 'var(--violet)'],
  prete: ['A fini', 'var(--bleu)'],
  pause: ['En pause', 'var(--rouge)'],
  fermee: ['Fermé', 'var(--gris)'],
}

export const age = (ts) => {
  const t = Date.parse(ts)
  return Number.isNaN(t) ? 1e9 : (Date.now() - t) / 1000
}

export const depuis = (s) =>
  s < 60 ? "à l'instant" : s < 3600 ? `il y a ${Math.floor(s / 60)} min`
    : s < 86400 ? `il y a ${Math.floor(s / 3600)} h` : `il y a ${Math.floor(s / 86400)} j`

export function etat(f) {
  const a = age(f.ts)
  if (f.pause) return 'pause'
  if (f.statut === 'fermée' || a > 3 * 86400) return 'fermee'
  if (f.attend_ts && age(f.attend_ts) < a) return 'attend'
  if (f.statut === 'travaille' && a < 300) return 'travaille'
  return f.pilote ? 'pilote' : 'prete'
}

const VERBES = {
  Read: 'Lit', Write: 'Crée', Edit: 'Modifie', MultiEdit: 'Modifie', Grep: 'Cherche dans le code',
  Glob: 'Parcourt les fichiers', WebSearch: 'Cherche sur internet', WebFetch: 'Lit une page web',
  Task: 'Délègue à un sous-agent', Agent: 'Délègue à un sous-agent', TodoWrite: 'Met à jour sa liste de tâches',
}

export function actionEnClair(texte) {
  if (!texte) return "Aucune action pour l'instant"
  const [outil, ...reste] = texte.split(' · ')
  const cible = reste.join(' · ')
  if (outil === 'Bash') return `Lance « ${cible.slice(0, 70)} »`
  if (['Read', 'Write', 'Edit', 'MultiEdit'].includes(outil)) {
    return `${VERBES[outil]} ${cible.replaceAll('\\', '/').split('/').pop()}`
  }
  return VERBES[outil] || `Utilise ${outil}`
}

export function explication(p) {
  if (p.explication) return p.explication
  const r = (p.raisons_filtre || []).join(' ').toLowerCase()
  if (r.includes('malware')) {
    return "C'est un logiciel malveillant connu. Installé, il pourrait voler tes mots de passe, tes clés d'API ou prendre le contrôle de ton PC."
  }
  if (r.includes('inexistant') || r.includes('halluciné')) {
    const vrai = r.includes('«') ? (p.raisons_filtre || []).join(' ').split('«').pop().split('»')[0].trim() : ''
    return "Ce paquet n'existe pas : l'IA a mal écrit ou inventé le nom. Des pirates publient exprès de faux paquets sous ces noms pour piéger les agents."
      + (vrai ? ` Tu voulais sûrement « ${vrai} ».` : '')
  }
  if (r.includes('introuvable') || r.includes('retirée')) {
    return "Cette version n'existe pas ou a été retirée du registre, souvent parce qu'elle était dangereuse."
  }
  if (p.ecosystem === 'Téléchargement' || !p.nb_alertes) {
    const raisons = (p.raisons_filtre || []).join(' ; ')
    if (raisons) return `${p.decision === 'deny' ? 'Bloqué' : 'À vérifier'} : ${raisons}.`
  }
  if (p.decision === 'deny') return `Cette version a ${p.nb_alertes || 0} faille(s) de sécurité graves. Utilise une version plus récente.`
  if (p.decision === 'ask') {
    const tout = (r + ' ' + (p.regle || '')).toLowerCase()
    if (tout.includes('faille')) return "Cette version a une faille de sécurité connue. AgentGuard met l'agent en pause : c'est à toi de valider avant l'installation."
    return "Paquet récent, peu connu ou avec des failles moyennes. AgentGuard met l'agent en pause : c'est à toi de valider avant l'installation."
  }
  return 'Paquet connu et sans problème de sécurité connu.'
}

export const VERDICTS = {
  deny: ['Bloqué', 'var(--rouge)'],
  ask: ['À vérifier', 'var(--orange)'],
  allow: ['Sans danger', 'var(--vert)'],
}

// Paquets bloqués ou à vérifier, du plus récent au plus ancien, sans doublon.
export function alertes(evts) {
  const vus = new Set()
  const out = []
  for (const e of [...evts].reverse()) {
    for (const p of e.analyse?.paquets || []) {
      const cle = `${p.package}|${p.version}|${p.decision}`
      if (p.decision !== 'allow' && !vus.has(cle)) {
        vus.add(cle)
        out.push({ ...p, ts: e.ts, commande: e.commande, session: e.session })
      }
    }
  }
  return out
}
