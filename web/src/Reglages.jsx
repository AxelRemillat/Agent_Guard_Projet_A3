// Connexion au PC : code de l'appareil (lecture) + clé de pilotage (envoyer des ordres).
// Le lien ouvert par l'installation contient #code=…&cle=… : jamais envoyé au serveur, gardé dans ce navigateur.
import { useState } from 'react'
import { verifierCle } from './api.js'

const CLE_STOCKAGE = 'ag_connexion'

export function lireConnexion() {
  const h = new URLSearchParams(window.location.hash.slice(1))
  if (h.get('code')) {
    const c = { code: h.get('code'), cle: h.get('cle') || '' }
    try { localStorage.setItem(CLE_STOCKAGE, JSON.stringify(c)) } catch { /* */ }
    window.history.replaceState(null, '', window.location.pathname) // on retire la clé de l'adresse
    return c
  }
  try { return JSON.parse(localStorage.getItem(CLE_STOCKAGE)) || { code: '', cle: '' } } catch { return { code: '', cle: '' } }
}

export default function Reglages({ connexion, onChange, onFermer }) {
  const [code, setCode] = useState(connexion.code)
  const [cle, setCle] = useState(connexion.cle)
  const [message, setMessage] = useState(null)

  async function valider(e) {
    e.preventDefault()
    const c = { code: code.trim(), cle: cle.trim() }
    if (c.cle && !(await verifierCle(c.code, c.cle).catch(() => false))) {
      setMessage('Cette clé ne correspond pas à ce PC.')
      return
    }
    try { localStorage.setItem(CLE_STOCKAGE, JSON.stringify(c)) } catch { /* */ }
    onChange(c)
    onFermer()
  }

  return (
    <div className="voile" onClick={onFermer}>
      <form className="modale" onClick={(e) => e.stopPropagation()} onSubmit={valider}>
        <h2>Réglages</h2>
        <label>Code de ton PC<input value={code} onChange={(e) => setCode(e.target.value)} placeholder="AG-1A2B3C4D" /></label>
        <label>Clé de pilotage <span className="gris">(pour écrire aux agents, les mettre en pause, vérifier un paquet)</span>
          <input type="password" value={cle} onChange={(e) => setCle(e.target.value)} placeholder="affichée à l'installation" />
        </label>
        <p className="gris">Code et clé sont dans le fichier <code>.agentguard\config.json</code> de ton dossier utilisateur.
          Ils restent dans ce navigateur.</p>
        {message && <div className="erreur">{message}</div>}
        <div className="actions">
          <button type="button" onClick={() => { localStorage.removeItem(CLE_STOCKAGE); onChange({ code: '', cle: '' }); onFermer() }}>Se déconnecter</button>
          <button className="principal">Enregistrer</button>
        </div>
      </form>
    </div>
  )
}
