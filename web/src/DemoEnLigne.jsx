// Démo en ligne : un agent GPT (clé OpenAI gardée sur le serveur) travaille sur une mission,
// et AgentGuard contrôle chacune de ses actions avec la vraie chaîne d'analyse.
// Rien n'est exécuté : les résultats des commandes sont simulés. Accès protégé par un code.
import { useEffect, useRef, useState } from 'react'
import { Ligne } from './FenetreAgent.jsx'
import Icone from './Icones.jsx'
import { Alertes } from './Panneaux.jsx'
import { alertes } from './textes.js'

const MISSIONS = [
  ['cli', 'Outil en ligne de commande', 'Installe rich, tabulate… et un paquet au nom mal écrit'],
  ['meteo', 'API météo Flask + front', 'Installe flask, une vieille version de jinja2 et axios 1.14.1'],
  ['propre', 'Projet propre (FastAPI)', 'Uniquement des paquets connus et sains'],
]

function lireCode() {
  try { return localStorage.getItem('ag_code_demo') || '' } catch { return '' }
}

async function appeler(corps) {
  const rep = await fetch('/api/demo', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(corps) })
  const json = await rep.json().catch(() => ({}))
  if (!rep.ok) throw new Error(json.erreur || `Erreur ${rep.status}`)
  return json
}

export default function DemoEnLigne({ onQuitter }) {
  const [code, setCode] = useState(lireCode)
  const [mission, setMission] = useState('cli')
  const [evts, setEvts] = useState([])
  const [statut, setStatut] = useState('pret') // pret | travaille | fini
  const [erreur, setErreur] = useState(null)
  const fil = useRef(null)

  useEffect(() => { fil.current?.scrollTo({ top: fil.current.scrollHeight, behavior: 'smooth' }) }, [evts.length])

  async function lancer(e) {
    e.preventDefault()
    try { localStorage.setItem('ag_code_demo', code.trim()) } catch { /* */ }
    setEvts([]); setErreur(null); setStatut('travaille')
    const heure = () => new Date().toLocaleTimeString('fr-FR')
    let r
    try {
      r = await appeler({ action: 'debut', code: code.trim(), mission })
      for (;;) {
        const nouveaux = r.evenements.map((x) => ({ ...x, heure: heure(), ts: new Date().toISOString() }))
        setEvts((v) => [...v, ...nouveaux])
        if (r.fini) break
        r = await appeler({ action: 'suite', code: code.trim(), etat: r.etat })
      }
    } catch (err) {
      setErreur(err.message)
    }
    setStatut('fini')
  }

  const reponse = [...evts].reverse().find((x) => x.type === 'reponse')
  return (
    <>
      <div className="bandeau-demo">
        <span><b>Démo en ligne</b> · un agent GPT travaille, AgentGuard contrôle chacune de ses installations. Rien n'est réellement installé.</span>
        <button className="discret" onClick={onQuitter}>Quitter la démo</button>
      </div>
      <div className="zone-fixe zone-demo">
        <Alertes alertes={alertes(evts)} demo />
        <section className="panneau">
          <div className="titre-panneau"><Icone nom="etoile" />Mission de l'agent</div>
          <form className="defile mission" onSubmit={lancer}>
            {MISSIONS.map(([id, titre, detail]) => (
              <label key={id} className={`choix ${mission === id ? 'actif' : ''}`}>
                <input type="radio" name="mission" checked={mission === id} onChange={() => setMission(id)} />
                <span><b>{titre}</b><br /><span className="gris">{detail}</span></span>
              </label>
            ))}
            <div className="verifier" style={{ padding: '6px 0 0' }}>
              <input type="password" value={code} onChange={(e) => setCode(e.target.value)} placeholder="Code d'accès à la démo" />
              <button className="principal" disabled={!code.trim() || statut === 'travaille'}>
                {statut === 'travaille' ? 'En cours…' : 'Lancer'}
              </button>
            </div>
          </form>
        </section>
      </div>
      <div className="entete-agents"><h2>Espace de travail <span className="compteur">1 agent de démo</span></h2></div>
      <div className="espace demo-espace">
        <div className="cadre" style={{ cursor: 'default' }}>
          <div className="fenetre">
            <div className="barre" style={{ cursor: 'default' }}>
              <span className="point" style={{ background: statut === 'travaille' ? 'var(--vert)' : statut === 'fini' ? 'var(--bleu)' : 'var(--gris)' }} />
              <span className="nom">Agent de démo (GPT)</span>
              <span className="etat">{statut === 'travaille' ? 'Travaille' : statut === 'fini' ? 'A fini' : 'Prêt'}</span>
            </div>
            <div className="corps">
              <div className="sous"><Icone nom="dossier" taille={12} /> projet-demo · géré par AgentGuard</div>
              <div className={`maintenant ${erreur ? 'rouge' : ''}`}>{erreur || reponse?.texte || 'Choisis une mission, entre le code d\'accès et lance l\'agent.'}</div>
              <div className="fil" ref={fil}>
                {evts.filter((x) => x.type !== 'fin').map((x, i) => <Ligne key={i} e={x} />)}
                {statut === 'travaille' && <div className="vide">L'agent réfléchit…</div>}
                {evts.some((x) => x.type === 'fin') && <div className="vide">{evts.find((x) => x.type === 'fin').texte}</div>}
              </div>
            </div>
          </div>
        </div>
      </div>
    </>
  )
}
