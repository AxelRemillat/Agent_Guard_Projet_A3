// Fenêtre d'un agent : état, activité en direct, et zone pour lui écrire.
import { useEffect, useRef, useState } from 'react'
import { envoyer, regler } from './api.js'
import { ETATS, actionEnClair, age, depuis } from './textes.js'

const VSCODE = 'vscode://anthropic.claude-code/open'

function Ligne({ e }) {
  const h = <span className="h">{(e.heure || '').slice(0, 5)}</span>
  if (e.type === 'message') return <div className="l moi">{h}<div><b>Toi</b> · {e.texte}</div></div>
  if (e.type === 'reponse') return <div className="l ia">{h}<div><b>Claude</b> · {e.texte}</div></div>
  if (e.type === 'fichier') {
    return <div className="l">{h}<div>✏️ {e.action === 'création' ? 'a créé' : 'a modifié'} <code>{(e.fichier || '').split('/').pop()}</code></div></div>
  }
  if (e.analyse) {
    const [ico, mot] = { allow: ['✅', 'autorisée'], ask: ['⚠️', 'à valider'], deny: ['⛔', 'bloquée'] }[e.analyse.decision]
    return <div className="l">{h}<div>{ico} Installation de <b>{e.analyse.paquets.map((p) => p.package).join(', ')}</b> {mot}</div></div>
  }
  return <div className="l">{h}<div>▶️ <code>{(e.commande || '').slice(0, 90)}</code></div></div>
}

function maintenant(a) {
  if (a.etat === 'attend') return a.notification || 'Il attend ta validation dans VS Code'
  if (a.etat === 'travaille') return actionEnClair(a.derniere_action)
  if (a.etat === 'pilote') return 'Piloté depuis AgentGuard : écris-lui ci-dessous'
  return a.derniere_reponse || `Dernière activité ${depuis(age(a.ts))}`
}

export default function FenetreAgent({ a, code, cle, onFermer }) {
  const [texte, setTexte] = useState('')
  const [envoi, setEnvoi] = useState(null)
  const fil = useRef(null)
  const [libelle, couleur] = ETATS[a.etat]
  const enAttente = a.messages.filter((m) => m.statut === 'en_attente')

  useEffect(() => { fil.current?.scrollTo({ top: fil.current.scrollHeight }) }, [a.evts.length])

  async function action(f) {
    try { setEnvoi(null); await f() } catch (e) { setEnvoi(`Erreur : ${e.message}`) }
  }
  const envoyerTexte = () => texte.trim() && action(async () => {
    await envoyer(code, cle, a.id, 'message', texte.trim())
    setTexte('')
    setEnvoi(a.etat === 'travaille' ? 'Envoyé : il le recevra à la fin de son tour en cours.' : 'Envoyé : il le reçoit dans quelques secondes.')
  })

  return (
    <div className="fenetre">
      <div className="barre">
        <span className="point" style={{ background: couleur }} />
        <span className="nom" title={a.nom}>{a.nom}</span>
        <span className="etat">{libelle}</span>
        <button className="icone" onMouseDown={(e) => e.stopPropagation()} onClick={onFermer} title="Masquer">×</button>
      </div>
      <div className="sous">📁 {a.projet || '?'} · {depuis(age(a.ts))}
        {a.bloques > 0 && <span className="rouge"> · 🛡️ {a.bloques} installation(s) bloquée(s)</span>}
      </div>
      <div className="maintenant">{maintenant(a)}</div>
      <div className="fil" ref={fil}>
        {a.evts.slice(-60).map((e, i) => <Ligne key={i} e={e} />)}
        {enAttente.map((m) => <div key={m.id} className="l attente"><span className="h">⏳</span><div>{m.contenu}</div></div>)}
        {!a.evts.length && !enAttente.length && <div className="vide">L'activité s'affiche ici en direct.</div>}
      </div>
      {cle ? (
        <div className="pied">
          <textarea value={texte} rows={2} placeholder={`Écrire à ${a.nom.slice(0, 30)}…`}
            onChange={(e) => setTexte(e.target.value)}
            onKeyDown={(e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); envoyerTexte() } }} />
          <div className="actions">
            <label className="interrupteur" title="L'agent attend tes messages entre deux tours (jusqu'à 55 min)">
              <input type="checkbox" checked={!!a.pilote} onChange={() => action(() => regler(code, cle, a.id, { pilote: !a.pilote }))} />
              Piloter
            </label>
            <button onClick={() => action(() => regler(code, cle, a.id, { pause: !a.pause }))}>{a.pause ? '▶ Reprendre' : '⏸ Pause'}</button>
            {a.etat === 'fermee' && <a className="bouton" href={`${VSCODE}?session=${encodeURIComponent(a.id)}`}>Rouvrir</a>}
            <button className="principal" onClick={envoyerTexte} disabled={!texte.trim()}>Envoyer</button>
          </div>
          {envoi && <div className="info">{envoi}</div>}
        </div>
      ) : <div className="pied info">Ajoute ta clé de pilotage (Réglages) pour écrire à cet agent.</div>}
    </div>
  )
}
