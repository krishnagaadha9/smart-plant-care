import { describeEvent, plantName } from './care.js'
import { showDay } from './dates.js'
import PlantPhoto from './PlantPhoto.jsx'

/** A small card for plants that need nothing now. */
export default function PlantRow({ plant, onCare, onUndo }) {
  const name = plantName(plant)
  return (
    <li className="flex gap-3 rounded-2xl border border-sage-200 bg-paper p-3">
      <PlantPhoto plant={plant} small />
      <div className="min-w-0 grow">
        <h3 className="font-display text-lg leading-tight font-semibold text-forest">{name}</h3>
        {plant.nickname && <p className="text-sm">{plant.common_name}</p>}
        <p className="text-sm text-moss">{plant.location || 'Location not set'}</p>
        <p className="mt-1 text-sm">
          {onUndo && <strong className="font-semibold">{describeEvent(plant.last_event)}. </strong>}
          Next check {showDay(plant.next_check_at)}
        </p>
        <p className="text-sm">
          Last watered: {plant.last_watered_at ? showDay(plant.last_watered_at) : 'No record yet'}
        </p>
        <p className="text-sm">Water only when: {plant.moisture_rule}</p>
        {onUndo ? (
          <button className="button-text -ml-2 text-moss" onClick={onUndo} aria-label={`Undo ${name}`}>
            Undo
          </button>
        ) : (
          <button className="button-text -ml-2 text-moss" onClick={onCare} aria-label={`Check soil of ${name}`}>
            Check soil early
          </button>
        )}
      </div>
    </li>
  )
}
