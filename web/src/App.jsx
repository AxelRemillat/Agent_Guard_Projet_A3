// Page unique : barre du haut, zone fixe (alertes + vérification), puis le tableau des agents.
import { useEffect, useState } from 'react'
import { changerMode } from './api.js'
import DemoEnLigne from './DemoEnLigne.jsx'
import Icone from './Icones.jsx'
import { Alertes, Verifier } from './Panneaux.jsx'
import Reglages, { lireConnexion } from './Reglages.jsx'
import Tableau, { reinitialiser } from './Tableau.jsx'
import { useDonnees } from './useDonnees.js'

const VSCODE = 'vscode://anthropic.claude-code/open'

function themeInitial() {
  try { return localStorage.getItem('ag_theme') || (matchMedia('(prefers-color-scheme: dark)').matches ? 'sombre' : 'clair') } catch { return 'sombre' }
}

function Resume({ d }) {
  const attente = d.agents.filter((a) => a.etat === 'attend').length
  const travail = d.agents.filter((a) => ['travaille', 'attend'].includes(a.etat)).length
  const bloques = d.alertes.filter((p) => p.decision === 'deny' && (Date.now() - Date.parse(p.ts)) / 1000 < 86400).length
  const [titre, c] = attente ? [`${attente} agent${attente > 1 ? 's attendent' : ' attend'} ta réponse dans VS Code`, 'var(--orange)']
    : bloques ? [`${bloques} installation${bloques > 1 ? 's dangereuses bloquées' : ' dangereuse bloquée'} aujourd'hui`, 'var(--rouge)']
      : ['Tout va bien', 'var(--vert)']
  const pc = d.pcVu < 120
  return (
    <div className="resume">
      <span className="point" style={{ background: c }} />
      <span className="titre">{titre}</span>
      <span className="sep" />
      <span className="gris"><span className="point petit" style={{ background: pc ? 'var(--vert)' : 'var(--rouge)' }} />{pc ? 'PC connecté' : 'PC hors ligne'}</span>
      <span className="gris">{travail} agent{travail > 1 ? 's' : ''} au travail</span>
    </div>
  )
}

export default function App() {
  const [connexion, setConnexion] = useState(lireConnexion)
  const [reglages, setReglages] = useState(false)
  const [voirAnciens, setVoirAnciens] = useState(false)
  const [version, setVersion] = useState(0)
  const [theme, setTheme] = useState(themeInitial)
  const [demoEnLigne, setDemoEnLigne] = useState(() => new URLSearchParams(window.location.search).has('demo'))
  const d = useDonnees(connexion.code, connexion.cle)
  const agents = d.agents.filter((a) => voirAnciens || a.etat !== 'fermee')

  useEffect(() => {
    document.documentElement.dataset.theme = theme
    try { localStorage.setItem('ag_theme', theme) } catch { /* */ }
  }, [theme])

  return (
    <>
      <header>
        <div className="logo"><span className="carre"><Icone nom="bouclier" taille={14} /></span>AgentGuard</div>
        {connexion.code && <Resume d={d} />}
        <div className="outils">
          {connexion.code && connexion.cle && (
            <label className={`interrupteur demo ${d.demo ? 'actif' : ''}`}
              title="Limite AgentGuard au périmètre présenté à l'oral : paquets Python (pip) et JavaScript (npm), entonnoir + scoring">
              <input type="checkbox" checked={d.demo} onChange={() => changerMode(connexion.code, connexion.cle, !d.demo)} />
              Mode démo{d.demo ? ' · Python + JavaScript' : ''}
            </label>
          )}
          <button className="icone" title={theme === 'sombre' ? 'Thème clair' : 'Thème sombre'}
            onClick={() => setTheme(theme === 'sombre' ? 'clair' : 'sombre')}><Icone nom={theme === 'sombre' ? 'soleil' : 'lune'} /></button>
          <button className="icone" title="Réglages" onClick={() => setReglages(true)}><Icone nom="reglages" /></button>
          <a className="bouton principal" href={VSCODE}><Icone nom="plus" taille={13} />Nouvel agent</a>
        </div>
      </header>

      <main>
        {demoEnLigne ? (
          <DemoEnLigne onQuitter={() => { setDemoEnLigne(false); window.history.replaceState(null, '', window.location.pathname) }} />
        ) : !connexion.code ? (
          <div className="accueil">
            <h1>Bienvenue sur AgentGuard</h1>
            <p className="gris">AgentGuard surveille ce que tes agents Claude Code installent et bloque les paquets dangereux avant qu'ils arrivent sur ton PC.</p>
            <div className="essai">
              <div><b>Pas de Claude Code sous la main ?</b><br /><span className="gris">Regarde AgentGuard contrôler un agent de démo en direct, sans rien installer.</span></div>
              <button className="principal" onClick={() => setDemoEnLigne(true)}><Icone nom="lecture" taille={12} />Essayer avec un agent de démo</button>
            </div>
            <p style={{ margin: '18px 0 4px', fontWeight: 600 }}>Brancher AgentGuard sur tes propres agents</p>
            <ol>
              <li>Télécharge AgentGuard : <code>git clone https://github.com/AxelRemillat/Agent_Guard_Projet_A3</code></li>
              <li>Lance <code>python installer.py</code> : cette page s'ouvre toute seule, reliée à ton PC.</li>
              <li>Ou entre ton code et ta clé dans les <a href="#" onClick={(e) => { e.preventDefault(); setReglages(true) }}>réglages</a>.</li>
            </ol>
          </div>
        ) : (
          <>
            {d.erreur && <div className="erreur">Connexion impossible : {d.erreur}</div>}
            <div className="zone-fixe">
              <Alertes alertes={d.alertes} demo={d.demo} />
              <Verifier code={connexion.code} cle={connexion.cle} commandes={d.commandes} pcEnLigne={d.pcVu < 120} demo={d.demo} />
            </div>
            <div className="entete-agents">
              <h2>Espace de travail <span className="compteur">{agents.length} agent{agents.length > 1 ? 's' : ''}</span></h2>
              <span className="gris aide">Attrape une fenêtre par son contour ou sa barre pour la déplacer, par un coin pour l'agrandir.</span>
              <label className="interrupteur"><input type="checkbox" checked={voirAnciens} onChange={() => setVoirAnciens(!voirAnciens)} />Anciens agents</label>
              <button className="discret" onClick={() => { reinitialiser(connexion.code); setVersion(version + 1) }}><Icone nom="grille" taille={12} />Réorganiser</button>
            </div>
            {d.charge && !agents.length && <div className="vide grand">Aucun agent pour l'instant. Ouvre une session Claude Code dans VS Code : elle apparaît ici en direct.</div>}
            {d.charge && <Tableau key={`${connexion.code}-${version}`} agents={agents} code={connexion.code} cle={connexion.cle} />}
          </>
        )}
      </main>
      {reglages && <Reglages connexion={connexion} onChange={setConnexion} onFermer={() => setReglages(false)} />}
    </>
  )
}
