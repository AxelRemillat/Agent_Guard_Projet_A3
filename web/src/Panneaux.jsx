// Zone fixe en haut : ce qu'AgentGuard a arrêté, et la vérification d'un paquet.
import { useState } from 'react'
import { envoyer } from './api.js'
import Icone from './Icones.jsx'
import { VERDICTS, age, depuis, explication } from './textes.js'

const ICONES = { deny: 'interdit', ask: 'attention', allow: 'valide' }

export function CarteVerdict({ p, quand }) {
  const [mot, couleur] = VERDICTS[p.decision]
  const version = p.version && !['inconnue', 'None'].includes(String(p.version)) ? p.version : ''
  return (
    <div className="verdict" style={{ '--c': couleur }}>
      <div className="haut">
        <Icone nom={ICONES[p.decision]} taille={14} style={{ color: couleur }} />
        <b>{p.package}</b>{version && <span className="gris">{version}</span>}
        <span className="badge">{mot}</span>
        {quand && <span className="gris quand">{quand}</span>}
      </div>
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

export function Alertes({ alertes, demo }) {
  return (
    <section className="panneau">
      <div className="titre-panneau"><Icone nom="bouclier" />{demo ? "Ce qu'AgentGuard a arrêté" : "Ce qu'AgentGuard a arrêté ou signalé"}
        {alertes.length > 0 && <span className="compteur">{alertes.length}</span>}</div>
      <div className="defile">
        {alertes.length ? alertes.slice(0, 20).map((p, i) => <CarteVerdict key={i} p={p} quand={depuis(age(p.ts))} />)
          : <div className="vide">Rien de dangereux pour l'instant. AgentGuard vérifie chaque {demo ? "paquet que tes agents essaient d'installer" : 'paquet et chaque téléchargement de tes agents'}.</div>}
      </div>
    </section>
  )
}

export function Verifier({ code, cle, commandes, pcEnLigne, demo }) {
  const [saisie, setSaisie] = useState('')
  const [id, setId] = useState(null)
  const [erreur, setErreur] = useState(null)
  const c = commandes.find((x) => x.id === id)

  async function lancer(e) {
    e.preventDefault()
    let cmd = saisie.trim()
    if (!cmd) return
    if (demo) { if (!/^(pip3?|npm|yarn|pnpm|uv|poetry|python3?)\s/i.test(cmd)) cmd = `pip install ${cmd}` }
    else if (/^https?:\/\//i.test(cmd)) cmd = `curl -LO ${cmd}`
    else if (!/^(pip3?|npm|yarn|pnpm|uv|poetry|python3?|cargo|gem|go|composer|dotnet|nuget|winget|choco|apt|brew|scoop|curl|wget|iwr|invoke-webrequest|git|certutil|bitsadmin|sudo)\s/i.test(cmd)) cmd = `pip install ${cmd}`
    try { setErreur(null); setId(await envoyer(code, cle, null, 'verifier', cmd)) } catch (err) { setErreur(err.message) }
  }

  return (
    <section className="panneau">
      <div className="titre-panneau"><Icone nom="recherche" />{demo ? 'Vérifier un paquet' : 'Vérifier un paquet ou un lien'}</div>
      <form className="verifier" onSubmit={lancer}>
        <input value={saisie} onChange={(e) => setSaisie(e.target.value)} placeholder={demo ? 'requests, npm install axios…' : 'requests, cargo install serde, une adresse https://…'} />
        <button className="principal" disabled={!cle}>Vérifier</button>
      </form>
      <div className="defile">
        {!cle && <div className="vide">Ajoute ta clé de pilotage dans les réglages pour vérifier un paquet.</div>}
        {cle && !pcEnLigne && <div className="vide">Ton PC est hors ligne : la vérification se fera dès qu'il sera allumé.</div>}
        {erreur && <div className="vide">Erreur : {erreur}</div>}
        {id && (!c || c.statut !== 'fini') && <div className="vide">Vérification en cours sur ton PC…</div>}
        {c?.resultat?.paquets?.map((p, i) => <CarteVerdict key={i} p={p} />)}
        {c?.resultat?.pas_installation && <div className="vide">Ce n'est pas une installation de paquet.</div>}
        {c?.resultat?.erreur && <div className="vide">Erreur : {c.resultat.erreur}</div>}
        {!id && cle && <div className="vide">{demo ? "Tape un nom de paquet Python ou JavaScript : ton PC l'analyse avec la même chaîne que pour tes agents."
          : "Un paquet (Python, JavaScript, Rust, Ruby, Go, PHP, .NET), un logiciel (winget, apt) ou un lien de téléchargement : ton PC l'analyse comme pour tes agents."}</div>}
      </div>
    </section>
  )
}
