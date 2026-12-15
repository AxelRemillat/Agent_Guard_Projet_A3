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

// ---------- placement : échange de place et pas de chevauchement ----------
const recouvre = (a, b) => a.i !== b.i && a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h
const surface = (a, b) => Math.max(0, Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x)) * Math.max(0, Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y))

// Les fenêtres posées en premier gardent leur place ; une fenêtre qui en recouvre une autre
// descend juste en dessous (le moins loin possible), sans faire fuir les autres.
function ranger(layout, prioritaires) {
  const ordre = [...layout].sort((a, b) => (prioritaires.includes(b.i) - prioritaires.includes(a.i)) || a.y - b.y || a.x - b.x)
  const poses = []
  for (const item of ordre) {
    const l = { ...item }
    let gene = poses.find((p) => recouvre(l, p))
    while (gene) { l.y = gene.y + gene.h; gene = poses.find((p) => recouvre(l, p)) }
    poses.push(l)
  }
  return poses
}

// Lâchée sur une autre fenêtre, la fenêtre prend sa place et l'autre prend l'ancienne place de la première.
function echanger(avant, apres, deplacee) {
  const ancienne = avant.find((l) => l.i === deplacee.i)
  const cible = avant.filter((l) => l.i !== deplacee.i)
    .map((l) => [l, surface(l, deplacee)]).filter(([, s]) => s > 0).sort((a, b) => b[1] - a[1])[0]?.[0]
  const nouveau = apres.map((l) => {
    if (cible && l.i === deplacee.i) return { ...l, x: cible.x, y: cible.y }
    if (cible && l.i === cible.i) return { ...l, x: ancienne.x, y: ancienne.y }
    const a = avant.find((x) => x.i === l.i)
    return a && l.i !== deplacee.i ? { ...l, x: a.x, y: a.y } : l
  })
  return ranger(nouveau, cible ? [deplacee.i, cible.i] : [deplacee.i])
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
    let bas = Math.max(0, ...disposition.filter((l) => ids.includes(l.i)).map((l) => l.y + l.h))
    return ids.map((id, i) => connues[id] || {
      i: id, w: 8, h: 17, minW: 5, minH: 10,
      x: premiere ? (i % 3) * 8 : 0, y: premiere ? Math.floor(i / 3) * 17 : (bas += 17) - 17,
    })
  }, [ids.join('|'), disposition, mobile]) // eslint-disable-line react-hooks/exhaustive-deps

  const enregistrer = (l) => {
    const propre = l.map(({ i, x, y, w, h, minW, minH }) => ({ i, x, y, w, h, minW, minH }))
    setDisposition(propre)
    garder(cleDispo, propre)
  }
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
            compactType={mobile ? 'vertical' : null} allowOverlap={!mobile} isDraggable={!mobile} isResizable={!mobile}
            resizeHandles={['se', 'sw', 'ne', 'nw']} draggableHandle=".cadre" draggableCancel=".corps,button,input,textarea,a,label"
            onDragStop={(apres, _, deplacee) => enregistrer(echanger(layout, apres, deplacee))}
            onResizeStop={(apres, _, agrandie) => enregistrer(ranger(apres, [agrandie.i]))}>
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
