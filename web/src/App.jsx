// Page unique : en-tête avec l'état général, puis le tableau de fenêtres.
import { useState } from 'react'
import Reglages, { lireConnexion } from './Reglages.jsx'
import Tableau, { reinitialiser } from './Tableau.jsx'
import { useDonnees } from './useDonnees.js'

const VSCODE = 'vscode://anthropic.claude-code/open'

function Resume({ d }) {
  const attente = d.agents.filter((a) => a.etat === 'attend').length
  const travail = d.agents.filter((a) => ['travaille', 'attend'].includes(a.etat)).length
  const bloques = d.alertes.filter((p) => p.decision === 'deny' && (Date.now() - Date.parse(p.ts)) / 1000 < 86400).length
  const [titre, c] = attente ? [`${attente} agent${attente > 1 ? 's attendent' : ' attend'} ta réponse dans VS Code`, '#C77700']
    : bloques ? [`${bloques} installation${bloques > 1 ? 's dangereuses bloquées' : ' dangereuse bloquée'} aujourd'hui`, '#B42318']
      : ['Tout va bien', '#1E7F4F']
  const pc = d.pcVu < 120
  return (
    <div className="resume">
      <span className="titre" style={{ color: c }}>{titre}</span>
      <span className="pastille" style={{ color: pc ? '#1E7F4F' : '#B42318' }}>● {pc ? 'PC connecté' : 'PC hors ligne'}</span>
      <span className="gris">{travail} agent{travail > 1 ? 's' : ''} au travail</span>
    </div>
  )
}

export default function App() {
  const [connexion, setConnexion] = useState(lireConnexion)
  const [reglages, setReglages] = useState(false)
  const [voirAnciens, setVoirAnciens] = useState(false)
  const [version, setVersion] = useState(0)
  const d = useDonnees(connexion.code, connexion.cle)

  return (
    <div className="page">
      <header>
        <div className="logo">
          <div className="carre">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#fff" strokeWidth="2"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" /></svg>
          </div>
          <div><div className="marque">AgentGuard</div><div className="gris">Le garde du corps de tes agents Claude Code</div></div>
        </div>
        <div className="outils">
          <label className="interrupteur"><input type="checkbox" checked={voirAnciens} onChange={() => setVoirAnciens(!voirAnciens)} /> Anciens agents</label>
          <button onClick={() => { reinitialiser(connexion.code); setVersion(version + 1) }}>Réorganiser</button>
          <button onClick={() => setReglages(true)}>⚙️ Réglages</button>
          <a className="bouton principal" href={VSCODE}>＋ Nouvel agent</a>
        </div>
      </header>

      {!connexion.code ? (
        <div className="accueil">
          <h1>Bienvenue sur AgentGuard</h1>
          <p>AgentGuard surveille ce que tes agents Claude Code installent et bloque les paquets dangereux avant qu'ils arrivent sur ton PC.</p>
          <ol>
            <li>Télécharge AgentGuard : <code>git clone https://github.com/AxelRemillat/Agent_Guard_Projet_A3</code></li>
            <li>Lance <code>python installer.py</code> : la page s'ouvre toute seule, reliée à ton PC.</li>
            <li>Ou entre ton code et ta clé dans <a href="#" onClick={(e) => { e.preventDefault(); setReglages(true) }}>Réglages</a>.</li>
          </ol>
        </div>
      ) : (
        <>
          <Resume d={d} />
          {d.erreur && <div className="erreur">Connexion impossible : {d.erreur}</div>}
          {d.charge && !d.agents.length && <div className="vide grand">Aucun agent pour l'instant. Ouvre une session Claude Code dans VS Code : elle apparaît ici en direct.</div>}
          {d.charge && <Tableau key={`${connexion.code}-${version}`} donnees={d} code={connexion.code} cle={connexion.cle} voirAnciens={voirAnciens} />}
        </>
      )}
      {reglages && <Reglages connexion={connexion} onChange={setConnexion} onFermer={() => setReglages(false)} />}
    </div>
  )
}
