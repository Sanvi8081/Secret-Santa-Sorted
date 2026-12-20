import { useEffect, useId, useRef, useState } from 'react'

export function Button({ children, variant = 'primary', icon, type = 'button', onClick, className = '', disabled = false }) {
  return <button type={type} className={`ui-button ui-button-${variant} ${className}`} onClick={onClick} disabled={disabled}>{children}{icon && <span aria-hidden="true">{icon}</span>}</button>
}

export function Input({ label, ...props }) {
  const id = useId()
  return <label className="ui-field" htmlFor={id}><span>{label}</span><input id={id} {...props} /></label>
}

export function StationeryCard({ children, className = '', as: Tag = 'section' }) {
  return <Tag className={`stationery-card ${className}`}>{children}</Tag>
}

export function TiltCard({ children, className = '', as: Tag = 'article', ...props }) {
  const ref = useRef(null)
  function move(event) {
    if (window.matchMedia('(pointer: coarse)').matches || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return
    const rect = ref.current.getBoundingClientRect()
    const x = (event.clientX - rect.left) / rect.width - .5
    const y = (event.clientY - rect.top) / rect.height - .5
    ref.current.style.setProperty('--tilt-x', `${-y * 6}deg`)
    ref.current.style.setProperty('--tilt-y', `${x * 6}deg`)
    ref.current.style.setProperty('--highlight-x', `${(x + .5) * 100}%`)
    ref.current.style.setProperty('--highlight-y', `${(y + .5) * 100}%`)
  }
  function reset() {
    ref.current?.style.setProperty('--tilt-x', '0deg')
    ref.current?.style.setProperty('--tilt-y', '0deg')
  }
  return <Tag ref={ref} className={`tilt-card ${className}`} onPointerMove={move} onPointerLeave={reset} {...props}>{children}</Tag>
}

export function Modal({ open, onClose, title, children, className = '' }) {
  const panelRef = useRef(null)
  const titleId = useId()
  const onCloseRef = useRef(onClose)
  useEffect(() => {
    onCloseRef.current = onClose
  }, [onClose])
  useEffect(() => {
    if (!open) return undefined
    const previous = document.activeElement
    const panel = panelRef.current
    const focusable = () => [...panel.querySelectorAll('button, a, input, textarea, [tabindex]:not([tabindex="-1"])')].filter((element) => !element.disabled)
    focusable()[0]?.focus()
    function keydown(event) {
      if (event.key === 'Escape') onCloseRef.current()
      if (event.key !== 'Tab') return
      const items = focusable()
      if (!items.length) return
      const first = items[0]
      const last = items[items.length - 1]
      if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last.focus() }
      if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first.focus() }
    }
    document.addEventListener('keydown', keydown)
    return () => {
      document.removeEventListener('keydown', keydown)
      previous?.focus()
    }
  }, [open])
  if (!open) return null
  return <div className="modal-backdrop" onMouseDown={(event) => event.target === event.currentTarget && onClose()}><section ref={panelRef} className={`ui-modal ${className}`} role="dialog" aria-modal="true" aria-labelledby={titleId}><button className="ui-modal-close" type="button" onClick={onClose} aria-label="Close modal">×</button><p className="section-label">A little something</p><h2 id={titleId}>{title}</h2>{children}</section></div>
}

export function Toast({ message, open }) {
  return <div className={`ui-toast ${open ? 'ui-toast-open' : ''}`} role="status" aria-live="polite"><span /><p>{message}</p></div>
}

export function SectionLabel({ children, light = false }) {
  return <p className={`section-label ${light ? 'section-label-light' : ''}`}>{children}</p>
}

export function Banner({ children, className = '', image = 'velvet' }) {
  return <section className={`editorial-banner editorial-banner-${image} ${className}`}><div className="editorial-banner-overlay" />{children}</section>
}

export function Snow({ count = 25 }) {
  return <div className="snow-layer" aria-hidden="true">{Array.from({ length: count }, (_, index) => <i key={index} style={{ '--i': index, '--x': `${(index * 37) % 100}%`, '--d': `${5 + (index % 7)}s`, '--s': `${3 + (index % 4)}px` }} />)}</div>
}

export function CustomCursor() {
  const [position, setPosition] = useState({ x: -100, y: -100 })
  const [state, setState] = useState('default')
  useEffect(() => {
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    const touch = window.matchMedia('(pointer: coarse)').matches
    if (reduced || touch) return undefined
    let frame
    let target = { x: -100, y: -100 }
    let current = { x: -100, y: -100 }
    const move = (event) => { target = { x: event.clientX, y: event.clientY } }
    const inspect = (event) => {
      const element = event.target.closest('a, button, input, textarea, [data-cursor]')
      if (element?.matches('input, textarea')) setState('text')
      else if (element?.dataset.cursor === 'view' || element?.dataset.cursor === 'open') setState('view')
      else if (element?.matches('a, button')) setState('interactive')
      else setState('default')
    }
    const tick = () => {
      current.x += (target.x - current.x) * .18
      current.y += (target.y - current.y) * .18
      setPosition({ x: current.x, y: current.y })
      frame = requestAnimationFrame(tick)
    }
    window.addEventListener('pointermove', move)
    window.addEventListener('pointerover', inspect)
    frame = requestAnimationFrame(tick)
    return () => {
      window.removeEventListener('pointermove', move)
      window.removeEventListener('pointerover', inspect)
      cancelAnimationFrame(frame)
    }
  }, [])
  return <span aria-hidden="true" className={`custom-cursor custom-cursor-${state}`} style={{ left: position.x, top: position.y }}><i>{state === 'view' ? 'Open' : ''}</i></span>
}

export function PageTransition({ children, route }) {
  return <div key={route} className="page-transition">{children}</div>
}

export function Counter({ value, label }) {
  const [count, setCount] = useState(0)
  const ref = useRef(null)
  useEffect(() => {
    const observer = new IntersectionObserver(([entry]) => {
      if (!entry.isIntersecting) return
      const start = performance.now()
      const duration = 700
      function tick(now) {
        const progress = Math.min((now - start) / duration, 1)
        setCount(Math.round(value * progress))
        if (progress < 1) requestAnimationFrame(tick)
      }
      requestAnimationFrame(tick)
      observer.disconnect()
    }, { threshold: .4 })
    if (ref.current) observer.observe(ref.current)
    return () => observer.disconnect()
  }, [value])
  return <div ref={ref} className="ui-counter"><strong>{count}</strong><span>{label}</span></div>
}

export function GiftBox({ revealed, onReveal }) {
  return <button type="button" className={`gift-box-3d ${revealed ? 'gift-box-revealed' : ''}`} onClick={onReveal} aria-label={revealed ? 'Assignment revealed' : 'Unwrap assignment'}><span className="gift-box-lid" /><span className="gift-box-body"><i /><b /></span><span className="gift-box-ribbon" /><span className="gift-box-bow" /></button>
}
