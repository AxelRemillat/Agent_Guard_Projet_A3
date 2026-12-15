// Fenêtre d'un agent : état, activité en direct, et zone pour lui écrire.
import { useEffect, useRef, useState } from 'react'
import { envoyer, regler } from './api.js'
import Icone from './Icones.jsx'
import { useDictee } from './useDictee.js'
import { ETATS, actionEnClair, age, depuis } from './textes.js'

const VSCODE = 'vscode://anthropic.claude-code/open'
const INSTALL = { allow: ['valide', 'autorisé', 'var(--vert)'], ask: ['attention', 'à valider', 'var(--orange)'], deny: ['interdit', 'bloqué', 'var(--rouge)'] }

export function Ligne({ e }) {
  const h = <span className="h">{(e.heure || '').slice(0, 5)}</span>
  if (e.type === 'message') return <div className="l moi">{h}<Icone nom="utilisateur" taille={13} /><div>{e.texte}</div></div>
  if (e.type === 'reponse') return <div className="l ia">{h}<Icone nom="etoile" taille={13} /><div>{e.texte}</div></div>
  if (e.type === 'fichier') {
    return <div className="l">{h}<Icone nom="fichier" taille={13} /><div>{e.action === 'création' ? 'Crée' : 'Modifie'} <code>{(e.fichier || '').split('/').pop()}</code></div></div>
  }
  if (e.analyse) {
    const [ico, mot, c] = INSTALL[e.analyse.decision]
    const quoi = e.type === 'telechargement' ? 'Téléchargement depuis' : 'Installation de'
    return <div className="l">{h}<Icone nom={ico} taille={13} style={{ color: c }} /><div>{quoi} <b>{e.analyse.paquets.map((p) => p.package).join(', ')}</b> <span style={{ color: c }}>{mot}</span></div></div>
  }
  return <div className="l">{h}<Icone nom="terminal" taille={13} /><div><code>{(e.commande || '').slice(0, 90)}</code></div></div>
}

function maintenant(a) {
  if (a.etat === 'attend') return a.notification || 'Attend ta validation dans VS Code'
  if (a.etat === 'travaille') return actionEnClair(a.derniere_action)
  if (a.etat === 'pilote') return 'Piloté depuis AgentGuard : écris-lui ci-dessous'
  return a.derniere_reponse || `Dernière activité ${depuis(age(a.ts))}`
}

export default function FenetreAgent({ a, code, cle, onFermer }) {
  const [texte, setTexte] = useState('')
  const [envoi, setEnvoi] = useState(null)
  const fil = useRef(null)
  const dictee = useDictee(setTexte)
  const [libelle, couleur] = ETATS[a.etat]
  const enAttente = a.messages.filter((m) => m.statut === 'en_attente')

  useEffect(() => { fil.current?.scrollTo({ top: fil.current.scrollHeight }) }, [a.evts.length])

  async function action(f) {
    try { setEnvoi(null); await f() } catch (e) { setEnvoi(`Erreur : ${e.message}`) }
  }
  const envoyerTexte = () => texte.trim() && action(async () => {
    if (dictee.ecoute) dictee.basculer()
    await envoyer(code, cle, a.id, 'message', texte.trim())
    setTexte('')
    setEnvoi(a.etat === 'travaille' ? 'Envoyé : il le recevra à la fin de son tour en cours.' : 'Envoyé : il le reçoit dans quelques secondes.')
  })

  return (
    <div className="cadre" title="">
    <div className="fenetre">
      <div className="barre">
        <span className="point" style={{ background: couleur }} />
        <span className="nom" title={a.nom}>{a.nom}</span>
        <span className="etat">{libelle}</span>
        <button className="icone" onMouseDown={(e) => e.stopPropagation()} onClick={onFermer} title="Masquer"><Icone nom="fermer" taille={14} /></button>
      </div>
      <div className="corps">
      <div className="sous"><Icone nom="dossier" taille={12} /> {a.projet || '?'} <span>·</span> {depuis(age(a.ts))}
        {a.bloques > 0 && <span className="rouge"> · {a.bloques} installation{a.bloques > 1 ? 's' : ''} bloquée{a.bloques > 1 ? 's' : ''}</span>}
      </div>
      <div className="maintenant">{maintenant(a)}</div>
      <div className="fil" ref={fil}>
        {a.evts.slice(-60).map((e, i) => <Ligne key={i} e={e} />)}
        {enAttente.map((m) => <div key={m.id} className="l attente"><span className="h"><Icone nom="horloge" taille={12} /></span><div>{m.contenu}</div></div>)}
        {a.messages.filter((m) => m.resultat?.erreur && Date.now() - Date.parse(m.cree_le) < 3600e3).map((m) => (
          <div key={m.id} className="l echec"><span className="h"><Icone nom="attention" taille={12} /></span><div>Non livré : {m.contenu.slice(0, 80)} — {m.resultat.erreur}</div></div>
        ))}
        {!a.evts.length && !enAttente.length && <div className="vide">L'activité s'affiche ici en direct.</div>}
      </div>
      {cle ? (
        <div className="pied">
          <textarea value={texte} rows={2} placeholder={dictee.ecoute ? 'Je t\'écoute…' : `Écrire ou dicter à ${a.nom.slice(0, 30)}…`}
            onChange={(e) => setTexte(e.target.value)}
            onKeyDown={(e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); envoyerTexte() } }} />
          <div className="actions">
            <label className="interrupteur" title="L'agent attend tes messages entre deux tours (jusqu'à 55 min)">
              <input type="checkbox" checked={!!a.pilote} onChange={() => action(() => regler(code, cle, a.id, { pilote: !a.pilote }))} />
              Piloter
            </label>
            <button className="discret" onClick={() => action(() => regler(code, cle, a.id, { pause: !a.pause }))}>
              <Icone nom={a.pause ? 'lecture' : 'pause'} taille={12} />{a.pause ? 'Reprendre' : 'Pause'}
            </button>
            {a.etat === 'fermee' && <a className="bouton discret" href={`${VSCODE}?session=${encodeURIComponent(a.id)}`}>Rouvrir</a>}
            {dictee.disponible && (
              <button className={`icone micro ${dictee.ecoute ? 'actif' : ''}`} onClick={dictee.basculer}
                title={dictee.ecoute ? 'Arrêter la dictée' : 'Parler à l\'agent'}><Icone nom="micro" taille={14} /></button>
            )}
            <button className="principal" onClick={envoyerTexte} disabled={!texte.trim()}><Icone nom="envoyer" taille={12} />Envoyer</button>
          </div>
          {envoi && <div className="info">{envoi}</div>}
        </div>
      ) : <div className="pied info">Ajoute ta clé de pilotage dans les réglages pour écrire à cet agent.</div>}
      </div>
    </div>
    </div>
  )
}
