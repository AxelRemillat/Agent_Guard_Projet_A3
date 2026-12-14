// Espace de travail : une grande grille où l'on place librement les fenêtres d'agents
// (déplacer par la barre de titre, agrandir par le coin). Les fenêtres s'aimantent sur la grille
// et restent là où on les pose. La disposition est gardée dans le navigateur.
import { useEffect, useMemo, useRef, useState } from 'react'
import GridLayout from 'react-grid-layout'
import FenetreAgent from './FenetreAgent.jsx'
import Icone from './Icones.jsx'

const COLS = 24
const LIGNE = 26 // hauteur d'une case
const MARGE = 2 // espace entre deux cases (le cadre de saisie de chaque fenêtre fait le reste)
const MOBILE = 700

function lire(cle, defaut) {
  try { return JSON.parse(localStorage.getItem(cle)) ?? defaut } catch { return defaut }
}
function garder(cle, valeur) {
  try { localStorage.setItem(cle, JSON.stringify(valeur)) } catch { /* navigation privée */ }
}

export default function Tableau({ agents, code, cle }) {
  const cleDispo = `ag_espace_${code}`
  const cleMasques = `ag_masques_${code}`
  const [disposition, setDisposition] = useState(() => lire(cleDispo, []))
  const [masques, setMasques] = useState(() => lire(cleMasques, []))
  const [largeur, setLargeur] = useState(0)
  const zone = useRef(null)
  const mobile = largeur > 0 && largeur < MOBILE
  const ids = agents.map((a) => a.id).filter((id) => !masques.includes(id))

  useEffect(() => { // la grille suit la largeur de l'écran
    const obs = new ResizeObserver(([e]) => setLargeur(Math.floor(e.contentRect.width)))
    if (zone.current) obs.observe(zone.current)
    return () => obs.disconnect()
  }, [])

  const layout = useMemo(() => {
    if (mobile) return ids.map((id, i) => ({ i: id, x: 0, y: i * 14, w: COLS, h: 14 }))
    const connues = Object.fromEntries(disposition.map((l) => [l.i, l]))
    const premiere = disposition.length === 0
    return ids.map((id, i) => connues[id] || {
      i: id, w: 8, h: 17, minW: 5, minH: 10,
      x: premiere ? (i % 3) * 8 : 0, y: premiere ? Math.floor(i / 3) * 17 : Infinity,
    })
  }, [ids.join('|'), disposition, mobile]) // eslint-disable-line react-hooks/exhaustive-deps

  const changerMasques = (m) => { setMasques(m); garder(cleMasques, m) }
  const cachees = agents.filter((a) => masques.includes(a.id))
  const pas = largeur ? (largeur - MARGE * (COLS + 1)) / COLS + MARGE : 0
  const lignesUtilisees = Math.max(0, ...layout.map((l) => (Number.isFinite(l.y) ? l.y + l.h : 0)))

  return (
    <div className="espace-bloc">
      {cachees.length > 0 && (
        <div className="cachees">Masqués
          {cachees.map((a) => (
            <button key={a.id} className="puce" onClick={() => changerMasques(masques.filter((x) => x !== a.id))}>
              <Icone nom="plus" taille={11} />{a.nom.slice(0, 30)}
            </button>
          ))}
        </div>
      )}
      <div ref={zone} className={`espace ${mobile ? 'mobile' : ''}`} style={{
        '--pas-x': `${pas}px`, '--pas-y': `${LIGNE + MARGE}px`, '--marge': `${MARGE / 2}px`,
        minHeight: `max(calc(100vh - 120px), ${(lignesUtilisees + 8) * (LIGNE + MARGE)}px)`,
      }}>
        {largeur > 0 && (
          <GridLayout layout={layout} cols={COLS} rowHeight={LIGNE} width={largeur} margin={[MARGE, MARGE]}
            compactType={mobile ? 'vertical' : null} preventCollision={false} isDraggable={!mobile} isResizable={!mobile}
            resizeHandles={['se', 'sw', 'ne', 'nw']} draggableHandle=".cadre" draggableCancel=".corps,button,input,textarea,a,label"
            onLayoutChange={(l) => { if (!mobile) { setDisposition(l); garder(cleDispo, l) } }}>
            {ids.map((id) => (
              <div key={id}>
                <FenetreAgent a={agents.find((a) => a.id === id)} code={code} cle={cle} onFermer={() => changerMasques([...masques, id])} />
              </div>
            ))}
          </GridLayout>
        )}
      </div>
    </div>
  )
}

export function reinitialiser(code) {
  try { localStorage.removeItem(`ag_espace_${code}`); localStorage.removeItem(`ag_masques_${code}`) } catch { /* */ }
}
