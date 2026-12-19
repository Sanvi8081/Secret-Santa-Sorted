import { useEffect, useRef, useState } from 'react'
import './landing.css'
import heroTree from '../../assets/ref/hero-tree.png'
import editorialRibbon from '../../assets/ref/editorial-ribbon.png'
import { Snow } from '../ui'

function Arrow() {
  return <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7"><path d="M4 12h15M13 6l6 6-6 6" /></svg>
}

function useReveal() {
  const ref = useRef(null)
  useEffect(() => {
    const root = ref.current
    if (!root) return undefined
    const observer = new IntersectionObserver((entries) => {
      entries.forEach((entry) => entry.isIntersecting && entry.target.classList.add('is-visible'))
    }, { threshold: .16 })
    root.querySelectorAll('[data-reveal]').forEach((element) => observer.observe(element))
    return () => observer.disconnect()
  }, [])
  return ref
}

export default function EditorialLandingPage() {
  const [menuOpen, setMenuOpen] = useState(false)
  const rootRef = useReveal()
  useEffect(() => {
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    if (reduced) return undefined
    const root = rootRef.current
    function move(event) {
      const x = (event.clientX / window.innerWidth - .5) * 2
      const y = (event.clientY / window.innerHeight - .5) * 2
      root?.style.setProperty('--parallax-x', `${x}`)
      root?.style.setProperty('--parallax-y', `${y}`)
    }
    window.addEventListener('pointermove', move)
    return () => window.removeEventListener('pointermove', move)
  }, [rootRef])

  return <div ref={rootRef} className="editorial-landing">
    <header className="editorial-header">
      <a className="editorial-brand" href="#/" aria-label="Secret Santa, Sorted home"><span>✦</span>Secret Santa, Sorted.</a>
      <nav className={menuOpen ? 'editorial-nav editorial-nav-open' : 'editorial-nav'} aria-label="Primary">
        <a href="#/login">Log in</a>
        <a className="editorial-nav-cta" href="#/signup">Get started <Arrow /></a>
      </nav>
      <button className="editorial-menu" type="button" onClick={() => setMenuOpen(!menuOpen)} aria-label={menuOpen ? 'Close menu' : 'Open menu'} aria-expanded={menuOpen}><span /><span /></button>
    </header>

    <main>
      <section className="editorial-hero">
        <Snow />
        <div className="hero-copy-editorial" data-reveal>
          <p className="editorial-kicker">A little magic, wrapped up</p>
          <h1>Secret Santa,<br /><em>sorted.</em></h1>
          <p className="editorial-lead">Bring your favourite people together, draw names in secret, and make giving feel like the best part of Christmas.</p>
          <div className="editorial-hero-actions">
            <a className="editorial-button editorial-button-dark" href="#/signup">Start an exchange <Arrow /></a>
            <a className="editorial-button editorial-button-outline" href="#/login">Log in <Arrow /></a>
          </div>
          <p className="landing-note"><span />Private draws · Wishlists · A budget everyone loves</p>
        </div>
        <div className="hero-image-stage" data-reveal>
          <span className="hero-spark hero-spark-one">✦</span>
          <span className="hero-spark hero-spark-two">✦</span>
          <span className="hero-spark hero-spark-three">✦</span>
          <div className="hero-image-frame">
            <img src={heroTree} alt="Christmas tree decorated with burgundy velvet bows and gold hoop ornaments" />
            <span className="hero-image-caption">The gift edit · No. 01</span>
          </div>
        </div>
      </section>

      <section className="how-section" data-reveal>
        <div className="section-heading">
          <p className="editorial-kicker">How it works</p>
          <h2>Three small steps.<br /><em>One lovely exchange.</em></h2>
        </div>
        <div className="steps-grid">
          {[
            ['01', 'Create your exchange', 'Set the date, budget and a few thoughtful details.'],
            ['02', 'Invite your people', 'Share the invitation code and let everyone join.'],
            ['03', 'Draw, wish, give', 'Names stay secret while wishlists make gifting easy.'],
          ].map(([number, title, copy]) => <article className="step-card" key={number} data-reveal><strong>{number}</strong><h3>{title}</h3><p>{copy}</p></article>)}
        </div>
      </section>

      <section className="ribbon-band" data-reveal>
        <div className="ribbon-image"><img src={editorialRibbon} alt="Editorial Secret Santa gift guide poster with a red satin ribbon bow" /></div>
        <div className="ribbon-copy">
          <p className="editorial-kicker">The merry little shortcut</p>
          <h2>Are you a Secret Santa?<br /><em>We got you.</em></h2>
          <p>Quietly organised, beautifully simple, and ready for everyone around your table.</p>
          <a className="editorial-button editorial-button-dark" href="#/signup">Make your group <Arrow /></a>
        </div>
      </section>
    </main>

    <footer className="editorial-footer">
      <a className="editorial-brand" href="#/"><span>✦</span>Secret Santa, Sorted.</a>
      <p>Thoughtful gifts. A little less fuss.</p>
      <a href="#/dashboard">Open demo <Arrow /></a>
    </footer>
  </div>
}
