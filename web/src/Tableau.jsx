// Tableau modulable des agents : chaque fenêtre se déplace (par sa barre) et s'agrandit (coin en bas à droite).
// La disposition est gardée dans le navigateur.
import { useMemo, useState } from 'react'
import { Responsive, WidthProvider } from 'react-grid-layout'
import FenetreAgent from './FenetreAgent.jsx'
import Icone from './Icones.jsx'

const Grille = WidthProvider(Responsive)
const COLS = { lg: 12, md: 12, sm: 6, xs: 1 }

function lire(cle, defaut) {
  try { return JSON.parse(localStorage.getItem(cle)) ?? defaut } catch { return defaut }
}
function garder(cle, valeur) {
  try { localStorage.setItem(cle, JSON.stringify(valeur)) } catch { /* navigation privée */ }
}

// Première visite : 3 agents par ligne (2 sur écran moyen, 1 sur téléphone). Ensuite, les nouveaux arrivent en bas.
function placeParDefaut(i, cols, premiere) {
  const w = cols >= 12 ? 4 : cols
  if (!premiere) return { x: 0, y: Infinity, w, h: 12 }
  const parLigne = Math.max(1, Math.floor(cols / w))
  return { x: (i % parLigne) * w, y: Math.floor(i / parLigne) * 12, w, h: 12 }
}

export default function Tableau({ agents, code, cle }) {
  const cleDispo = `ag_disposition_${code}`
  const cleMasques = `ag_masques_${code}`
  const [dispositions, setDispositions] = useState(() => lire(cleDispo, {}))
  const [masques, setMasques] = useState(() => lire(cleMasques, []))
  const ids = agents.map((a) => a.id).filter((id) => !masques.includes(id))

  const layouts = useMemo(() => {
    const out = {}
    for (const bp of Object.keys(COLS)) {
      const connues = Object.fromEntries((dispositions[bp] || []).map((l) => [l.i, l]))
      const premiere = !dispositions[bp]?.length
      out[bp] = ids.map((id, i) => connues[id] || { i: id, ...placeParDefaut(i, COLS[bp], premiere), minW: 1, minH: 7 })
    }
    return out
  }, [ids.join('|'), dispositions]) // eslint-disable-line react-hooks/exhaustive-deps

  const changerMasques = (m) => { setMasques(m); garder(cleMasques, m) }
  const cachees = agents.filter((a) => masques.includes(a.id))

  return (
    <>
      {cachees.length > 0 && (
        <div className="cachees">Masqués
          {cachees.map((a) => (
            <button key={a.id} className="puce" onClick={() => changerMasques(masques.filter((x) => x !== a.id))}>
              <Icone nom="plus" taille={11} />{a.nom.slice(0, 30)}
            </button>
          ))}
        </div>
      )}
      <Grille className="grille" layouts={layouts} cols={COLS} rowHeight={30} margin={[12, 12]}
        breakpoints={{ lg: 1200, md: 900, sm: 600, xs: 0 }} draggableHandle=".barre"
        draggableCancel="button,input,textarea,a,label"
        onLayoutChange={(_, tout) => { setDispositions(tout); garder(cleDispo, tout) }}>
        {ids.map((id) => (
          <div key={id}>
            <FenetreAgent a={agents.find((a) => a.id === id)} code={code} cle={cle} onFermer={() => changerMasques([...masques, id])} />
          </div>
        ))}
      </Grille>
    </>
  )
}

export function reinitialiser(code) {
  try { localStorage.removeItem(`ag_disposition_${code}`); localStorage.removeItem(`ag_masques_${code}`) } catch { /* */ }
}
