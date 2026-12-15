// Accès à Supabase : uniquement des fonctions agentguard_* (rien d'autre n'est exposé).
const URL = import.meta.env.VITE_SUPABASE_URL
const CLE_PUBLIQUE = import.meta.env.VITE_SUPABASE_CLE

async function rpc(fonction, corps) {
  const rep = await fetch(`${URL}/rest/v1/rpc/${fonction}`, {
    method: 'POST',
    headers: { apikey: CLE_PUBLIQUE, Authorization: `Bearer ${CLE_PUBLIQUE}`, 'Content-Type': 'application/json' },
    body: JSON.stringify(corps),
  })
  const texte = await rep.text()
  const json = texte ? JSON.parse(texte) : null
  if (!rep.ok) throw new Error(json?.message || `Erreur ${rep.status}`)
  return json
}

export const lireSessions = (code) => rpc('agentguard_sessions', { p_code: code })
export const lireEvenements = (code) =>
  rpc('agentguard_lire', { p_code: code }).then((l) => l.map((x) => x.donnees))
export const lireCommandes = (code, cle) => rpc('agentguard_commandes', { p_code: code, p_cle: cle })
export const verifierCle = (code, cle) => rpc('agentguard_verifier_cle', { p_code: code, p_cle: cle })

export const envoyer = (code, cle, session, type, contenu) =>
  rpc('agentguard_commander', { p_code: code, p_cle: cle, p_session: session, p_type: type, p_contenu: contenu })
export const annuler = (code, cle, id) => rpc('agentguard_annuler', { p_code: code, p_cle: cle, p_id: id })
export const regler = (code, cle, session, { pause = null, pilote = null }) =>
  rpc('agentguard_reglage', { p_code: code, p_cle: cle, p_session: session, p_pause: pause, p_pilote: pilote })
export const lirePC = (code) => rpc('agentguard_pc', { p_code: code })
export const changerMode = (code, cle, demo) => rpc('agentguard_mode', { p_code: code, p_cle: cle, p_demo: demo })
