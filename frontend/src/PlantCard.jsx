import { plantName, status } from './care.js'
import { showDay } from './dates.js'
import PlantPhoto from './PlantPhoto.jsx'

function Fact({ label, children }) {
  return (
    <div>
      <dt className="inline font-semibold">{label}: </dt>
      <dd className="inline">{children}</dd>
    </div>
  )
}

export default function PlantCard({ plant, onCare, onEdit, onUndo, onRestore }) {
  const name = plantName(plant)
  const [label, needsAction] = plant.archived_at ? ['Archived', false] : status(plant)

  return (
    <li className="flex flex-col overflow-hidden rounded-2xl border border-sage-200 bg-paper">
      <PlantPhoto plant={plant} />
      <div className="flex grow flex-col p-4">
        <p
          className={`self-start rounded-md px-2 py-1 text-sm font-semibold ${
            needsAction ? 'bg-clay-soft text-clay' : 'bg-sage-100 text-forest'
          }`}
        >
          {label}
        </p>
        <h3 className="mt-3 font-display text-xl leading-tight font-semibold text-forest">{name}</h3>
        {plant.nickname && <p className="mt-1">{plant.common_name}</p>}
        <p className="mt-1 text-sm text-moss">
          {plant.id} · {plant.location || 'Location not set'} ·{' '}
          {plant.identification_confidence === 'confirmed' ? 'Name confirmed' : 'Name not confirmed'}
        </p>
        <dl className="mt-3 mb-4 space-y-1 text-sm">
          <Fact label="Water only when">{plant.moisture_rule}</Fact>
          <Fact label="Last watered">
            {plant.last_watered_at ? showDay(plant.last_watered_at) : 'No record yet'}
          </Fact>
          <Fact label="Next check">
            {plant.next_check_at ? showDay(plant.next_check_at) : 'After the first soil check'}
          </Fact>
          <Fact label="Usual gap">
            {plant.typical_min_days} to {plant.typical_max_days} days
          </Fact>
        </dl>
        <div className="mt-auto flex flex-wrap gap-2">
          {plant.archived_at ? (
            <button className="button-main grow" onClick={onRestore} aria-label={`Restore ${name}`}>
              Restore
            </button>
          ) : (
            <button className="button-main grow" onClick={onCare} aria-label={`Check soil of ${name}`}>
              Check soil
            </button>
          )}
          <button className="button-quiet" onClick={onEdit} aria-label={`Edit ${name}`}>
            Edit
          </button>
          {onUndo && plant.last_event && !plant.archived_at && (
            <button
              className="button-text w-full text-sm text-moss"
              onClick={onUndo}
              aria-label={`Undo last record of ${name}`}
            >
              Undo last record
            </button>
          )}
        </div>
      </div>
    </li>
  )
}
