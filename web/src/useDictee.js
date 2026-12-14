// Dictée vocale du navigateur (Chrome / Edge) : gratuit, sans clé, en français.
import { useEffect, useRef, useState } from 'react'

const Reconnaissance = typeof window !== 'undefined' && (window.SpeechRecognition || window.webkitSpeechRecognition)

export function useDictee(onTexte) {
  const [ecoute, setEcoute] = useState(false)
  const rec = useRef(null)
  const rappel = useRef(onTexte)
  rappel.current = onTexte

  useEffect(() => () => rec.current?.abort(), [])

  function basculer() {
    if (!Reconnaissance) return
    if (ecoute) { rec.current?.stop(); return }
    const r = new Reconnaissance()
    r.lang = 'fr-FR'
    r.continuous = true
    r.interimResults = true
    let base = null
    r.onresult = (e) => {
      let final = '', provisoire = ''
      for (let i = 0; i < e.results.length; i++) {
        const t = e.results[i][0].transcript
        if (e.results[i].isFinal) final += t
        else provisoire += t
      }
      rappel.current((avant) => {
        if (base === null) base = avant ? `${avant.trim()} ` : ''
        return (base + final + provisoire).replace(/\s+/g, ' ')
      })
    }
    r.onend = () => setEcoute(false)
    r.onerror = () => setEcoute(false)
    rec.current = r
    r.start()
    setEcoute(true)
  }

  return { ecoute, basculer, disponible: !!Reconnaissance }
}
