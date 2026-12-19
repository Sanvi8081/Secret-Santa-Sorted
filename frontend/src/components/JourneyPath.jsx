import { Check, Gift, Heart, Sparkles, UserRoundPlus } from 'lucide-react'
import { StationeryCard } from './ui'
import { nextStepFor } from './journey-utils'

const steps = [
  { label: 'Join', icon: UserRoundPlus, route: '#/join-event' },
  { label: 'Add wishlist', icon: Heart, route: '#/wishlist' },
  { label: 'Draw names', icon: Sparkles, route: '#/event/cabin' },
  { label: 'Reveal', icon: Gift, route: '#/event/cabin/reveal' },
  { label: 'Gift', icon: Gift, route: '#/event/cabin/wishlist' },
]

export default function JourneyPath({ currentStep, eventId, compact = false }) {
  const progress = currentStep / (steps.length - 1) * 100
  return <section className={`journey-section ${compact ? 'journey-compact' : ''}`} aria-labelledby="journey-title">
    {!compact && <div className="journey-heading">
      <div><p className="eyebrow">The gift journey</p><h2 id="journey-title">One lovely step at a time.</h2></div>
      <p>Follow the path for <strong>{eventId === 'cabin' ? 'Christmas at the Cabin' : 'The Studio Gift Swap'}</strong>.</p>
    </div>}
    <div className="journey-path" style={{ '--journey-progress': `${progress}%` }}>
      <div className="journey-line" aria-hidden="true"><span /></div>
      {steps.map(({ label, icon: Icon, route }, index) => {
        const state = index < currentStep ? 'complete' : index === currentStep ? 'current' : 'future'
        const target = index === 2 || index === 3 || index === 4 ? route.replace('cabin', eventId) : route
        return <a key={label} className={`journey-node journey-${state}`} href={target} data-cursor="open" style={{ '--node-index': index }} aria-label={`${label}${state === 'complete' ? ', completed' : state === 'current' ? ', current step' : ', upcoming'}`}>
          <span className="journey-node-circle">{state === 'complete' ? <Check size={18} strokeWidth={1.8} /> : <Icon size={18} strokeWidth={1.7} />}</span>
          <span>{label}</span>
        </a>
      })}
    </div>
  </section>
}

export function NextStepCard({ index, event }) {
  const [title, copy, route, action] = nextStepFor(index, event)
  return <StationeryCard className="next-step-card">
    <p className="eyebrow">Your next step</p>
    <h2>{title}</h2>
    <p>{copy}</p>
    <a className="button button-primary" href={route}>{action}</a>
  </StationeryCard>
}
