import { useState } from 'react'
import PlantCard from './PlantCard.jsx'

const NOT_SET = '(not set)'

export default function PlantsPage({ plants, show, onRestore }) {
  const [search, setSearch] = useState('')
  const [chosen, setChosen] = useState('')
  const [archived, setArchived] = useState(false)

  const shelf = plants.filter((plant) => Boolean(plant.archived_at) === archived)
  const places = [...new Set(shelf.map((plant) => plant.location || NOT_SET))].sort()
  // The last plant in a place can move or be archived while that place is chosen.
  const place = places.includes(chosen) ? chosen : ''
  const words = search.trim().toLowerCase()
  const found = shelf.filter(
    (plant) =>
      (!place || (plant.location || NOT_SET) === place) &&
      [plant.id, plant.common_name, plant.nickname, plant.scientific_name, plant.location].some(
        (value) => value?.toLowerCase().includes(words),
      ),
  )

  return (
    <>
      <div className="mb-6 grid items-end gap-4 sm:grid-cols-2 lg:grid-cols-[2fr_1fr_1fr_auto]">
        <label className="font-medium">
          Search plants
          <input
            type="search"
            className="field font-normal"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
          />
        </label>
        <label className="font-medium">
          Location
          <select className="field font-normal" value={place} onChange={(event) => setChosen(event.target.value)}>
            <option value="">All locations</option>
            {places.map((name) => (
              <option key={name} value={name}>
                {name === NOT_SET ? 'Location not set' : name}
              </option>
            ))}
          </select>
        </label>
        <label className="font-medium">
          Show
          <select
            className="field font-normal"
            value={archived ? 'archived' : 'active'}
            onChange={(event) => setArchived(event.target.value === 'archived')}
          >
            <option value="active">My plants</option>
            <option value="archived">Archived plants</option>
          </select>
        </label>
        <button className="button-main" onClick={() => show('plant', null)}>
          Add plant
        </button>
      </div>

      <h2 className="mb-4 font-display text-2xl font-semibold text-forest" aria-live="polite">
        {archived ? 'Archived plants' : 'My plants'} ({found.length})
      </h2>
      {found.length === 0 && (
        <p>{shelf.length ? 'No plant matches your search.' : 'There are no plants here.'}</p>
      )}
      <ul className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
        {found.map((plant) => (
          <PlantCard
            key={plant.id}
            plant={plant}
            onCare={() => show('care', plant)}
            onEdit={() => show('plant', plant)}
            onUndo={() => show('undo', plant)}
            onRestore={() => onRestore(plant)}
          />
        ))}
      </ul>
    </>
  )
}
