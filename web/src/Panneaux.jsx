// Fenêtres « Ce qu'AgentGuard a arrêté » et « Vérifier un paquet ».
import { useState } from 'react'
import { envoyer } from './api.js'
import { VERDICTS, age, depuis, explication } from './textes.js'

function Barre({ titre, onFermer }) {
  return (
    <div className="barre">
      <span className="nom">{titre}</span>
      <button className="icone" onMouseDown={(e) => e.stopPropagation()} onClick={onFermer} title="Masquer">×</button>
    </div>
  )
}

export function CarteVerdict({ p, quand }) {
  const [ico, mot, c, fond] = VERDICTS[p.decision]
  const version = p.version && !['inconnue', 'None'].includes(String(p.version)) ? ` ${p.version}` : ''
  return (
    <div className="verdict" style={{ background: fond, borderColor: `${c}40` }}>
      <div className="haut"><span>{ico} <b>{p.package}</b><span className="gris">{version}</span></span>
        <span style={{ color: c, fontWeight: 600 }}>{mot}{quand ? ` · ${quand}` : ''}</span></div>
      <div className="texte">{explication(p)}</div>
      <details>
        <summary>Détails techniques</summary>
        <ul>{(p.raisons_filtre || []).concat(p.raisons || []).map((r, i) => <li key={i}>{r}</li>)}</ul>
        {(p.alertes || []).map((v) => <div key={v.id} className="gris">{v.severity} · {v.id} · {v.summary}</div>)}
        {p.score != null && <div className="gris">Score de risque : {p.score} / 100</div>}
      </details>
    </div>
  )
}

export function Alertes({ alertes, onFermer }) {
  return (
    <div className="fenetre">
      <Barre titre="🛡️ Ce qu'AgentGuard a arrêté" onFermer={onFermer} />
      <div className="fil">
        {alertes.length ? alertes.slice(0, 20).map((p, i) => <CarteVerdict key={i} p={p} quand={depuis(age(p.ts))} />)
          : <div className="vide">Rien de dangereux pour l'instant. AgentGuard vérifie chaque paquet que tes agents essaient d'installer.</div>}
      </div>
    </div>
  )
}

export function Verifier({ code, cle, commandes, pcEnLigne, onFermer }) {
  const [saisie, setSaisie] = useState('')
  const [id, setId] = useState(null)
  const [erreur, setErreur] = useState(null)
  const c = commandes.find((x) => x.id === id)

  async function lancer(e) {
    e.preventDefault()
    let cmd = saisie.trim()
    if (!cmd) return
    if (!/^(pip3?|npm|yarn|pnpm|uv|poetry|python3?)\s/.test(cmd)) cmd = `pip install ${cmd}`
    try { setErreur(null); setId(await envoyer(code, cle, null, 'verifier', cmd)) } catch (err) { setErreur(err.message) }
  }

  return (
    <div className="fenetre">
      <Barre titre="🔎 Vérifier un paquet" onFermer={onFermer} />
      <form className="verifier" onSubmit={lancer}>
        <input value={saisie} onChange={(e) => setSaisie(e.target.value)} placeholder="ex. requests, npm install axios" />
        <button className="principal" disabled={!cle}>Vérifier</button>
      </form>
      <div className="fil">
        {!cle && <div className="vide">Ajoute ta clé de pilotage (Réglages) pour vérifier un paquet.</div>}
        {cle && !pcEnLigne && <div className="vide">Ton PC est hors ligne : la vérification se fera dès qu'il sera allumé.</div>}
        {erreur && <div className="vide">Erreur : {erreur}</div>}
        {id && (!c || c.statut !== 'fini') && <div className="vide">Vérification en cours sur ton PC…</div>}
        {c?.resultat?.paquets?.map((p, i) => <CarteVerdict key={i} p={p} />)}
        {c?.resultat?.pas_installation && <div className="vide">Ce n'est pas une installation de paquet.</div>}
        {c?.resultat?.erreur && <div className="vide">Erreur : {c.resultat.erreur}</div>}
      </div>
    </div>
  )
}
