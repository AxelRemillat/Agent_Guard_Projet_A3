// Recharge les données du PC toutes les 3 secondes.
import { useEffect, useState } from 'react'
import { lireCommandes, lireEvenements, lireSessions } from './api.js'
import { age, alertes, etat } from './textes.js'

export function useDonnees(code, cle) {
  const [donnees, setDonnees] = useState({ agents: [], alertes: [], commandes: [], pcVu: 1e9, charge: false })
  const [erreur, setErreur] = useState(null)

  useEffect(() => {
    if (!code) return undefined
    let actif = true
    async function charger() {
      try {
        const [sessions, evts, commandes] = await Promise.all([
          lireSessions(code), lireEvenements(code), cle ? lireCommandes(code, cle).catch(() => []) : [],
        ])
        if (!actif) return
        const pc = sessions.find((s) => s.session === '_pc')
        const agents = sessions.filter((s) => s.session !== '_pc').map((s) => {
          const f = { ...s.donnees, pause: s.pause, pilote: s.pilote, id: s.session }
          const siens = evts.filter((e) => e.session === s.session)
          const installs = siens.filter((e) => e.analyse)
          return {
            ...f, etat: etat(f), evts: siens,
            nom: f.titre || f.dernier_message || 'Nouvel agent',
            verifies: installs.length,
            bloques: installs.filter((e) => e.analyse.decision === 'deny').length,
            messages: commandes.filter((c) => c.type === 'message' && c.session === s.session),
          }
        })
        agents.sort((a, b) => (a.etat === 'fermee') - (b.etat === 'fermee') || age(a.ts) - age(b.ts))
        setDonnees({ agents, alertes: alertes(evts), commandes, pcVu: age(pc?.donnees?.ts), charge: true })
        setErreur(null)
      } catch (e) {
        if (actif) setErreur(e.message)
      }
    }
    charger()
    const minuteur = setInterval(charger, 3000)
    return () => { actif = false; clearInterval(minuteur) }
  }, [code, cle])

  return { ...donnees, erreur }
}
