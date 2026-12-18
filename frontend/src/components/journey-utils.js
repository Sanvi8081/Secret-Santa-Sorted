export function deriveJourneyStep(event, wishlistCount) {
  if (!event) return 0
  if (wishlistCount === 0) return 1
  if (!event.drawn) return 2
  return 3
}

export function nextStepFor(index, event) {
  const eventRoute = `#/event/${event?.id || 'cabin'}`
  const copy = [
    ['Join your first exchange', 'A shared invitation code is all you need to begin.', '#/join-event', 'Join an exchange'],
    ['Add three ideas to your wishlist', 'A few thoughtful clues make gifting easier for everyone.', '#/wishlist', 'Add wishlist ideas'],
    ['Waiting for the host to draw names', 'Your exchange is ready. The host will draw names soon.', eventRoute, 'View exchange'],
    ['Your match is ready. Reveal it.', 'A very special name is tucked inside your assignment.', `${eventRoute}/reveal`, 'Reveal my match'],
    ['Your gift journey is complete', 'You have everything you need for a thoughtful holiday gift.', `${eventRoute}/wishlist`, 'See the wishlist'],
  ]
  return copy[index] || copy[0]
}
