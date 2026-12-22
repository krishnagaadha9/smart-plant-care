import { showDay } from './dates.js'

export const plantName = (plant) => plant.nickname || plant.common_name

const plural = (count) => `${count} ${count === 1 ? 'day' : 'days'}`

const isReady = (event) =>
  event?.event_type === 'baseline_check' && event.moisture_observation === 'ready'

/** The status label, and whether the plant needs something from you now. */
export function status(plant) {
  const days = plant.days_until_check
  if (days === null) return ['First soil check needed', true]
  if (days < 0) return [`Overdue by ${plural(-days)}`, true]
  if (days > 0) return [`Next check ${showDay(plant.next_check_at)}`, false]
  return [isReady(plant.last_event) ? 'Ready for water' : 'Check soil today', true]
}

export function describeEvent(event) {
  if (event.event_type === 'watered') return 'Watered'
  return isReady(event) ? 'Ready for water' : 'Still moist'
}
