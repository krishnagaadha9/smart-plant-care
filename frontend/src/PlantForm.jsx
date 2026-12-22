import { useRef } from 'react'
import { addPlant, savePhoto, savePlant } from './api.js'
import { plantName } from './care.js'
import Dialog from './Dialog.jsx'
import FormButtons from './FormButtons.jsx'
import useSave from './useSave.js'

const NUMBERS = ['typical_min_days', 'typical_max_days', 'check_interval_days']

function Field({ label, hint, className = '', ...input }) {
  const Input = input.rows ? 'textarea' : 'input'
  return (
    <label className={`block font-medium ${className}`}>
      {label}
      <Input className="field font-normal" {...input} />
      {hint && <span className="mt-1 block text-sm font-normal text-moss">{hint}</span>}
    </label>
  )
}

/** Edits a plant, or adds one when no plant is given. */
export default function PlantForm({ plant, onSaved, onClose }) {
  // If a new plant is saved but its photo fails, a retry must not add the plant twice.
  const savedId = useRef(plant?.id)
  const { run, saving, error } = useSave(async (changes, photo) => {
    const saved = await (savedId.current ? savePlant(savedId.current, changes) : addPlant(changes))
    savedId.current = saved.id
    return photo?.size ? savePhoto(saved.id, photo) : saved
  }, onSaved)

  function submit(event) {
    event.preventDefault()
    const { photo, ...changes } = Object.fromEntries(new FormData(event.target))
    for (const name of NUMBERS) changes[name] = Number(changes[name])
    run(changes, photo)
  }

  const field = (name) => ({ name, defaultValue: plant?.[name] ?? '' })
  const choice = (name, first) => ({ name, defaultValue: plant?.[name] ?? first })
  const days = { type: 'number', min: 1, max: 180, required: true, inputMode: 'numeric' }

  return (
    <Dialog title={plant ? `Edit ${plantName(plant)}` : 'Add plant'} onClose={onClose}>
      <form onSubmit={submit} className="mt-5">
        <div className="grid gap-4 sm:grid-cols-2">
          <Field label="Plant name" className="sm:col-span-2" required maxLength={120} {...field('common_name')} />
          <Field
            label={plant?.photo_url ? 'Replace photo' : 'Add photo'}
            hint="JPEG, PNG or WebP, under 20 MB. It stays on the computer that runs the app."
            className="sm:col-span-2"
            type="file"
            name="photo"
            accept="image/jpeg,image/png,image/webp"
          />
          <Field label="Nickname" maxLength={80} {...field('nickname')} />
          <Field label="Location at home" maxLength={120} {...field('location')} />
          <Field label="Scientific name" maxLength={120} {...field('scientific_name')} />
          <label className="block font-medium">
            Is the plant name right?
            <select className="field font-normal" {...choice('identification_confidence', 'provisional')}>
              <option value="provisional">Not sure yet</option>
              <option value="confirmed">Yes, confirmed</option>
            </select>
          </label>
          <Field label="Water only when" className="sm:col-span-2" required maxLength={300} {...field('moisture_rule')} />
          <Field
            label="Check soil every (days)"
            hint={plant && 'Changing this does not move a check date already set.'}
            {...days}
            max={90}
            {...field('check_interval_days')}
          />
          <label className="block font-medium">
            Pot drainage
            <select className="field font-normal" {...choice('drainage_type', 'unknown')}>
              <option value="unknown">Not checked yet</option>
              <option value="drainage_holes">Has drainage holes</option>
              <option value="reservoir">Has a water reservoir</option>
              <option value="no_drainage">No drainage</option>
            </select>
          </label>
          <Field label="Shortest usual gap (days)" {...days} {...field('typical_min_days')} />
          <Field label="Longest usual gap (days)" {...days} {...field('typical_max_days')} />
          <Field label="Seasonal notes" className="sm:col-span-2" rows={3} maxLength={1000} {...field('seasonal_notes')} />
        </div>
        <FormButtons saving={saving} error={error} label={plant ? 'Save changes' : 'Add plant'} onClose={onClose}>
          {plant && !plant.archived_at && (
            <button
              type="button"
              className="button-text mr-auto text-clay"
              disabled={saving}
              onClick={() => run({ archived: true })}
            >
              Archive plant
            </button>
          )}
        </FormButtons>
      </form>
    </Dialog>
  )
}
