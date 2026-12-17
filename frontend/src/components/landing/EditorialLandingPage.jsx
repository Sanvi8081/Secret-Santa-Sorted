import { useEffect, useState } from 'react'
import './landing.css'
import './cursor.css'
import './refinement.css'

function Arrow() { return <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round"><path d="M4 12h15" /><path d="m13 6 6 6-6 6" /></svg> }
function EditorialBrand() { return <a className="editorial-brand" href="#/" aria-label="Secret Santa, Sorted home"><span className="editorial-brand-mark">✦</span><span>Secret Santa, Sorted.</span></a> }

function GiftBox({ className = '', color = 'berry', size = 'medium', children }) {
  return <div className={`gift-box gift-${color} gift-${size} ${className}`} aria-hidden="true"><span className="gift-lid" /><span className="gift-ribbon-v" /><span className="gift-ribbon-h" /><span className="gift-bow gift-bow-left" /><span className="gift-bow gift-bow-right" />{children}</div>
}

function CursorFollower() {
  const [position, setPosition] = useState({ x: -100, y: -100 })
  const [hovering, setHovering] = useState(false)

  useEffect(() => {
    const move = (event) => setPosition({ x: event.clientX, y: event.clientY })
    const overInteractive = (event) => setHovering(Boolean(event.target.closest('a, button')))
    window.addEventListener('pointermove', move)
    window.addEventListener('pointerover', overInteractive)
    return () => {
      window.removeEventListener('pointermove', move)
      window.removeEventListener('pointerover', overInteractive)
    }
  }, [])

  return <span aria-hidden="true" className={`editorial-cursor ${hovering ? 'editorial-cursor-hover' : ''}`} style={{ left: position.x, top: position.y }}><i /></span>
}

export default function EditorialLandingPage() {
  const [menuOpen, setMenuOpen] = useState(false)

  return <div className="editorial-landing"><CursorFollower />
    <header className="editorial-header"><EditorialBrand /><nav className={menuOpen ? 'editorial-nav editorial-nav-open' : 'editorial-nav'}><a href="#/login">Log in</a><a className="editorial-nav-cta" href="#/signup">Get started <Arrow /></a></nav><button className="editorial-menu" onClick={() => setMenuOpen(!menuOpen)} aria-label={menuOpen ? "Close menu" : "Open menu"} aria-expanded={menuOpen}><span /><span /></button></header>

    <main className="editorial-single">
      <section className="landing-stage">
        <div className="landing-visual" aria-label="A decorated Christmas tree with gift inspiration cards">
          <div className="tree-glow" />
          <div className="christmas-tree" aria-hidden="true">
            <span className="tree-star">✦</span>
            <span className="tree-layer tree-layer-one" />
            <span className="tree-layer tree-layer-two" />
            <span className="tree-layer tree-layer-three" />
            <span className="tree-trunk" />
            <span className="tree-bauble bauble-one" /><span className="tree-bauble bauble-two" /><span className="tree-bauble bauble-three" />
            <span className="tree-bauble bauble-four" /><span className="tree-bauble bauble-five" /><span className="tree-bauble bauble-six" />
            <span className="tree-light tree-light-one" /><span className="tree-light tree-light-two" /><span className="tree-light tree-light-three" />
            <span className="tree-light tree-light-four" /><span className="tree-light tree-light-five" /><span className="tree-light tree-light-six" />
          </div>
          <div className="tree-present tree-present-one"><GiftBox color="berry" size="medium" /></div>
          <div className="tree-present tree-present-two"><GiftBox color="blush" size="small" /></div>
          <div className="pinterest-pin pinterest-pin-one" role="img" aria-label="Gift wrapping inspiration in cream and burgundy"><div className="pin-art pin-art-photo"><img className="pin-photo" src="https://images.unsplash.com/photo-1706510301252-c118fc2eb552?auto=format&fit=crop&w=640&q=82" alt="" loading="eager" /></div><p>THE GIFTING EDIT</p><span>Thoughtful details, beautifully wrapped</span></div>
          <div className="pinterest-pin pinterest-pin-two" role="img" aria-label="Festive moodboard with evergreen branches and champagne ornaments"><div className="pin-art pin-art-photo"><img className="pin-photo" src="https://images.unsplash.com/photo-1639301624597-02bb4d4e0ee0?auto=format&fit=crop&w=640&q=82" alt="" loading="eager" /></div><p>A LITTLE INSPIRATION</p><span>Gather your favourite people</span></div>
        </div>
        <div className="hero-copy-editorial">
          <p className="editorial-kicker">A little magic, wrapped up</p>
          <h1>Make it<br /><em>merry.</em></h1>
          <p className="editorial-lead">Bring your favourite people together, draw names in secret, and make giving feel like the best part of Christmas.</p>
          <div className="editorial-hero-actions">
            <a className="editorial-button editorial-button-dark" href="#/signup">Start an exchange <Arrow /></a>
            <a className="editorial-button editorial-button-outline" href="#/login">Log in <Arrow /></a>
          </div>
          <a className="editorial-text-link" href="#/dashboard">Explore the demo <Arrow /></a>
          <p className="landing-note"><span />Private name draws <i />Wishlists <i />A budget everyone loves</p>
        </div>
      </section>
    </main>

  </div>
}
