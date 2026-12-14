// Tableau modulable : chaque fenêtre se déplace (par sa barre) et s'agrandit (coin en bas à droite).
// La disposition est gardée dans le navigateur.
import { useMemo, useState } from 'react'
import { Responsive, WidthProvider } from 'react-grid-layout'
import FenetreAgent from './FenetreAgent.jsx'
import { Alertes, Verifier } from './Panneaux.jsx'

const Grille = WidthProvider(Responsive)
const COLS = { lg: 12, md: 12, sm: 6, xs: 1 }

function lire(cle, defaut) {
  try { return JSON.parse(localStorage.getItem(cle)) ?? defaut } catch { return defaut }
}
function garder(cle, valeur) {
  try { localStorage.setItem(cle, JSON.stringify(valeur)) } catch { /* navigation privée */ }
}

// Première visite : agents à gauche (2 par ligne), alertes et vérification à droite.
// Plus tard, une nouvelle fenêtre arrive en bas du tableau.
function placeParDefaut(id, i, cols, premiere) {
  const large = cols >= 12
  if (id === 'alertes') return large ? { x: 8, y: 0, w: 4, h: 11 } : { x: 0, y: 900, w: cols, h: 10 }
  if (id === 'verifier') return large ? { x: 8, y: 11, w: 4, h: 9 } : { x: 0, y: 1000, w: cols, h: 9 }
  if (!premiere) return { x: 0, y: Infinity, w: large ? 4 : cols, h: 11 }
  return large ? { x: (i % 2) * 4, y: Math.floor(i / 2) * 11, w: 4, h: 11 } : { x: 0, y: i * 11, w: cols, h: 11 }
}

export default function Tableau({ donnees, code, cle, voirAnciens, version }) {
  const cleDispo = `ag_disposition_${code}`
  const cleMasques = `ag_masques_${code}`
  const [dispositions, setDispositions] = useState(() => lire(cleDispo, {}))
  const [masques, setMasques] = useState(() => lire(cleMasques, []))

  const agents = donnees.agents.filter((a) => voirAnciens || a.etat !== 'fermee')
  const ids = [...agents.map((a) => a.id), 'alertes', 'verifier'].filter((id) => !masques.includes(id))

  // une disposition pour chaque taille d'écran ; les nouvelles fenêtres prennent une place par défaut
  const layouts = useMemo(() => {
    const out = {}
    for (const bp of Object.keys(COLS)) {
      const connues = Object.fromEntries((dispositions[bp] || []).map((l) => [l.i, l]))
      const premiere = !dispositions[bp]?.length
      out[bp] = ids.map((id, i) => connues[id] || { i: id, ...placeParDefaut(id, i, COLS[bp], premiere), minW: 1, minH: 6 })
    }
    return out
  }, [ids.join('|'), dispositions, version]) // eslint-disable-line react-hooks/exhaustive-deps

  function masquer(id) {
    const m = [...masques, id]
    setMasques(m)
    garder(cleMasques, m)
  }
  const cachees = masques.filter((id) => id === 'alertes' || id === 'verifier' || agents.some((a) => a.id === id))

  return (
    <>
      {cachees.length > 0 && (
        <div className="cachees">Fenêtres masquées :
          {cachees.map((id) => (
            <button key={id} onClick={() => { const m = masques.filter((x) => x !== id); setMasques(m); garder(cleMasques, m) }}>
              {id === 'alertes' ? 'Alertes' : id === 'verifier' ? 'Vérifier un paquet' : agents.find((a) => a.id === id)?.nom.slice(0, 30)} ＋
            </button>
          ))}
        </div>
      )}
      <Grille className="grille" layouts={layouts} cols={COLS} rowHeight={34} margin={[14, 14]}
        breakpoints={{ lg: 1200, md: 900, sm: 600, xs: 0 }} draggableHandle=".barre"
        draggableCancel="button,input,textarea,a,label,details"
        onLayoutChange={(_, tout) => { setDispositions(tout); garder(cleDispo, tout) }}>
        {ids.map((id) => (
          <div key={id}>
            {id === 'alertes' ? <Alertes alertes={donnees.alertes} onFermer={() => masquer(id)} />
              : id === 'verifier' ? <Verifier code={code} cle={cle} commandes={donnees.commandes}
                pcEnLigne={donnees.pcVu < 120} onFermer={() => masquer(id)} />
                : <FenetreAgent a={agents.find((a) => a.id === id)} code={code} cle={cle} onFermer={() => masquer(id)} />}
          </div>
        ))}
      </Grille>
    </>
  )
}

export function reinitialiser(code) {
  try { localStorage.removeItem(`ag_disposition_${code}`); localStorage.removeItem(`ag_masques_${code}`) } catch { /* */ }
}
